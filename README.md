# YouTube Studio Skills

Skills for [Claude Code](https://claude.com/claude-code) that help one person run a YouTube
channel in any niche: choose it, set it up, research it, write videos, check them and learn from
the numbers.

**It does not make, edit, render or upload videos.** You film or edit with your own tools and you
press upload.

**It is not a proven way to grow.** It organizes the work. It cannot promise views, subscribers or
income, and it is new and little tested (see [What has been tested](#what-has-been-tested)).

## What you need

| Need | For |
|---|---|
| Claude Code, with a plan that lets you use it | everything |
| Python 3.10 or newer ([python.org](https://www.python.org/downloads/)) | setup, research, checks, stats |
| A YouTube Data API key (yours) | research and stats only |

Nothing else to install: the scripts use only what comes with Python. Using the skills counts
against your Claude usage limits.

## Install

Pick one way.

### A. All skills, as a plugin

You also need [Git](https://git-scm.com/downloads) for installing from GitHub. In a terminal, run
`claude`, then type these two lines. Replace `OWNER` with the account name in this page's address:

```
/plugin marketplace add OWNER/youtube-studio-skills
/plugin install youtube-studio@youtube-studio-skills
```

Then close Claude Code and open it again. To get a newer version later:
`/plugin marketplace update youtube-studio-skills`.

Or, if you downloaded the folder instead, give its path in the first line:

```
/plugin marketplace add C:\path\to\youtube-studio-skills
```

The same from a terminal, without opening a session: `claude plugin marketplace add <folder>`, then
`claude plugin install youtube-studio@youtube-studio-skills`.

Skill names then start with `youtube-studio:`, such as `/youtube-studio:start`. If you installed from a
downloaded folder, keep it where it is: Claude Code reads the plugin from it. To remove it:
`claude plugin uninstall youtube-studio@youtube-studio-skills`.

### B. One skill at a time

Copy a folder from `skills/` into your personal skills folder:

- Windows: `%USERPROFILE%\.claude\skills\`
- Mac or Linux: `~/.claude/skills/`

Copy the whole folder, not only `SKILL.md`. Some names are common (`start`, `daily`, `check`,
`stats`): if you already have a skill or command with that name, rename the folder and the `name:`
line inside its `SKILL.md`.

## First steps

1. Make an **empty folder** for your channel and open Claude Code in it. One folder per channel.
2. Ask: "Set up my YouTube channel" (the `start` skill). Answer its questions.
3. No niche yet? "Help me choose a niche."
4. "Set up my channel page", then "Research my niche", then "Plan my videos".
5. For each video: "Make the next one" (the `daily` skill).
6. After uploading: add the video ID where Claude tells you, and take a stats snapshot every day.
7. Once a week: "Weekly review".

## The skills

| Skill | What it does | Needs |
|---|---|---|
| `start` | Creates your channel folder, rules file and decision log | Python |
| `niche` | Compares up to three niche ideas | key helps, not required |
| `research` | Finds videos that beat their own channel's usual views | Python, key |
| `channel-setup` | Name, description, keywords, artwork guidance, checklist | nothing |
| `content-plan` | Backlog and a calendar that fits your time | nothing |
| `packaging` | Title and thumbnail brief | nothing |
| `hook` | The first 3 seconds | nothing |
| `script` | Script with a source for each factual claim | nothing |
| `storyboard` | Shot list to film or edit from | nothing |
| `publish-pack` | Title, description, tags, chapters, upload steps | nothing |
| `check` | Mechanical checks, then a review | Python |
| `daily` | One video's full pack, from topic to checks | works best with the six above |
| `stats` | Snapshots and 7-day views | Python, key, your channel link |
| `review` | Weekly review and decisions | stats |
| `community` | Drafts comment replies | nothing |
| `repurpose` | Shorts from your long video, or a text post | nothing |

Copying `research` or `stats` alone? `research` works with `--query "..."` and no setup. `stats`
needs a file named `studio.json` in your channel folder holding at least:

```json
{ "channel_url": "https://www.youtube.com/@yourhandle" }
```

## Your API key

1. In the [Google Cloud console](https://console.cloud.google.com/), create a project.
2. Enable **YouTube Data API v3**.
3. Create an API key. Restricting it to that API is a good idea.
4. In your channel folder, make a file named `.env` with one line: `YOUTUBE_API_KEY=your-key`

**Never paste the key into the chat, and never share `.env`.** The setup adds it to `.gitignore`.
The API has daily limits; check yours in the console. You must follow YouTube's API terms,
including their rules on storing data.

## What the checks cannot do

The `check` script looks at form: hook length, opening phrases, whether each claim has something
written as its source, upload field limits, and near-copies of your own earlier scripts. It does
**not** know whether a claim is true, whether a hook works, whether something copies another
channel, or whether YouTube will accept the video. Length estimates and opening phrases assume
English.

YouTube can stop paying channels whose videos are mass-produced or repetitive, and its rules
change. Read its current policies yourself. Nothing here is legal advice.

## What has been tested

On one Windows 11 PC with Python 3.12:

- automated tests of the four scripts' logic, with made-up YouTube data and no key;
- a walk-through from an empty folder, and each script skill copied out on its own;
- `claude plugin validate`, and a plugin install from a local folder into a separate, empty setup
  (Claude Code 2.1.335).

**Not tested:** the real YouTube API with these scripts; installing from GitHub; the skills in real
conversations (most are written instructions that no test can run); Python 3.10 or 3.11; Mac,
Linux or a clean computer; languages other than English.

Run the tests yourself from this folder:

```
python -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE) and [THIRD_PARTY.md](THIRD_PARTY.md).

This project is not made or endorsed by YouTube, Google or Anthropic.
