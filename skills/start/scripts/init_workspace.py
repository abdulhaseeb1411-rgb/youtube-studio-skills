"""Create a channel workspace from the owner's answers. Never overwrites a file.

Usage: python init_workspace.py --answers answers.json [--workspace <folder>]
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "CHANNEL.template.md"
UNDECIDED = "undecided"
FORMATS = {"shorts", "long"}
FOLDERS = ("research", "ideas", "stats", "reports", "videos")

DECISIONS = """# Decision log

One row per decision. **Expected** must be something that can be checked later.
Status: Pending, Worked or Failed. Mark Worked or Failed only when data supports it.

| Date | Decision | Reason | Expected | Actual | Status |
|---|---|---|---|---|---|
"""

GITIGNORE = """# keys never go into Git
.env
# YouTube API data: check YouTube's developer rules before keeping or sharing it
research/*.csv
research/quota_log.json
stats/
"""

ENV_EXAMPLE = """# Copy this file to .env and put your own key after the = sign. Never share .env.
YOUTUBE_API_KEY=
"""


class SetupError(Exception):
    pass


def as_list(value, name):
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise SetupError(f'"{name}" must be a list of text')
    return [item.strip() for item in value if item.strip()]


def text(answers, key):
    value = answers.get(key)
    if value is None or str(value).strip() == "":
        return UNDECIDED
    return " ".join(str(value).split()).replace("|", "/")      # one line, and safe inside a table


def settings(answers):
    formats = as_list(answers.get("formats"), "formats") or ["shorts"]
    if set(formats) - FORMATS:
        raise SetupError(f'"formats" may only hold {sorted(FORMATS)}')
    keys = ("channel_name", "niche", "audience", "presence", "hours_per_week", "budget_monthly",
            "uploads_per_week", "upload_time", "timezone")
    made = {key: answers.get(key) for key in keys}
    made.update({
        "language": answers.get("language") or "en",
        "formats": formats,
        "goals": as_list(answers.get("goals"), "goals"),
        "never": as_list(answers.get("never"), "never"),
        "research": {
            "queries": as_list(answers.get("research_queries"), "research_queries"),
            "relevance_language": answers.get("language") or "en",
            "region": answers.get("region") or "",
            "lookback_days": 30,
            "max_searches_per_day": 40,
            "min_views": 10000,
            "outlier_multiple": 3,
        },
    })
    return made


def channel_rules(answers, made):
    page = TEMPLATE.read_text(encoding="utf-8")
    values = {key: text(answers, key) for key in
              ("channel_name", "niche", "audience", "presence", "hours_per_week", "budget_monthly",
               "uploads_per_week", "upload_time")}
    values["timezone"] = "" if not answers.get("timezone") else text(answers, "timezone")
    values["language"] = made["language"]
    values["formats"] = ", ".join(made["formats"])
    values["goals"] = "\n".join(f"{i}. {goal}" for i, goal in enumerate(made["goals"], 1)) or UNDECIDED
    values["never"] = "\n".join(f"- {item}" for item in made["never"]) or "Nothing listed yet."
    return page.format(**values)


def write_new(path, content, made, kept):
    if path.exists():
        kept.append(path.name)
        return
    path.write_text(content, encoding="utf-8")
    made.append(path.name)


def main():
    parser = argparse.ArgumentParser(description="Create a channel workspace.")
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        answers = json.loads(args.answers.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise SetupError(f"could not read the answers file: {error}")
    if not isinstance(answers, dict):
        raise SetupError("the answers file must hold one JSON object")

    config = settings(answers)
    root = args.workspace.resolve()
    root.mkdir(parents=True, exist_ok=True)
    made, kept = [], []
    for folder in FOLDERS:
        (root / folder).mkdir(exist_ok=True)
    write_new(root / "studio.json", json.dumps(config, indent=2, ensure_ascii=False) + "\n", made, kept)
    write_new(root / "CHANNEL.md", channel_rules(answers, config), made, kept)
    write_new(root / "decisions.md", DECISIONS, made, kept)
    write_new(root / "CLAUDE.md", "Read and follow the channel rules:\n\n@CHANNEL.md\n", made, kept)
    write_new(root / ".gitignore", GITIGNORE, made, kept)
    write_new(root / ".env.example", ENV_EXAMPLE, made, kept)

    print(f"workspace: {root}")
    print(f"created ({date.today().isoformat()}): {', '.join(made) or 'nothing'}")
    if kept:
        print(f"already there, left unchanged: {', '.join(kept)}")
    if "CLAUDE.md" in kept:
        print('note: add the line "@CHANNEL.md" to your CLAUDE.md so the rules are loaded')
    if ".gitignore" in kept:
        print('note: make sure your .gitignore lists ".env"')


if __name__ == "__main__":
    try:
        main()
    except SetupError as error:
        sys.exit(f"setup: {error}")
