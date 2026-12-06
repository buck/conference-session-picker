---
name: conference-session-picker
description: Turn a conference's session grid into a personal, one-page printable schedule for the user, with one pick per time slot, a backup, the reason each fits them, weak slots called out, and questions to ask speakers. Use when the user shares a conference, meetup-day, SQL Saturday, DevOpsDays, Code Camp or similar schedule link and asks what to attend, to plan their day, to match sessions to their interests, or for a printed schedule. Reads the popup session descriptions too (built-in support for Sessionize-hosted grids).
---

# Conference session picker

Turn a multi-track conference grid into the schedule *this* user should
follow. The value is in the matching: you usually know far more about the
user than a conference app's "pick your interests" form does. Use it.

## 1. Get the whole schedule, descriptions included

Titles alone mislead. A "Power BI" talk can really be about writing agent
skill files, and an "AI" talk can be a vendor pitch. Read every description
before picking.

**Sessionize events** (most community conferences; look for
`sessionize.com/api/v2/<id>/view/...` in the page source, or popups that open
session/speaker modals). Run the bundled script with a new, empty output
directory, since the downloads are untrusted:

```bash
uv run --no-project --with lxml python -I <skill-dir>/scripts/sessionize_fetch.py \
    "<schedule page URL or Sessionize ID>" "<new empty dir>"
```

It writes `schedule.json` (room, local time, UTC start/end, title, speakers,
full description, and `service: true` for breaks/keynotes/lunch) and a
readable `schedule.md`. Read `schedule.md` in full. If the user has no `uv`,
run it with any Python that has `lxml`.

**Other platforms** (Pretalx, Sched, a hand-built page): fetch the page and
the per-session pages. If descriptions only appear after a click, use a
browser tool to open each popup. Don't pick from titles alone. If some
descriptions really can't be retrieved, say which talks you picked on title
only.

Also note the **venue address, the date and the time zone** from the event
page. Sessionize's grid text is in the event's local time; the `*_utc`
fields confirm it.

## 2. Build the attendee profile from what you already know

Before asking anything, gather what the user's setup already says about them:
their global and project instruction files (CLAUDE.md or equivalent), saved
memories, the current project's README/plan documents, and this
conversation. Look for:

- What they are building right now, and the specific problems they've hit
  (a talk about "data that passes every check but is wrong" lands harder
  when you can name the bug they had last month).
- Tools and stacks they use, and ones they've said they avoid.
- Working rules that reveal values, e.g. "drafts only, I send" pairs
  with talks about human approval steps.
- Anything the user says in the request itself ("I don't use Microsoft
  products, but maybe one session"). Their stated rule wins over your
  inference.

If that yields little (a fresh setup, no instruction files), also ask what
they work on and what they're curious about lately, as part of the
questions below.

### Ask about this event: one short round, always

Files tell you who the user is, not what they want from *this* day. Those
preferences ("I don't use that vendor's products, but maybe one session",
"I'm here to meet people", "I leave at 2") change the picks more than
anything in their files, and you can't infer them. So after reading the
grid and the profile, and before picking, ask **one round of at most three
questions**. Build them from what the grid actually contains, and give
concrete options (with a question/picker tool if you have one):

- **Over-represented themes.** If a vendor, product or track dominates
  (e.g., half the talks are one vendor's platform): "Skip these, allow one,
  or treat them like everything else?"
- **Goal for the day.** Learn something for a current project, scout new
  areas, meet specific people, or a mix?
- **Must-see or constraints.** A talk they're already set on, a slot they'll
  miss (arriving late, leaving early), a person they want to talk to.

Skip any question the user already answered in their request, and skip the
round entirely if they've covered all three. Don't stretch it into a long
interview: if one answer reveals something big, one follow-up at most.

## 3. Pick

For each time slot:

- **One main pick and one backup**, both from that slot. The backup should
  differ in kind (e.g., hands-on tool vs. strategy talk), not be the
  second-closest match.
- **The "why" must be specific to this user**: name their project, tool,
  bug or habit. "Relevant to your interests" is not a reason.
- **Say when a slot is weak.** If nothing fits, recommend the hallway track
  and who to go find (a speaker from an earlier talk), with the best-available
  session as the alternative. Don't dress up a poor fit.
- **Honor stated exceptions literally.** "Maybe one vendor session" means
  exactly one; pick the one with the most transferable ideas and tag it.
- **Prefer staying in one room** when two picks are close; note it if the
  plan keeps them in one room most of the day.
- Read past the vendor branding: a talk's description often reveals a
  general method that's useful whatever stack the user has.

Also draft **2–3 questions** for the speaker of the talk the user cares most
about (and one for any other talk where a sharp question is obvious). Base
them on the gap between the abstract and what the user has actually built.

**Write them to be asked out loud, to someone who hasn't seen your
reasoning.** A terse, accurate question can still get a blank look. Each
question should:

- **Start with a short setup** that anchors it to what the speaker covers
  ("When VECTOR_SEARCH has a WHERE clause...").
- **Cover every real option,** especially the newest one. "Before or after?"
  fails if the interesting answer is "inside the index search, as of the
  latest release."
- **End with why it matters**, in a few plain words ("...because filtering
  afterward can quietly return fewer than the top 10").
- Use the speaker's own vocabulary, not the user's project jargon.

Example. Weak: *"Does VECTOR_SEARCH filter on WHERE clauses before or after
the DiskANN search, and how is recall checked?"* Better: *"When VECTOR_SEARCH
has a WHERE clause, is the filter applied before the DiskANN search, after
it, or inside it now? I ask because filtering afterward can quietly return
fewer than the top 10."*

## 4. Print it

Copy `assets/schedule-template.html`, fill it in, and print to PDF:

```bash
google-chrome --headless=new --disable-gpu --no-pdf-header-footer \
  --user-data-dir="$(mktemp -d)" \
  --print-to-pdf="<out>.pdf" "file://<abs path>.html"
```

(`chromium`, `google-chrome-stable` or `chrome` may be the binary name.
Without Chrome, `pandoc` + a LaTeX engine or `weasyprint` work too.)

**It must fit on one page.** Check with `pdfinfo <out>.pdf | grep Pages`.
If it spills over, tighten the "why" text first, then margins and type size.
Render page 1 to PNG (`pdftoppm -r 70 -png -singlefile`) and look at it
before handing it over.

Name it `<Event>-<YYYY-MM-DD>-schedule.pdf`. Save it where the user's own
instructions say files like this go (a sync folder, the project directory);
otherwise put it in the current directory and say where it is. Keep the
filled-in HTML next to it so the schedule can be edited and reprinted.

## 5. Report briefly

Reply with a compact table (time, room, pick, one-line why) and the file
path. Don't repeat the full descriptions; the user has the conference site
for that.
