---
name: start
description: Set up a new YouTube channel workspace. Asks about niche, audience, format, goals, budget, time and upload rhythm, then creates the folder, the channel rules file and the decision log. Use for "start my channel", "set up my YouTube studio", or when no studio.json exists yet.
---

# Start a channel workspace

The person you are talking to is the channel owner. Use plain words. They may be a beginner.

## 1. Look first

If the current folder already has `studio.json`, this channel is set up. Show its main settings and
ask what to change. Do not run the setup again over it.

If the folder holds unrelated files (a code project, another channel), say so and ask for an empty
folder. One folder is one channel.

## 2. Ask

Ask in small groups, three or four questions at a time. Offer a suggested answer for each. Accept
"I don't know": record it as undecided, never invent it.

1. **Channel:** name (or working name), and whether the channel already exists.
2. **Niche:** the subject, in one sentence. Undecided is fine: run the `niche` skill after setup.
3. **Audience:** who watches, and what they want from it. Language of the videos.
4. **Format:** Shorts, long videos, or both. Face on camera, voice only, or neither.
5. **Time and money:** hours a week they can really give; monthly budget (0 is fine).
6. **Rhythm:** uploads per week, usual upload time and time zone.
7. **Goals:** what matters first (for example average views per video, subscribers, sales).
8. **Limits:** topics or styles they will never do.
9. **Notion:** only if they ask for it. The files in the folder are always the main record.

Suggest a rhythm that fits their hours. If it does not fit, say so plainly.

## 3. Create the workspace

Write the answers to a temporary JSON file outside the workspace, with these keys (leave out what is
unknown):

```json
{
  "channel_name": "", "niche": "", "audience": "", "language": "en",
  "formats": ["shorts"], "presence": "voice only",
  "hours_per_week": 5, "budget_monthly": "0", "uploads_per_week": 3,
  "upload_time": "18:00", "timezone": "Europe/London",
  "goals": ["average views per video", "subscribers"], "never": [],
  "research_queries": []
}
```

`formats` holds `shorts`, `long` or both. For `research_queries`, propose 5 to 10 searches a viewer
in this niche would type, and let the person edit them.

Then run the script in this skill's folder:

```
python "<this skill's folder>/scripts/init_workspace.py" --answers <file> --workspace <channel folder>
```

(On Mac or Linux the command may be `python3`.) The script never overwrites an existing file. Report
any file it kept.

## 4. Finish

- Read `CHANNEL.md` back in a few lines and ask the person to correct it.
- Record the first decision in `decisions.md` (the format is at the top of that file).
- If they want YouTube research, tell them they need a YouTube Data API key: they create it in the
  Google Cloud console (enable "YouTube Data API v3", then create an API key) and put it in `.env`
  in the channel folder as `YOUTUBE_API_KEY=...` themselves. **Never ask them to paste a key into
  the chat, and never read or print `.env`.**
- Name the next step: `niche` if the niche is undecided, otherwise `channel-setup` or `research`.

## Rules

- Never create accounts, upload, post or schedule anything for them.
- Never promise views, subscribers or income.
