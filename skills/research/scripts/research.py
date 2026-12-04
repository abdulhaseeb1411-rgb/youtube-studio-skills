"""Find videos in a niche that did far better than their own channel usually does.

Usage (run in the channel folder, or give --workspace):
  python research.py --plan                  show the cost; no network, no key needed
  python research.py                         search the queries in studio.json
  python research.py --query "x" --query "y" search these instead

Writes research/<date>.csv and research/<date>_cards.md.

The API key is read from the YOUTUBE_API_KEY environment variable or the workspace's .env. It is
sent in a request header, never put in a web address, and never printed. Only video details are
read; no video, picture or caption is downloaded.

Quota: Google limits search calls and other "units" per day, and changes the limits from time to
time. Check your project's quota page. This script keeps its own daily ceiling on searches.
"""
import argparse
import csv
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/"
SHORT_LIMIT = 180                  # length alone decides: 180 seconds or less counts as a Short
RECENT_UPLOADS = 50                # how far back to look for a channel's usual views
USUAL_FROM = 20                    # most videos used for the median
USUAL_LEAST = 5                    # fewer than this is "no data"
MAX_CHANNELS = 25                  # channels compared per format, to keep units low
FIELDS = ["video_id", "url", "format", "views", "channel_usual_views", "times_usual", "compared_with",
          "subscribers", "views_per_day", "published", "age_days", "duration_seconds", "standout", "channel",
          "channel_id", "title", "matched_queries"]


class ResearchError(Exception):
    pass


def read_key(root):
    key = os.environ.get("YOUTUBE_API_KEY", "")
    env = root / ".env"
    if not key and env.is_file():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            match = re.match(r"\s*(?:export\s+)?YOUTUBE_API_KEY\s*=\s*(.*)$", line)
            if match:
                key = match.group(1).strip().strip("\"'")
    if not key:
        raise ResearchError("no key: add the line YOUTUBE_API_KEY=<your key> to .env in the channel folder")
    return key


