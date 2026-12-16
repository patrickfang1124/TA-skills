# Original design notes for the TA Skills plugin

Historical planning document. For the current skills and their permissions,
see the [plugin guide](../README.md#start-using-it). Billable hours is
read-only in Certinia. Submission and messaging below are proposals.

Source: `skills.zip` from Drive (2026-11-22). It holds 102 `SKILL.md` files:
97 skills plus 5 Codex system skills under `.system`. Compared against the
plugin on branch `ta-skills-plugin` (council, poc-html, technical-discovery).
Decisions come from two interviews with Patrick on 2026-11-22. Revised after
council rounds 1 and 2. Built on 2026-11-23 (plugin version 0.4.0) on top of
main, which had meanwhile added `visualize-architecture`, so the plugin now has
these 7 skills plus `visualize-architecture`.

## Who and what it is for

- **Users:** Technical Architects only. Most are beginners with agents. End
  customers read the design document; TAs read everything else.
- **TA work covered:** discovery, design documents, a daily catch-up across all
  customer accounts, and weekly hours in Certinia. TAs build small POCs (one or
  two sessions) with Codex directly; no skill builds them, but the design
  document records what the POC proved.
- **Rule for inclusion:** a skill earns its place only if a TA would use it
  regularly.

## The plugin: 7 skills

| # | Skill | Built from | What it does |
|---|---|---|---|
| 1 | technical-discovery | the repo version, plus evidence rules from your zip version, plus to-questionnaire | Asks one question at a time, in three modes. **Prep:** grills the TA before a call and produces the questions to take in. **Live:** the TA pastes the customer's latest answer and gets one neutral next question back (Codex cannot hear the call). **After a call:** reads a transcript or notes and asks only about the gaps. Writes a discovery record with a **requirement register** (ID, source, verified or not, acceptance check, owner) that the design document reads. Can turn the open items into a questionnaire for the customer's technical owner. |
| 2 | design-doc (renamed from poc-html) | the repo skill, plus a short checklist from your `tdd` skill | The branded HTML design document for the end customer. Adds a checklist of about 25 lines, a **POC evidence** section, a separate internal-notes file, and a customer-safe release check. |
| 3 | council | the repo skill, unchanged | Multi-model review through the Zendesk Gateway, run on design documents and POCs. The one power-user skill. The design document must not depend on it. |
| 4 | customer-brief | your skill, rewritten | An all-accounts daily sweep, on demand in chat, plus a single-account catch-up. |
| 5 | billable-hours | your billable-work-ledger and certinia-time-entry, merged | The weekly flow below. |
| 6 | zendesk-monitor-assume | your skill, small edits | Customer Zendesk browser access only through Monitor. |
| 7 | bro | your bro and wait-what, merged | Restates the last answer in plain words. Runs only when the TA calls it. |

## Shared pieces

Codex may not let a skill read files outside its own folder (unverified). So
each skill that needs a shared piece keeps its own copy, and a test keeps the
copies identical.

| Piece | Used by | What it is |
|---|---|---|
| `active-accounts.md` | customer-brief, billable-hours, design-doc check | How to list the TA's accounts (below). |
| `plain-writing.md` | discovery, design-doc, customer-brief, billable-hours | The unslop and bro rules, run as a last pass. Each output opens with a short plain summary. Customer documents and messages get the full unslop pass. |
| `scripts/search_local_chats.py` | customer-brief, billable-hours | Optional search of the TA's local Codex chats. Code fixes: default to the computer's own timezone instead of `America/Chicago`, drop the Cursor search, parse timestamps safely on Python 3.9, and report "not searched" cleanly when Codex's chat files cannot be read. |

### Where customer files are saved

`~/.ta-skills/` holds only each TA's preferences and high-level notes about
their use of the skills (which skill ran, when, and the name of what it
created). Customer details never go there; a TA who wants to share details with
the maintainers uses the report-problem skill. Discovery records,
questionnaires, internal notes, the hours ledger, the run log and the
active-accounts list go in the chat's working folder. Before writing into a Git
repository, a skill warns the TA and waits. The active-accounts list is rebuilt
on each run. These rules are the shared `references/customer-data.md`.

### The active-accounts step

1. Engagement tickets assigned to the TA in zdtechservices, including technical
   assists with no Certinia assignment.
2. Certinia assignments that are active now. For hours, also assignments that
   were valid on each work date, including projects that have since closed.
3. Recent Slack, email and calendar activity, to catch accounts the first two
   miss. Mark these as "found by activity, not confirmed".
4. If access is limited, accept a list from the TA and label the result
   partial.

Merge aliases of the same account (for example a short name and the legal
name) into one row. The output is a plain list: account, project, which source
found it, and confirmed or not, followed by any source that could not be
searched. The design-doc check takes this list as an input file
rather than fetching it.

## Changes per skill

### 1. technical-discovery

- Start from the **repo version**, which is written for TAs and asks one
  question at a time. Your zip version is written for consultants handing work
  to a TA and asks questions in batches.
- Write explicit instructions for each of the three modes: what starts it, what
  it asks, and what it writes. The repo version today has only "grill" and
  "prepare".
- Replace the repo version's rule that every question carries a best guess with
  the zip version's rule: offer a recommendation only when evidence supports
  one, and otherwise ask a neutral question. A forced guess anchors the answer.
- Use one set of evidence labels. The repo record uses Confirmed / Assumed /
  Unknown; map the zip version's Observed / Inferred / Assumed onto it rather
  than running both.
- Bring over from the zip version: the requirement register
  (`references/packet-format.md`), and
  `references/interface-readiness.md` (for example, "a screenshot is not an API
  contract").
- **New rule:** do not fill one customer's discovery from another customer's
  chats, notes or memory. (The zip version only limits sources when the host
  says so.)
- Remove the zip version's rule that design work needs "an explicit invocation
  of the tdd skill". Point to the design-document skill.
- Put the questionnaire template in `references/questionnaire-template.md`.
  Questionnaires run the same customer-safe release check as the design
  document.
- Give three example prompts in the skill and the README: prep, a pasted live
  answer, and transcript follow-up.

### 2. design-doc

- **Rename** `poc-html` to `design-doc`, but only after the template redesign in
  the other thread has merged, to avoid conflicts. Until then, change only its
  display name and triggers. The rename touches the skill folder,
  `tests/test_package.py` (line 40), `AGENTS.md` (lines 49 to 61), `README.md`
  (lines 10 and 36), `docs/HANDOFF.md` (lines 97, 99, 114, 120 and 123),
  `technical-discovery/SKILL.md` (line 142) and the `plugin.json` long
  description.
- **Remove the mentions of six skills that are not bundled**: `generate-diagram`,
  `doc-editor`, `capture-current-revisions`, `make-pages-interactive`,
  `build-poc` and `refine-doc` (`SKILL.md` lines 41, 163, 166, 171 and 220 to
  226). They are allowed because they say "when installed", but a beginner gains
  nothing from them, and the `$` and `/` forms break the AGENTS.md rule to name
  skills in plain words.
- Add the checklist from `tdd`: evidence labels, requirement IDs traced to
  acceptance checks, separate owners, where identity comes from, retries and
  duplicates for anything that writes data, sources cited next to claims (from
  the dropped research skill: primary sources such as official docs or the
  customer's API contract, not a summary of them), and "writing a design does
  not authorise changing the customer's system".
- Add **POC evidence**: the question the POC answers, one expected case and one
  failure case run in sandbox, what happened, and what is still untested. With
  no POC yet, the document is a proposed design with open acceptance checks.
- The internal-notes file also holds a resume note for two-session POCs: where
  the runnable POC lives, what was last observed, and the next check.
- **POC guardrails** (about 10 lines, shared with discovery's next steps): build
  in sandbox unless production is confirmed, keep secrets out of POC files,
  remove secrets from captured output before it goes into the notes, and list
  every object the POC created with how to remove it.
- **Customer-safe release check**, in three parts:
  1. **Build the ZIP from a list of approved files.** Raw evidence and internal
     notes live outside the export folder.
  2. **Script** (`scripts/check_customer_safe.py`, Python standard library,
     with a test). It scans the HTML and every text file in the ZIP, including
     SVG, link targets and embedded data (text inside `data:` URIs is decoded
     first; embedded images are left to the TA's review), using word-boundary
     matching. It also accepts a single file, which is how it checks a
     questionnaire. It fails
     on Slack links (`zendesk.slack.com`), `monitor.zende.sk`, zdtechservices,
     Gateway hostnames, `@zendesk.com` addresses, local paths, template
     placeholders, token patterns, links into the internal notes, and names from
     the active-accounts list other than this customer. Without that list, it
     says so.
  3. **TA review.** The TA looks at every screenshot, which a script cannot
     read, and reads the rendered page once before it is sent. The script is a
     backstop. The skill reports "automated checks passed", never "customer
     safe".
- Instance links point to the customer's own Zendesk address
  (`<subdomain>.zendesk.com/admin/...`), never to Monitor.
- When sending work to council, send only the excerpts council may see.
- Add triggers: "TGD", "solution design", "design document".

### 4. customer-brief

- Most of today's sources go when personal setup is removed: your account
  workspace, the Cursor skills, the local Zendesk wrapper and the
  context-distill pipeline. Rewrite it around connectors and the
  active-accounts step, not as a search-and-replace.
- **Opening line:** one sentence naming what is waiting on the TA today (from
  the dropped ketchup skill). Then what changed per account, then the TA's
  actions, kept separate from work other people own.
- **Default window:** since the start of the previous working day, stated at the
  top. Older open commitments stay visible even if nothing happened in the
  window. The brief ends with which sources were searched, and never calls an
  unsearched source checked.
- Triggers: "brief me", "catch me up on X", "what's on my plate today", "what do
  I owe customers".

### 5. billable-hours

"How many hours did I work?" runs steps 1 and 2 and shows the grid. It never
opens or writes to Certinia. "Do my hours" runs everything.

1. **Find billable projects** with the active-accounts step.
2. **Gather hours** from every available source: tracking calendar, Sent email,
   Slack, meetings, zdtechservices and local chats. Tracked, reported,
   estimated and unknown hours stay separate, and the skill never invents hours.
   `validate_ledger.py` must pass.
3. **Check Certinia and save drafts** for rows whose hours are already settled
   (tracked, reported, or an estimate the TA accepted earlier). First confirm
   the tenant, resource, week, assignments, milestones and existing entries.
   Some blockers show up only when saving, so saving drafts first means the grid
   shows real blockers.
4. **Show the review grid:** hours by day and customer with a note of the work
   each day, the proposed estimates awaiting approval, the exact rows to submit,
   the blocked rows, and each Slack message with its recipient. Messages go only
   to a **confirmed** project owner, with the evidence. "Likely" owners appear
   as drafts the TA sends by hand.
5. **On approval: submit and send.** The approval covers that exact grid; if any
   hours, recipient or message change afterwards, the TA approves again. A
   reply like "approve all except row 4" is fine; a vague "looks good" gets one
   confirming question. The skill saves any estimates the TA approved,
   validates again, submits the drafts that read back correctly, and sends the
   confirmed messages. If something new blocks after approval, it goes back to
   the TA and gets no message.

**Run log.** Each submission and message is logged in
`hours-<week start>.log.json` in the working folder, by `scripts/run_log.py`. Entries are keyed
by week, project and date, and by week, recipient and project. On a rerun, the
skill reads the log and checks both systems first, and never repeats a
completed action. If the log is missing, or an outcome cannot be confirmed in
Certinia or Slack, that action is held and the TA decides.

**No browser for Certinia:** stop after the grid and give a copy-paste daily
breakdown plus the Slack drafts.

**Rollout gate, written into the skill itself:** until saving drafts,
submitting in Certinia and sending in Slack have each been verified on a
Zendesk install (including that a saved draft can be edited or deleted), step
3 only reads Certinia, and the skill stops at the grid with the copy-paste
breakdown and message drafts.

The source skills saved drafts and submitted only when asked. Patrick chose
submit-on-approval for this plugin.

Triggers: "do my hours", "fill my timecard", "log my time", "Certinia".

### 6. zendesk-monitor-assume

- Add one line: zdtechservices is an internal instance and is not opened
  through Monitor.
- Add plain triggers such as "open the customer's sandbox" and "check the
  customer's Zendesk", and one line on where to find the account and user IDs.

### 7. bro

- Keep the name (Patrick's choice). Copy wait-what's `agents/openai.yaml`, which
  sets `policy.allow_implicit_invocation: false`, so bro runs only when called.
  Give it the display name "Bro (plain language)". Add a test for the setting.
- Drop wait-what's dependence on glossary files and the ASD-STE100 standard.

## Plugin-wide edits

- No names, customers or machine paths. Precisely:
  - Remove the author's name, local paths and customer aliases from the
    original customer-brief instructions and local context.
  - Remove the author's name and account workspace from billable-work-ledger.
    Resolve both skills' resources relative to their installed folders.
  - certinia-time-entry has none of these.
- Script paths work from the plugin folder.
- Update `plugin.json`: its description, and starter prompts for discovery, the
  design document, "brief me" and "do my hours".
- Give every skill a plain display name in `agents/openai.yaml` (for example
  "Customer Zendesk access" for zendesk-monitor-assume).
- Extend the README's "Say this to start" table to all seven skills, with a
  column saying what each one writes or sends.
- Tests, standard library only: the customer-safe check, ledger fixtures
  (eligibility and overlaps), the run-log key rules, a rerun after a stop at
  each step of the hours flow that repeats nothing, plugin-relative paths,
  bro's setting, and the shared copies being identical.
- Raise the plugin version with each change.

## Dropped

| Skills | Why |
|---|---|
| tdd | Useful ideas move into the design-document checklist. Word/TGD export, cover rules and the local generator are left out. |
| to-questionnaire | Merged into discovery. |
| unslop, wait-what | Become the shared plain-writing rules; wait-what merges into bro. |
| ketchup | Its opening-line structure moves into customer-brief. |
| adversarial-check, adversarial-review | Patrick uses council instead. |
| arena | No clear use, and it would need a rewrite for Codex. |
| diagnosing-bugs, prototype, research, handoff | Not used in TA work. handoff's resume note, research's primary-source rule and diagnosing-bugs' redaction rule move into the design document. |
| wizard | Generates setup scripts for steps only a person can do. Not TA work. |
| grill-me, grilling, mattpocock-grill-me, mattpocock-grilling, grill-with-docs | Discovery covers them. |
| mattpocock-tdd, pstack-tdd | Test-driven development, and the name clashes with "TDD". |
| to-spec, to-tickets, triage, wayfinder, implement, implement-spec, setup-matt-pocock-skills, ask-matt, code-review, pr, retro | Issue-tracker process for long builds. |
| codebase-design, improve-codebase-architecture, domain-modeling, architect, correct, no-comments, typescript-best-practices, blast-radius | Large-codebase engineering. |
| poteto-mode, poteto-help, setup-pstack, all 24 `principle-*` | One engineer's personal style framework. |
| swarm, interrogate, figure-it-out, show-me-your-work, reflect, recall, automate-me | Tied to Cursor; will not run in Codex as written. |
| statechart, create/maintain-verification-skill, create/maintain-formal-verification-skill, benchmark-checklist | Advanced verification. |
| how, why, teach, mattpocock-teach, ketchup-video, in-your-own-words, sharpen | Personal conversation habits. |
| technical-writing, writing-for-agents | Covered by the plain-writing rules. |
| mcp-autorefresh, make-bot-ui | Tied to Patrick's own setup. |
| `.system/*` | Codex already ships these. |

## Council suggestions not taken

- **A skill that builds POCs:** Patrick does not use the build helpers. POC
  building stays with Codex itself; the design document records the evidence.
- **Cutting or renaming bro:** Patrick chose the name.
- **Dropping live discovery:** Patrick wants it. It is defined as
  paste-the-answer, one question back.
- **Merging the design document's two variants (config links and screenshots)
  into one:** the template is being redesigned in another thread right now.
  Revisit after that lands.

## Open checks at Zendesk

Run these first, in one session on a real TA install, before writing the
skills. Checks 1 to 3 decide how the shared pieces and two whole skills are
built.

1. Which connectors a TA's Codex has (Gmail, Slack, Calendar, Zendesk, Drive,
   Gong), and whether zdtechservices is reachable by connector or only by
   browser.
2. Whether Codex at Zendesk has a browser tool for Certinia, and whether a saved
   draft can be edited or deleted afterwards. This and Slack sending decide the
   rollout gate.
3. Whether a skill can read files outside its own folder, whether Codex honours
   `allow_implicit_invocation: false`, and whether the sandbox can read Codex's
   local chat files.
4. Council: Gateway access and model mappings (see `docs/HANDOFF.md`).
5. A rehearsal of the hours flow on a Zendesk install, including a rerun after
   the first submission succeeds.
