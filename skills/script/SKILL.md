---
name: script
description: Write a YouTube script for a Short or a long video, with an emotional peak in the first 3 seconds, a payoff that delivers the title, and a source for each factual claim. Use for "write the script", "script this video", "what should I say".
---

# Script

Read `CHANNEL.md`, `videos/<slug>/packaging.md` and the hook already in `videos/<slug>/script.md`.
If there is no hook yet, write one first (the `hook` skill's rule: an emotional peak in the first
3 seconds).

## 1. Facts first

List what the video claims. For each, find a source you can name, or ask the person for their own
experience. **If you cannot support a claim, cut it or say less.** Never invent a source, a number,
a quote or a personal story.

## 2. Shape

**Short** (one idea):

1. Hook (0 to 3 s)
2. Why it matters to the viewer (one line)
3. 3 to 5 steps or turns, each one changing what the viewer sees
4. Payoff: the promise delivered
5. End there. No long goodbye.

**Long video:**

1. Hook, then what they will get (first 30 s)
2. 3 to 7 sections, each with its own small question and answer
3. At each section end, a reason to keep watching that the next section really answers
4. Payoff and one next step

## 3. Words

- Short sentences, everyday words, "you". Explain or show any technical word.
- One idea per line. Read it aloud in your head; cut what you would not say.
- About 2.5 spoken words a second in English (a rough guide): a 45-second Short is about 110 words.
- Match the person's own way of speaking if they have given examples.

## 4. File: `videos/<slug>/script.md`

Keep the front block. Every section except `Claims` and `Notes` is spoken text. Put anything not
spoken in [square brackets].

```
---
slug: <slug>
format: shorts        (or long)
hook_emotion: curiosity
hook_pattern: costly mistake
---

## Hook
[picture: ...] [text: ...] [sound: ...]
Spoken line.

## Body
...

## Payoff
...

## Claims
| Claim | Source | Checked on |
|---|---|---|

## Notes
```

If the video makes no factual claim, write `No factual claims.` under `Claims`. A claim you could
not verify stays in the table with the source `not verified`, and you tell the person.

## 5. Safety

For anything that can hurt someone or cost them money (health, food, electricity, tools, money,
law): say the limit in the script or the description, and give no dangerous detail.

Next step: `storyboard`.

## Rules

- Never copy or rewrite another creator's script. A topic can be reused; the words cannot.
- Do not ask for likes or subscriptions unless the person wants it.
