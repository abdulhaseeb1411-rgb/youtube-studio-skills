---
name: publish-pack
description: Write everything needed to upload one video - title, description, tags, hashtags, chapters, pinned comment, disclosure advice and upload steps. The person uploads. Use for "write the description", "tags", "chapters", "ready to upload".
---

# Publish pack

Read `CHANNEL.md`, `videos/<slug>/packaging.md` and `videos/<slug>/script.md`. Write
`videos/<slug>/publish.txt` with these headings, each alone on its line, in capitals:

```
TITLE
One line.

DESCRIPTION
First two lines: what the viewer gets, in the words they would search.
Then details, sources, safety note, credits.

TAGS
comma, separated, words

HASHTAGS
#One #Two #Three

PINNED COMMENT
A real question or a useful extra.

CHAPTERS
0:00 First section
0:45 Second section
2:10 Third section
```

- **Title:** the one from packaging, 100 characters at most.
- **Tags:** a few; 500 characters at most in total.
- **Hashtags:** 1 to 5 that fit.
- **Chapters:** long videos only, and only from the real edited video's times. Ask for them. The
  first is 0:00, at least three, each 10 seconds or more apart. Delete the heading for a Short.
- **Credits:** every license that asks for one.

These limits can change; YouTube's help pages are the authority.

Run the `check` skill if it is installed.

## Tell the person

1. Watch the finished video once, with sound, on a phone.
2. Upload it yourself in YouTube Studio and paste the fields.
3. Answer **"Made for kids?"** truthfully.
4. Answer **"Altered or synthetic content?"** truthfully, using the definition shown there. Say what
   in this video is AI-made or realistic but not real.
5. Note the link, date and time, mark it uploaded in `ideas/backlog.md`,
   and add `video_id: ...` to the front block of `script.md` so stats can match it.

## Rules

Never upload, post or schedule. No keyword stuffing, no misleading tags, no other channels' names
to catch their searches.
