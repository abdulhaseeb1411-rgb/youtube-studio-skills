"""Mechanical checks on one video's script and upload text.

Usage (in the channel folder): python check_pack.py <slug> [--workspace <folder>]

Reads videos/<slug>/script.md and publish.txt, writes videos/<slug>/checks.md, and exits with 1 if
anything failed. It cannot judge whether a claim is true, whether the hook works, whether anything
is copied from outside this folder, or anything about the video file.
"""
import argparse
import re
import sys
from datetime import date
from pathlib import Path

EMOTIONS = {"shock", "fear", "hope", "awe", "curiosity"}
HOOK_WORDS = 12
WORDS_PER_SECOND = 2.5                       # a rough guide for spoken English
SHORT_LIMIT = 180
ALIKE = 0.35                                 # share of 4-word runs also found in an earlier script
BAD_OPENINGS = (r"(hi|hello|hey)\b", r"welcome\b", r"in this video\b", r"today,? (we|i)\b",
                r"have you ever\b", r"what'?s up\b", r"my name is\b")
UNFINISHED = re.compile(r"\bTODO\b|\bTBD\b|_to fill in_|<slug>|lorem ipsum", re.I)
HEADINGS = ("TITLE", "DESCRIPTION", "TAGS", "HASHTAGS", "PINNED COMMENT", "CHAPTERS")


class CheckError(Exception):
    pass


def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def parse_script(text):
    """(front block, {section name in lower case: text})"""
    front, body = {}, text
    block = re.match(r"\s*---\n(.*?)\n---\n", text, re.S)
    if block:
        for line in block.group(1).splitlines():
            key, found, value = line.partition(":")
            if found:
                front[key.strip()] = value.split("(")[0].strip().lower()
        body = text[block.end():]
    sections, name = {}, None
    for line in body.splitlines():
        heading = re.match(r"##\s+(.+?)\s*$", line)
        if heading:
            name = heading.group(1).lower()
            sections[name] = ""
        elif name:
            sections[name] += line + "\n"
    return front, sections


def spoken(text):
    text = re.sub(r"\[[^\]]*\]", " ", text)
    return " ".join(re.sub(r"[*_`>#]", " ", text).split())


def spoken_script(sections):
    return " ".join(filter(None, (spoken(t) for n, t in sections.items() if n not in ("claims", "notes"))))


def runs(text, size=4):
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i:i + size]) for i in range(len(words) - size + 1)}


def check_script(front, sections):
    results = []
    add = lambda level, message: results.append((level, message))

    form = front.get("format")
    add("ok" if form in ("shorts", "long") else "FAIL", f"format is shorts or long (found: {form or 'none'})")
    emotion = front.get("hook_emotion")
    add("ok" if emotion in EMOTIONS else "FAIL", f"hook_emotion is one of {', '.join(sorted(EMOTIONS))} "
        f"(found: {emotion or 'none'})")

    hook = spoken(sections.get("hook", ""))
    if not hook:
        add("FAIL", "a Hook section with a spoken line")
    else:
        first = next(filter(None, map(spoken, sections["hook"].splitlines())))
        count = len(first.split())
        add("ok" if count <= HOOK_WORDS else "FAIL", f"first spoken line is {HOOK_WORDS} words or fewer ({count})")
        bad = any(re.match(pattern, hook, re.I) for pattern in BAD_OPENINGS)
        add("FAIL" if bad else "ok", "does not open with a greeting or a stock phrase")

    words = len(spoken_script(sections).split())
    seconds = words / WORDS_PER_SECOND
    if form == "shorts":
        level = "FAIL" if seconds > SHORT_LIMIT else "warn" if seconds > 60 or seconds < 15 else "ok"
        add(level, f"Short length: {words} words, about {seconds:.0f} s (estimate from English speaking speed)")
    else:
        add("ok", f"{words} words, about {seconds / 60:.1f} minutes (estimate)")

    claims = sections.get("claims")
    if claims is None or not claims.strip():
        add("FAIL", "a Claims section (a table, or the line 'No factual claims.')")
    elif re.search(r"no factual claims", claims, re.I):
        add("ok", "script says it makes no factual claims (confirm by reading it)")
    else:
        rows = [[cell.strip() for cell in line.strip().strip("|").split("|")]
                for line in claims.splitlines() if line.strip().startswith("|")]
        rows = [r for r in rows[1:] if not all(set(c) <= set("-: ") for c in r)]
        missing = [r[0] for r in rows if len(r) < 2 or not r[1]]
        unsure = [r[0] for r in rows if len(r) >= 2 and re.search(r"not verified|unverified|unknown", r[1], re.I)]
        if not rows:
            add("FAIL", "the Claims table has no rows")
        else:
            add("FAIL" if missing else "ok", f"every claim has a source written next to it ({len(rows) - len(missing)} of {len(rows)})")
        if unsure:
            add("warn", f"claims not verified: {'; '.join(unsure)}")
    return results


def parse_publish(text):
    fields, name = {}, None
    for line in text.splitlines():
        if line.strip() in HEADINGS:
            name = line.strip()
            fields[name] = []
        elif name:
            fields[name].append(line)
    return {key: "\n".join(value).strip() for key, value in fields.items()}


