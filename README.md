# Canvas ChatGPT Connection

An agent skill for ChatGPT (Work and Codex) that keeps track of your **Canvas LMS** courses: new announcements, deadlines, missing submissions, grades and teacher feedback. It saves a course overview with source links on your computer and can set up a daily morning check.

Works with any school that uses Canvas. It is **read-only**: it never submits, posts or changes anything in Canvas. Not affiliated with Instructure or any school.

## What you get

- **A current overview** (`CANVAS-CURRENT.md`): new or changed announcements, missing submissions, recently graded work, upcoming deadlines from Planner, unread discussions and new course material, each with a link back to Canvas.
- **Per-course archives** of announcements, assignments, modules, pages, files, discussions and quizzes, so changes between syncs are detected.
- **Optional Google Drive check** of your study group's folder in the same pass.
- **Optional daily check** that reports only what is new since the last run.

## Get started

In the ChatGPT desktop app, open a **Work** chat (choose **Local** if asked) and write:

> Fetch https://github.com/davidadamjeff/canvas-chatgpt-connection locally, read the skill's SKILL.md and help me do my first Canvas check.

Or install it in **Codex**:

> Install the skill from https://github.com/davidadamjeff/canvas-chatgpt-connection/tree/main/.agents/skills/canvas-chatgpt-connection and help me do my first Canvas check.

After installing in Codex you can call it with `$canvas-chatgpt-connection`. See [OpenAI on Chat, Work and Codex](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex).

The assistant will ask for your school's Canvas address (for example `https://yourschool.instructure.com`) and then pick one of two modes.

### Mode 1: API sync (recommended)

1. **Create a token** in Canvas: **Account → Settings → + New Access Token**, then copy it. Some schools disable this; ask your Canvas support, or use browser mode.
2. The assistant gives you a link to a form that runs **on your own computer**. Paste the token there and click **Continue**. The token never goes through the chat.
3. The assistant verifies the account, lets you pick courses and runs the first sync.

Needs Python 3.10+ and curl. You don't have to open a terminal; the assistant runs the script.

### Mode 2: Browser only

No token or Python needed. The assistant opens Canvas in its built-in browser, you log in yourself, and it reads your courses from there:

> Open https://yourschool.instructure.com with @Browser and let me log in myself. Check new announcements and deadlines for the coming week, link to the Canvas sources and save the overview in my local Canvas-Study folder.

## Your data

- Everything is stored in `~/Canvas-Study/` (private, mode 0700). Course data, `installation.json` and the token backup (`.study-tools/token-backup.yaml`) stay there and never go into Git.
- The token is sent only to your school's Canvas API; the script refuses requests to any other host.
- Canvas content the assistant reads to answer you may be processed by ChatGPT.
- The Inbox is fetched only when you explicitly ask, without marking messages as read.
- Canvas remains the official source for anything that matters.

## Running the script yourself

```bash
cd .agents/skills/canvas-chatgpt-connection/scripts
python3 sync_canvas.py setup --canvas-url https://yourschool.instructure.com   # prompts for token, pick courses
python3 sync_canvas.py sync            # fetch and write ~/Canvas-Study/CANVAS-CURRENT.md
python3 sync_canvas.py sync --inbox    # also fetch the Canvas inbox
python3 sync_canvas.py status          # last run, no network
```

## Program guides

[`references/programs/`](.agents/skills/canvas-chatgpt-connection/references/programs/) holds optional knowledge about specific programs: course codes, where instructions usually live, which parts are group vs individual. It currently has one example (University West, Sweden). Pull requests with guides for other programs are welcome.

## Upgrading from the Swedish version

Earlier versions stored data in `~/Canvas-studiestod/` with Swedish file names. If that folder exists and `~/Canvas-Study/` doesn't, the script keeps using the old folder. To switch, rename it to `~/Canvas-Study` (old file names are still read).