class Client:
    def __init__(self, key):
        self.key = key
        self.search_calls = 0
        self.units = 0

    def get(self, endpoint, **params):
        if endpoint == "search":
            self.search_calls += 1                     # failed requests count too
        else:
            self.units += 1
        request = urllib.request.Request(API + endpoint + "?" + urllib.parse.urlencode(params),
                                         headers={"X-goog-api-key": self.key, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            try:
                info = json.loads(body)["error"]
                reason = f"{info.get('message', '')} ({', '.join(e.get('reason', '') for e in info.get('errors', []))})"
            except (ValueError, KeyError, TypeError, AttributeError):
                reason = body[:300]
            raise ResearchError(f"YouTube returned {error.code}: {reason.replace(self.key, '[key hidden]')}")
        except urllib.error.URLError as error:
            raise ResearchError(f"could not reach YouTube: {str(error.reason).replace(self.key, '[key hidden]')}")


def seconds(duration):
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", duration or "")
    if not match:
        return 0
    d, h, m, s = (int(v or 0) for v in match.groups())
    return d * 86400 + h * 3600 + m * 60 + s


def kind_of(length):
    return "shorts" if length <= SHORT_LIMIT else "long"


def plain(value):
    """Other people's text, made harmless for a spreadsheet and for Markdown."""
    value = re.sub(r"[\x00-\x1f\x7f]+", " ", value or "")
    value = re.sub(r"[\[\]<>|`*#]", " ", value)
    value = " ".join(value.split())[:150]
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value


def pacific_day(now):
    try:
        from zoneinfo import ZoneInfo
        return now.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()
    except Exception:                                  # Windows without the tzdata package
        return (now - timedelta(hours=8)).date().isoformat()


def video_details(client, ids):
    for start in range(0, len(ids), 50):
        data = client.get("videos", part="snippet,contentDetails,statistics", id=",".join(ids[start:start + 50]),
                          maxResults=50)
        yield from data.get("items", [])


def read_video(item, now):
    """The facts we use, or None when YouTube gives no view count or length."""
    try:
        views = int(item["statistics"]["viewCount"])
        published = datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00"))
        length = seconds(item["contentDetails"]["duration"])
    except (KeyError, ValueError):
        return None
    if length <= 0:                                    # live or upcoming
        return None
    return {"video_id": item["id"], "views": views, "published": published, "duration_seconds": length,
            "age_days": (now - published).total_seconds() / 86400,
            "channel_id": item["snippet"].get("channelId", ""),
            "channel": item["snippet"].get("channelTitle", ""), "title": item["snippet"].get("title", "")}


def search(client, queries, formats, settings, now, log):
    after = (now - timedelta(days=settings["lookback_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = {}
    for query in queries:
        params = {"part": "snippet", "q": query, "type": "video", "order": "viewCount", "publishedAfter": after,
                  "maxResults": 50}
        if formats == ["shorts"]:
            params["videoDuration"] = "short"          # under 4 minutes; the length is checked again later
        if settings.get("relevance_language"):
            params["relevanceLanguage"] = settings["relevance_language"]
        if settings.get("region"):
            params["regionCode"] = settings["region"]
        for item in client.get("search", **params).get("items", []):
            video = item.get("id", {}).get("videoId")
            if video:
                found.setdefault(video, set()).add(query)
        log(f"  searched \"{query}\": {len(found)} different videos so far")
    return found


def channel_facts(client, channel_ids):
    """{channel id: (subscribers or None, uploads playlist or None)}"""
    facts = {}
    for start in range(0, len(channel_ids), 50):
        data = client.get("channels", part="statistics,contentDetails",
                          id=",".join(channel_ids[start:start + 50]), maxResults=50)
        for item in data.get("items", []):
            stats = item.get("statistics", {})
            subs = None
            if not stats.get("hiddenSubscriberCount") and stats.get("subscriberCount") is not None:
                subs = int(stats["subscriberCount"])
            uploads = item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
            facts[item["id"]] = (subs, uploads)
    return facts


def recent_uploads(client, playlist, now):
    try:
        data = client.get("playlistItems", part="contentDetails", playlistId=playlist, maxResults=RECENT_UPLOADS)
    except ResearchError as error:
        if "404" in str(error):                        # the channel's upload list is not readable
            return []
        raise
    ids = [item["contentDetails"]["videoId"] for item in data.get("items", [])]
    return [video for video in (read_video(i, now) for i in video_details(client, ids)) if video]


def usual_views(uploads, video):
    """Median views of the channel's other recent uploads of the same format."""
    same = [u for u in uploads if u["video_id"] != video["video_id"]
            and kind_of(u["duration_seconds"]) == kind_of(video["duration_seconds"])
            and u["age_days"] >= 2]                    # very new uploads are still collecting views
    same.sort(key=lambda u: u["published"], reverse=True)
    same = same[:USUAL_FROM]
    if len(same) < USUAL_LEAST:
        return None, len(same)
    return statistics.median(u["views"] for u in same), len(same)


def research(client, queries, formats, settings, now, log=print):
    found = search(client, queries, formats, settings, now, log)
    videos = [v for v in (read_video(i, now) for i in video_details(client, list(found))) if v]
    videos = [v for v in videos if kind_of(v["duration_seconds"]) in formats
              and v["age_days"] <= settings["lookback_days"] and v["views"] >= settings["min_views"]]
    videos.sort(key=lambda v: v["views"] / max(v["age_days"], 1.0), reverse=True)

    # compare only the strongest channels of each format, best video first
    chosen = {}
    for kind in formats:
        ids = list(dict.fromkeys(v["channel_id"] for v in videos
                                 if kind_of(v["duration_seconds"]) == kind and v["channel_id"]))
        chosen.update(dict.fromkeys(ids[:MAX_CHANNELS]))
    facts = channel_facts(client, list(chosen))
    uploads = {channel: recent_uploads(client, facts[channel][1], now)
               for channel in chosen if channel in facts and facts[channel][1]}

    rows = []
    for video in videos:
        channel = video["channel_id"]
        if channel not in chosen:
            continue
        usual, count = usual_views(uploads.get(channel, []), video)
        times = round(video["views"] / usual, 1) if usual else None
        kind = kind_of(video["duration_seconds"])
        subs = facts.get(channel, (None, None))[0]
        address = "shorts/" if kind == "shorts" else "watch?v="
        rows.append({
            "video_id": video["video_id"], "url": f"https://www.youtube.com/{address}{video['video_id']}",
            "format": kind, "views": video["views"],
            "channel_usual_views": "no data" if usual is None else round(usual),
            "times_usual": "no data" if times is None else times, "compared_with": count,
            "subscribers": "hidden" if subs is None else subs,
            "views_per_day": round(video["views"] / max(video["age_days"], 1.0)),
            "published": video["published"].date().isoformat(), "age_days": round(video["age_days"], 1),
            "duration_seconds": video["duration_seconds"],
            "standout": "yes" if times is not None and times >= settings["outlier_multiple"] else "no",
            "channel": plain(video["channel"]), "channel_id": channel, "title": plain(video["title"]),
            "matched_queries": "; ".join(sorted(found.get(video["video_id"], []))),
        })
    rows.sort(key=lambda r: (r["standout"] != "yes", -(r["times_usual"] if r["times_usual"] != "no data" else 0)))
    return rows


def write_cards(rows, date, path, settings, limit=10):
    standouts, seen = [], set()
    for row in rows:                                   # one card a channel
        if row["standout"] == "yes" and row["channel_id"] not in seen:
            standouts.append(row)
            seen.add(row["channel_id"])
    lines = [f"# Idea cards, {date}", "",
             f"Source: YouTube Data API, read {date}. A standout has at least {settings['outlier_multiple']}x the "
             "median views of its channel's other recent uploads of the same format.",
             "The videos compared are of different ages, so treat the multiple as a rough sign.",
             "These numbers show what other channels got, not what yours will get.",
             "Source titles are shown only to identify the video. Do not reuse their wording.", ""]
    if not standouts:
        lines += ["**No standouts found.** Try other queries or a longer lookback.", ""]
    for number, row in enumerate(standouts[:limit], 1):
        lines += [f"## Card {number}", "",
                  f"- Source: {row['url']} ({row['channel']})",
                  f"- Source title (reference only): \"{row['title']}\"",
                  f"- Views: {row['views']:,}; channel's usual: {row['channel_usual_views']:,} "
                  f"({row['times_usual']}x, from {row['compared_with']} videos)",
                  f"- Subscribers: {row['subscribers']}; published {row['published']}; {row['format']}, "
                  f"{row['duration_seconds']} s",
                  "- Underlying viewer interest: _to fill in_",
                  "- Our own angle (new wording): _to fill in_",
                  "- Why it might have worked (a guess): _to fill in_",
                  "- Can we make it? Risks: _to fill in_",
                  "- Decision (use / skip, one reason): _to fill in_", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return len(standouts[:limit])


def load_config(root, queries_given):
    path = root / "studio.json"
    if not path.is_file() and not queries_given:
        raise ResearchError(f'no studio.json in {root}: run the start skill first, give --workspace, or use --query')
    try:
        config = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    except ValueError as error:
        raise ResearchError(f"studio.json is not valid JSON: {error}")
    settings = {"queries": [], "relevance_language": "en", "region": "", "lookback_days": 30,
                "max_searches_per_day": 40, "min_views": 10000, "outlier_multiple": 3}
    settings.update(config.get("research") or {})
    formats = [f for f in config.get("formats") or ["shorts"] if f in ("shorts", "long")] or ["shorts"]
    return settings, formats


def free_path(folder, date):
    """Never overwrite an earlier run of the same day."""
    number, stem = 1, date
    while (folder / f"{stem}.csv").exists() or (folder / f"{stem}_cards.md").exists():
        number += 1
        stem = f"{date}_{number}"
    return folder / f"{stem}.csv", folder / f"{stem}_cards.md"


def run(argv, client_factory=None, now=None):
    parser = argparse.ArgumentParser(description="Find standout videos in a niche.")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--query", action="append", help="search this instead of the queries in studio.json")
    parser.add_argument("--days", type=int, help="how far back")
    parser.add_argument("--plan", action="store_true", help="only show what a run would cost")
    args = parser.parse_args(argv)
    root = args.workspace.resolve()
    now = now or datetime.now(timezone.utc)

    settings, formats = load_config(root, bool(args.query))
    if args.days:
        settings["lookback_days"] = args.days
    queries = args.query or settings["queries"]
    if not queries:
        raise ResearchError('no queries: add some under research.queries in studio.json, or use --query "..."')

    folder = root / "research"
    ledger_file = folder / "quota_log.json"
    ledger = json.loads(ledger_file.read_text(encoding="utf-8")) if ledger_file.is_file() else {}
    today = pacific_day(now)
    used = ledger.get(today, {"search_calls": 0, "units": 0})
    ceiling = settings["max_searches_per_day"]
    most_units = len(queries) + len(formats) * MAX_CHANNELS * 2 + 2
    print(f"{len(queries)} search calls and at most about {most_units} units; "
          f"{used['search_calls']} of this script's {ceiling} searches already used today (Pacific day {today})")
    if args.plan:
        return None
    if used["search_calls"] + len(queries) > ceiling:
        raise ResearchError(f"that would pass the daily ceiling of {ceiling} searches; use fewer queries or wait")

    client = (client_factory or (lambda: Client(read_key(root))))()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        rows = research(client, queries, formats, settings, now)
    finally:                                           # record what was spent even if the run fails
        if client.search_calls or client.units:
            ledger[today] = {"search_calls": used["search_calls"] + client.search_calls,
                             "units": used["units"] + client.units}
            ledger_file.write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
        print(f"quota used this run: {client.search_calls} search calls, {client.units} units")
    if not rows:
        raise ResearchError("nothing matched: try other queries, a longer lookback or a lower research.min_views")

    date = now.astimezone().date().isoformat()
    out, cards = free_path(folder, date)
    with out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    made = write_cards(rows, date, cards, settings)
    print(f"saved {len(rows)} videos to {out.relative_to(root)}")
    print(f"saved {made} idea cards to {cards.relative_to(root)}")
    return out, cards


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        run(sys.argv[1:])
    except ResearchError as error:                     # these messages never contain the key
        sys.exit(f"research: {error}")
