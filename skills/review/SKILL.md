---
name: review
description: Weekly channel review - what the numbers show, guesses about why, one or two tests, next week's topics, and decisions with results that can be checked later. Use for "weekly review", "why did this video do badly", "what should I change", "channel meeting".
---

# Weekly review

Read `CHANNEL.md`, `decisions.md`, `ideas/backlog.md`, `ideas/studio_notes.md` and the last report
in `reports/`. If `reports/<today>.md` exists, show it and ask before redoing it.

## 1. Numbers

Run the `stats` skill's report (`--report` if a snapshot is already saved today). If it cannot run,
say so and treat the numbers as **no data**. Numbers the person types in are labeled
**owner-reported** with the date.

## 2. What happened

- Compare videos at the same age (7-day views), Shorts and long videos separately.
- With fewer than 5 measured videos, there is too little to name winners and losers. Say so.
- Give likely reasons as **guesses**, each with what would test it.
- Close open decisions: fill in **Actual**; mark Worked or Failed only if the data supports it,
  otherwise leave Pending and say what is missing.

## 3. Targets

If there are no targets and the channel has at least 14 days of data, propose monthly targets from
its own numbers. Set them only after the person agrees. Never use other channels' numbers as a
target.

## 4. Decide

- At most 1 or 2 tests at a time, one change each. Write what result counts as a win **before**
  the test.
- Next week's topics from the backlog, no more than the person's hours allow.
- Log each decision in `decisions.md` with a reason and a checkable expected result.
- Anything on the "ask first" list in `CHANNEL.md` goes to the person as a question and is not done.

## 5. Report: `reports/<date>.md`, about one page

1. Last week against targets (a short table; "no data" or "no target yet" where true)
2. Decisions and why; past decisions now closed
3. Next week: topics and make dates
4. What was not checked
5. Questions for the person, each with your recommendation

Make no videos or scripts during the review. Never promise growth.
