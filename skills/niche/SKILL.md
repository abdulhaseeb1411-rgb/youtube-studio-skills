---
name: niche
description: Choose or test a YouTube niche. Compares up to three niche ideas on demand, competition, whether the person can keep making it, and monetization risk, then records the choice. Use for "what niche should I pick", "is this niche good", "help me choose a channel topic".
---

# Choose a niche

## 1. Learn about the person

Read `CHANNEL.md` if it exists. Otherwise ask: what do they know well or enjoy, what can they show
or film, hours a week, budget, language, face or no face, and what they want from the channel.

Offer at most **three** niche ideas. A good niche is narrow enough that you can name its viewer:
"cheap meals for students who have one pan", not "food".

## 2. Look for evidence

In this order, and say which you used:

1. **YouTube data:** if the `research` skill is installed and there is a key, run its script for
   each niche with `--plan` first, then with 3 to 5 `--query` values a viewer would type. Tell the
   person the total search cost before running.
2. **Web search or the person's own observations:** label these as weaker.
3. Nothing: write "no data".

## 3. Compare

| Question | What to look at |
|---|---|
| Do people watch it? | Standout videos found, and how recent |
| Can a small channel break through? | Standouts from channels with few subscribers |
| Can you make 30 videos? | List 30 topic ideas. If you stall at 10, say so |
| Can you make it well with your time, skill and budget? | Hours per video, what must be filmed or made |
| Will it be accurate and safe? | Health, money, legal and dangerous topics need real care and sources |
| Monetization risk | Reused or near-identical content, other people's footage or music, topics advertisers avoid |

Give each a rating of good, fair, weak or unknown with one line of reason. No made-up scores, search
volumes or earnings figures.

## 4. Decide

Recommend one and say what would change your mind. The person chooses.

If this folder is a channel workspace:

- write `niche_report.md` (the table, evidence with dates, the 30 topic ideas, what is unknown);
- update `niche`, `audience` and `research.queries` in `studio.json`, and the table in `CHANNEL.md`,
  after the person agrees;
- add a row to `decisions.md` with a checkable expectation and a date to look again (for example:
  after 10 uploads).