def check_chapters(text):
    times = []
    for line in filter(None, (l.strip() for l in text.splitlines())):
        found = re.match(r"(?:(\d+):)?(\d{1,2}):(\d{2})\s+\S", line)
        if not found:
            return "FAIL", f"chapter lines look like '1:23 Name' (bad line: {line})"
        hours, minutes, secs = (int(v or 0) for v in found.groups())
        times.append(hours * 3600 + minutes * 60 + secs)
    good = len(times) >= 3 and times[0] == 0 and all(b - a >= 10 for a, b in zip(times, times[1:]))
    return "ok" if good else "FAIL", "chapters: start at 0:00, at least 3, each 10 s or more apart"


def check_publish(fields, form):
    results = []
    add = lambda level, message: results.append((level, message))

    title = fields.get("TITLE", "")
    if not title or "\n" in title:
        add("FAIL", "a TITLE of one line")
    else:
        level = "FAIL" if len(title) > 100 else "warn" if len(title) > 70 else "ok"
        add(level, f"title length {len(title)} (limit 100; long titles get cut off)")
    description = fields.get("DESCRIPTION", "")
    add("ok" if 0 < len(description) <= 5000 else "FAIL", f"description present, 5000 characters at most "
        f"({len(description)})")
    if re.search(r"[<>]", title + description):
        add("FAIL", "no < or > in title or description (YouTube rejects them)")
    tags = fields.get("TAGS", "")
    if len(tags) > 500:
        add("FAIL", f"tags are 500 characters at most ({len(tags)})")
    hashtags = re.findall(r"#\w+", fields.get("HASHTAGS", ""))
    add("ok" if 1 <= len(hashtags) <= 5 else "warn", f"1 to 5 hashtags ({len(hashtags)})")
    chapters = fields.get("CHAPTERS", "")
    if chapters and form == "shorts":
        add("warn", "a Short does not need chapters")
    elif chapters:
        add(*check_chapters(chapters))
    return results


def check_alike(root, slug, sections, title):
    """Compare with the channel's own other videos only."""
    mine = runs(spoken_script(sections))
    worst, worst_name, same_title = 0.0, None, None
    for other in sorted((root / "videos").glob("*/script.md")):
        if other.parent.name == slug:
            continue
        theirs = runs(spoken_script(parse_script(read(other))[1]))
        share = len(mine & theirs) / len(mine) if mine else 0.0
        if share > worst:
            worst, worst_name = share, other.parent.name
        publish = other.parent / "publish.txt"
        if title and publish.is_file() and parse_publish(read(publish)).get("TITLE", "").lower() == title.lower():
            same_title = other.parent.name
    results = []
    if worst >= ALIKE:
        results.append(("warn", f"{worst:.0%} of the script repeats '{worst_name}': repetitive videos can lose "
                                "monetization"))
    else:
        results.append(("ok", f"script is not a near-copy of this channel's other scripts (highest overlap {worst:.0%})"))
    if same_title:
        results.append(("FAIL", f"title is the same as '{same_title}'"))
    return results


def check(root, slug):
    folder = root / "videos" / slug
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        raise CheckError("a slug is lowercase letters, numbers and hyphens")
    script = folder / "script.md"
    if not script.is_file():
        raise CheckError(f"not found: {script}")
    text = read(script)
    front, sections = parse_script(text)
    results = check_script(front, sections)

    title = ""
    publish = folder / "publish.txt"
    if publish.is_file():
        page = read(publish)
        fields = parse_publish(page)
        title = fields.get("TITLE", "")
        results += check_publish(fields, front.get("format"))
        text += page
    else:
        results.append(("FAIL", "publish.txt is missing"))
    left = UNFINISHED.search(text)
    results.append(("FAIL", f"unfinished text left in: {left.group(0)}") if left else ("ok", "no unfinished text"))
    if not (folder / "shotlist.md").is_file():
        results.append(("warn", "no shotlist.md"))
    results += check_alike(root, slug, sections, title)
    return results


def report(slug, results):
    failed = sum(level == "FAIL" for level, _ in results)
    warned = sum(level == "warn" for level, _ in results)
    lines = [f"# Checks: {slug} ({date.today().isoformat()})", "",
             f"**{'FAILED' if failed else 'Passed'}** the mechanical checks. Failed: {failed}. Warnings: {warned}.", ""]
    lines += [f"- {level}: {message}" for level, message in results]
    lines += ["", "Not checked by this script: whether claims are true, whether the hook works, copying from "
                  "other channels, rights to assets, YouTube policy, and the video file itself.", ""]
    return "\n".join(lines), failed


def run(argv):
    parser = argparse.ArgumentParser(description="Check one video's script and upload text.")
    parser.add_argument("slug")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root = args.workspace.resolve()
    page, failed = report(args.slug, check(root, args.slug))
    (root / "videos" / args.slug / "checks.md").write_text(page, encoding="utf-8")
    print(page)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        sys.exit(run(sys.argv[1:]))
    except CheckError as error:
        sys.exit(f"check: {error}")
