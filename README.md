# conference-session-picker

An agent skill that turns a multi-track conference grid into **your**
schedule: one pick per time slot, a backup, a reason each fits you, weak
slots called out, questions to ask speakers, all on one printed page.

Conference apps recommend sessions from a few interest checkboxes. Your
coding agent already knows far more about you: what you're building, the
bugs you hit last month, the tools you avoid. This skill has the agent
use that, plus a quick round of questions about what you want from *this*
event, to pick talks.

## Example

A real run for [Day of Data & AI Houston](https://dayofdata.org/2026-12-05-dayofdata1162/)
(December 2026, 5 tracks, 29 talks). The attendee builds local AI search
tools, avoids most Microsoft products but was open to one Microsoft
session, and cared most about the RAG talk. Personal details are made
generic here; your own printout names your actual projects.

![One-page schedule: one pick per slot with reasons, backups, a weak slot called out, and speaker questions](examples/dayofdata-houston-2026.png)

[PDF](examples/dayofdata-houston-2026.pdf) · [HTML source](examples/dayofdata-houston-2026.html)

## What it does

1. **Reads the whole schedule, popup descriptions included.** Titles alone
   mislead. A bundled script downloads any
   [Sessionize](https://sessionize.com)-hosted grid (most community
   conferences: SQL Saturdays, DevOpsDays, Code Camps, meetup days) with
   every session's full description. Other platforms are read with the
   agent's own web or browser tools.
2. **Builds your profile from what the agent already knows:** your
   `CLAUDE.md` / instruction files, saved memories, current project docs,
   and the conversation.
3. **Asks at most three questions about this event,** built from what's on
   the grid. For example: "Half these talks are one vendor's platform. Skip
   them, allow one, or treat them normally?" It also asks your goal for the
   day and any must-see talks or times you'll be away.
4. **Picks** one talk per slot with a backup, gives reasons tied to your
   actual work, says plainly when a slot isn't worth it, and drafts
   questions for the speakers you care most about.
5. **Prints a one-page PDF** (headless Chrome) and checks it really fits on
   one page.

## Install

```bash
npx skills add buck/conference-session-picker
```

Or copy `skills/conference-session-picker/` into your agent's skills directory
(for Claude Code: `~/.claude/skills/`).

Then give your agent a schedule link: *"I'm going to this tomorrow: [schedule link]. Plan my day and give me a printed schedule."*

It isn't one shot. Keep chatting to refine it, e.g. *"swap the 2:20
pick"*, *"I'm leaving at 3"*, *"give me a sharper question for that
speaker"*, and the agent edits the page and reprints it without
fetching the schedule again. In a later session it picks up from the
saved schedule files rather than starting over.

## Requirements

- Python 3.10+ with `lxml` (the fetch script declares it; `uv run`
  installs it automatically)
- Chrome or Chromium for printing, or weasyprint
- `pdfinfo` and `pdftoppm` (poppler-utils) for the one-page check and the
  preview picture; printing still works without them
- `curl` is used as a fallback when Python can't verify HTTPS certificates
  (seen with uv-managed Python on NixOS)

## How the pieces fit

Two scripts do the mechanical parts. The agent does the picking in between,
by following `SKILL.md`.

| Step | Done by | Output |
|---|---|---|
| 1. Fetch the schedule | `scripts/sessionize_fetch.py` | `schedule.json` and `schedule.md`: the whole conference, every talk and description |
| 2. Pick talks for you | the agent | a filled-in copy of `assets/schedule-template.html` |
| 3. Print | `scripts/print_pdf.sh` | your one-page PDF and a PNG preview |

### Fetching a schedule without the skill

The fetch script works on its own. It doesn't pick talks or print
anything; it gives you the full schedule as data.

```bash
uv run --no-project --with lxml python -I \
  skills/conference-session-picker/scripts/sessionize_fetch.py \
  "https://example.org/conference/#schedule" ./out
```

Writes `out/schedule.json` and `out/schedule.md`: every grid cell with
room, local time, UTC start/end, title, speakers and full description. It
uses Sessionize's public embed feeds (`GridSmart` and `Sessions`, with
`?under=True`), the same ones the conference's page loads.

### Printing any HTML page to one page

```bash
skills/conference-session-picker/scripts/print_pdf.sh my-schedule.html
```

Writes `my-schedule.pdf` and `my-schedule.png` next to it, and exits with
status 3 if the page runs past one sheet.

## License

MIT
