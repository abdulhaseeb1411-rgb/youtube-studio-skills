"""Save a snapshot of a channel's public numbers and report them honestly.

Usage (in the channel folder, or give --workspace):
  python track.py             take a snapshot, then report
  python track.py --report    report from saved snapshots; no network, no key

The channel is "channel_id" or "channel_url" (a /channel/ link, an @handle link or @handle) in
studio.json. The API key is read from YOUTUBE_API_KEY or .env and never printed.

YouTube gives only today's totals, so "views at day 7" exists only if a snapshot was taken within
12 hours of day 7. Nothing is estimated: otherwise the answer is "no data". Run it once a day.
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
SHORT_LIMIT = 180                     # length alone decides: 180 seconds or less counts as a Short
MOST_PAGES = 20                       # 50 videos a page
ENOUGH = 5                            # fewer videos than this is too few to compare
CHANNEL_FIELDS = ["taken_at", "subscribers", "views", "videos"]
VIDEO_FIELDS = ["taken_at", "video_id", "published", "duration_seconds", "views", "likes", "comments", "title"]


class StatsError(Exception):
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
        raise StatsError("no key: add the line YOUTUBE_API_KEY=<your key> to .env in the channel folder")
    return key


class Client:
    def __init__(self, key):
        self.key = key
        self.units = 0

    def get(self, endpoint, **params):
        self.units += 1
        request = urllib.request.Request(API + endpoint + "?" + urllib.parse.urlencode(params),
                                         headers={"X-goog-api-key": self.key, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            try:
                reason = json.loads(body)["error"].get("message", "")
            except (ValueError, KeyError, TypeError, AttributeError):
                reason = body[:300]
            raise StatsError(f"YouTube returned {error.code}: {reason.replace(self.key, '[key hidden]')}")
        except urllib.error.URLError as error:
            raise StatsError(f"could not reach YouTube: {str(error.reason).replace(self.key, '[key hidden]')}")


def seconds(duration):
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", duration or "")
    if not match:
        return 0
    d, h, m, s = (int(v or 0) for v in match.groups())
    return d * 86400 + h * 3600 + m * 60 + s


def plain(value):
    value = " ".join(re.sub(r"[\x00-\x1f\x7f]+", " ", value or "").split())
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def number(value):
    """A count from a saved row, or None when YouTube hid it."""
    return int(value) if value not in (None, "") else None


def channel_query(config):
    """The channels.list parameter that names this channel."""
    value = str(config.get("channel_id") or config.get("channel_url") or "").strip()
    found = re.search(r"(?:^|/channel/)(UC[\w-]{22})(?:$|[/?])", value)
    if found:
        return {"id": found.group(1)}
    found = re.search(r"(?:^|youtube\.com/)@([^/?\s]+)", value)
    if found:
        return {"forHandle": "@" + urllib.parse.unquote(found.group(1))}
    raise StatsError('add "channel_url" to studio.json: your channel link or @handle')


def fetch(client, query, now):
    data = client.get("channels", part="statistics,contentDetails", **query)
    if not data.get("items"):
        raise StatsError("YouTube shows no channel for that link or handle")
    item = data["items"][0]
    counts = item["statistics"]
    taken = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    channel = {"taken_at": taken, "views": counts.get("viewCount", ""), "videos": counts.get("videoCount", ""),
               "subscribers": "" if counts.get("hiddenSubscriberCount") else counts.get("subscriberCount", "")}

    ids, token = [], None
    for _ in range(MOST_PAGES if int(counts.get("videoCount", 0)) else 0):
        params = {"part": "contentDetails", "playlistId": item["contentDetails"]["relatedPlaylists"]["uploads"],
                  "maxResults": 50}
        if token:
            params["pageToken"] = token
        page = client.get("playlistItems", **params)
        ids += [entry["contentDetails"]["videoId"] for entry in page.get("items", [])]
        token = page.get("nextPageToken")
        if not token:
            break

    videos = []
    for start in range(0, len(ids), 50):
        data = client.get("videos", part="snippet,contentDetails,statistics", id=",".join(ids[start:start + 50]))
        for video in data.get("items", []):
            stats = video.get("statistics", {})
            videos.append({"taken_at": taken, "video_id": video["id"], "published": video["snippet"]["publishedAt"],
                           "duration_seconds": seconds(video.get("contentDetails", {}).get("duration")),
                           "views": stats.get("viewCount", ""), "likes": stats.get("likeCount", ""),
                           "comments": stats.get("commentCount", ""), "title": plain(video["snippet"]["title"])})
    return channel, videos


def load(folder, name):
    path = folder / name
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def append(folder, name, fields, rows):
    if not rows:
        return
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    new = not path.is_file()
    with path.open("a", encoding="utf-8-sig" if new else "utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        if new:
            writer.writeheader()
        writer.writerows(rows)


def closest(rows, target, tolerance):
    """The snapshot taken nearest to target, if one is within the tolerance."""
    near = [(abs(when(r["taken_at"]) - target), r) for r in rows if r.get("views") not in (None, "")]
    near = [pair for pair in near if pair[0] <= tolerance]
    return min(near, key=lambda pair: pair[0])[1] if near else None


def seven_day_views(video_rows):
    """One entry a video, oldest first. "views" is None without a snapshot near day 7."""
    by_video = {}
    for row in video_rows:
        if int(row["duration_seconds"] or 0) > 0:
            by_video.setdefault(row["video_id"], []).append(row)
    result = []
    for video, rows in by_video.items():
        published = when(rows[-1]["published"])
        at_seven = closest(rows, published + timedelta(days=7), timedelta(hours=12))
        result.append({"video_id": video, "title": rows[-1]["title"], "published": published,
                       "format": "shorts" if int(rows[-1]["duration_seconds"]) <= SHORT_LIMIT else "long",
                       "views": number(at_seven["views"]) if at_seven else None})
    return sorted(result, key=lambda v: v["published"])


def views_per_day(channel_rows, now):
    """(last 7 days, the 7 days before) from channel totals; None where a snapshot is missing."""
    day = timedelta(days=1)
    points = [closest(channel_rows, now - timedelta(days=back), day) for back in (0, 7, 14)]

    def rate(newer, older):
        if not newer or not older:
            return None
        span = (when(newer["taken_at"]) - when(older["taken_at"])) / day
        return (int(newer["views"]) - int(older["views"])) / span if span >= 5 else None

    return rate(points[0], points[1]), rate(points[1], points[2])


def local_videos(root):
    """{video id: (slug, hook pattern)} from the front block of each videos/<slug>/script.md."""
    found = {}
    for script in sorted((root / "videos").glob("*/script.md")):
        block = re.match(r"\s*---\r?\n(.*?)\r?\n---", script.read_text(encoding="utf-8-sig"), re.S)
        if not block:
            continue
        front = dict(re.findall(r"^(\w+):[ \t]*(.*?)[ \t\r]*$", block.group(1), re.M))
        if front.get("video_id"):
            found[front["video_id"]] = (script.parent.name, front.get("hook_pattern", ""))
    return found


def report(channel_rows, video_rows, local, now):
    if not channel_rows:
        return "no data: no snapshot has been saved yet"
    latest = channel_rows[-1]
    videos = seven_day_views(video_rows)
    lines = [f"Source: YouTube Data API, latest snapshot {latest['taken_at']} ({len(channel_rows)} saved)", ""]
    if now - when(latest["taken_at"]) > timedelta(days=1.5):
        lines.insert(1, "WARNING: the latest snapshot is more than a day old")

    for kind in ("shorts", "long"):
        some = [v for v in videos if v["format"] == kind]
        if not some:
            continue
        measured = [v["views"] for v in some if v["views"] is not None]
        waiting = sum(v["views"] is None and now - v["published"] < timedelta(days=7.5) for v in some)
        lines.append(f"Views 7 days after upload, {'Shorts' if kind == 'shorts' else 'long videos'}:")
        lines.append(f"  average {statistics.mean(measured):,.0f}, median {statistics.median(measured):,.0f} "
                     f"(from {len(measured)} videos)" if measured else "  no data")
        if measured and len(measured) < ENOUGH:
            lines.append("  too few videos to call any of them a winner or loser")
        lines.append(f"  not yet 7 days old: {waiting}; passed day 7 with no snapshot: "
                     f"{len(some) - len(measured) - waiting}")
        for v in some:
            slug = local.get(v["video_id"], ("",))[0]
            shown = "no data" if v["views"] is None else f"{v['views']:,}"
            lines.append(f"    {v['published'].date()}  {shown:>10}  {slug or v['title']}")

    patterns = {}
    for v in videos:
        pattern = local.get(v["video_id"], ("", ""))[1]
        if pattern and v["views"] is not None:
            patterns.setdefault((v["format"], pattern), []).append(v["views"])
    if patterns:
        lines.append("By hook pattern (median 7-day views; differences may be chance):")
        for (kind, pattern), views in sorted(patterns.items()):
            lines.append(f"    {kind}, {pattern}: {statistics.median(views):,.0f} (from {len(views)})")

    subscribers = number(latest["subscribers"])
    lines.append("Subscribers: " + ("no data (hidden)" if subscribers is None else
                                    f"{subscribers:,} (YouTube rounds larger counts)"))
    recent, before = views_per_day(channel_rows, now)
    shown = lambda value: "no data" if value is None else f"{value:,.1f}"
    lines.append(f"Channel views per day: last 7 days {shown(recent)}; the 7 days before {shown(before)}")
    return "\n".join(lines)


def run(argv, client_factory=None, now=None):
    parser = argparse.ArgumentParser(description="Snapshot a channel's numbers and report them.")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--report", action="store_true", help="use saved snapshots only")
    args = parser.parse_args(argv)
    root = args.workspace.resolve()
    now = now or datetime.now(timezone.utc)
    config_file = root / "studio.json"
    if not config_file.is_file():
        raise StatsError(f"no studio.json in {root}: run the start skill first, or give --workspace")
    try:
        config = json.loads(config_file.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise StatsError(f"studio.json is not valid JSON: {error}")
    folder = root / "stats"

    if not args.report:
        query = channel_query(config)
        client = (client_factory or (lambda: Client(read_key(root))))()
        try:
            channel, videos = fetch(client, query, now)
        finally:
            if client.units:
                print(f"quota used: {client.units} units")
        append(folder, "channel.csv", CHANNEL_FIELDS, [channel])
        append(folder, "videos.csv", VIDEO_FIELDS, videos)
        print(f"snapshot saved: {len(videos)} public videos\n")

    text = report(load(folder, "channel.csv"), load(folder, "videos.csv"), local_videos(root), now)
    print(text)
    return text


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        run(sys.argv[1:])
    except StatsError as error:                      # these messages never contain the key
        sys.exit(f"stats: {error}")
