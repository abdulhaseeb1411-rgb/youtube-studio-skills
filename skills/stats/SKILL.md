---
name: stats
description: Take a snapshot of a YouTube channel's public numbers and report them without estimating - views 7 days after upload, subscribers, views per day - and read numbers from YouTube Studio. Use for "how is my channel doing", "take a snapshot", "check my stats".
---

# Channel numbers

Needs: a channel folder with `studio.json`, the channel link or @handle in it as `channel_url`,
Python 3.10 or newer, and the person's own API key in `.env`. **Never read or print the key.**

## 1. Snapshot and report

From the channel folder (`python3` on Mac or Linux):

```
python "<this skill's folder>/scripts/track.py"
python "<this skill's folder>/scripts/track.py" --report
```

The first takes a snapshot (a few quota units) and reports. The second only reads saved snapshots.

**Snapshots must be daily.** A video's 7-day views exist only if one was taken within 12 hours of
day 7. A missed day cannot be recovered. If the person wants it automatic, explain the choices
(their computer's task scheduler, or a scheduled task in the Claude app) and set one up only after
they say yes. It only runs while that computer is on.

## 2. Link videos to their folders

After an upload, add the video's ID to the front block of `videos/<slug>/script.md`:

```
video_id: abc123XYZ00
```

(the part after `/shorts/` or `watch?v=` in the link). The report then shows slugs and compares
hook patterns.

## 3. Numbers only YouTube Studio has

Click-through rate, average view duration, retention and "stayed to watch" are not in this public
data. Ask the person to paste them or to save a Studio export in `stats/studio/`. Record them in
`ideas/studio_notes.md` with the date, labeled **owner-reported**. Column names differ between
exports: show what you read and ask if anything is unclear.

## Rules

- Never invent, estimate or round up a number. Missing is "no data".
- Give every number its source and date.
- Report the median beside the average: one big video can distort an average.
- Only public videos appear.
- YouTube's developer rules limit how API data may be stored and shared. Check the current terms
  and keep `stats/` private.
