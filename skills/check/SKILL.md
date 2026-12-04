---
name: check
description: Check a video's script and upload text before it is made or uploaded - hook, length, sources, YouTube field limits, repetition, rights and policy risks. Use for "check this video", "is this ready", "review before upload".
---

# Check before upload

## What the files look like

The checker reads `videos/<slug>/script.md`, which starts with a front block and has these sections:

```
---
slug: <slug>
format: shorts        (or long)
hook_emotion: curiosity   (shock, fear, hope, awe or curiosity)
---

## Hook
[picture: ...]
Spoken line.

## Body
## Payoff
## Claims
| Claim | Source | Checked on |      (or the line: No factual claims.)
```

and `videos/<slug>/publish.txt`, with `TITLE`, `DESCRIPTION`, `TAGS` and `HASHTAGS`, each alone on
its line, followed by their text.

## 1. Mechanical checks

From the channel folder (`python3` on Mac or Linux):

```
python "<this skill's folder>/scripts/check_pack.py" <slug>
```

It writes `videos/<slug>/checks.md`. Fix each FAIL and run again. Never change the script to get
round a check, and never edit the checker to make a video pass. Explain each warning.

## 2. Judgment checks

The script cannot do these. Read the files, then add a section `## Review` to `checks.md` (a new
run of the script replaces the file, so add it last). Answer each with yes, no or unsure and one
line:

| Area | Question |
|---|---|
| Hook | Is there a real emotional peak in the first 3 seconds, clear with sound off? |
| Promise | Does the payoff deliver the title and thumbnail? |
| Facts | Open each source: does it say what the script says? If you cannot open it, say unsure |
| Safety | Could following this hurt someone or lose them money? Is the limit stated? |
| Originality | Is any wording, structure or visual taken from another creator? |
| Rights | Does every outside item in `shotlist.md` have a license or permission? |
| Policy | Anything likely to break YouTube's rules or be unsuitable for advertisers? |
| Sameness | Is this clearly different from the last few videos? |
| Disclosure | Is anything AI-made or realistic but not real? |

## 3. Verdict

**Ready**, **fix first** (list), or **do not publish** (why). Then list what nobody has checked.

Passing does not mean the video is accurate, will be approved, or will do well. Never say it does.
Policy advice here is not legal advice; YouTube's current policy pages are the authority.
