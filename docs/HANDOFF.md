# TA Skills rollout and verification

The original pilot was built on a personal Mac. The Gateway pilot below
records the additional Zendesk checks for version 0.8.3.

## 0.8.9 T3 Code pilot, December 22, 2026

Start a new Codex chat and send [`$ta-skills:setup-t3`](../README.md#set-up-t3-code-from-codex).
The agent handles setup after approval. Keep the existing Codex login and
defaults. For a local inspection only, append `Check only.`

On an Apple Silicon Mac, the T3 Code 0.1.17 disk image matched the
release checksum. The app passed signature and Gatekeeper checks.
Installation into a temporary home and a second run both passed.
The bundled Codex 0.179.0
loaded the new skill by name in a clean plugin install. An unrelated
prompt left it out.

With an existing authorized Gateway route and isolated T3 and Codex
homes, the setup created a private copy of an older picker that stopped
at Max. A new T3 thread completed an exact-reply test with no model or
effort flags. Thread readback showed `gpt-6.3-astra` and `persistent`.
The separate direct-provider test used a loopback stand-in and simulated
credentials. It covered a fresh home, an additional Codex instance and
paths with spaces.

Before wider rollout, check a teammate's first sign-in and renewal, the
desktop picker, any approved Claude and Pi routes, and rollback on that
Mac. The Intel installer hasn't been exercised. Keep `stable` unchanged
during the pilot.

## 0.8.8 POC in Google Sheets

`poc-doc` defaults to an editable Google Sheet. Use the Spreadsheets
runtime for the workbook and the Google Drive plugin for native conversion.
The [workbook guide](../plugins/ta-skills/skills/poc-doc/references/sheet-format.md)
includes the fictional example, the output checks and the import procedure.

The sample produced six native tabs. Two cases passed, one had no result
and two decisions remained open. The totals updated in a local edit test.
After creating native dropdown tables, check row 5 and the adjacent cells
for repeated labels. The first import test needed a header correction.

## 0.8.4 pilot

The [installation guide](../README.md#install-the-plugin) now follows GitHub.
To test automatic delivery, we installed 0.8.3 from a temporary HTTP Git
server, advanced `main` to 0.8.4, and started each Codex app server in an
isolated profile. Both the CLI (0.178.0) and the engine bundled with the Mac
app (0.178.0-alpha.5) updated before any upgrade command. Each loaded 13
skills and all 70 installed plugin files matched the new source. This test
doesn't cover a long-running desktop session or an admin-managed workspace.

The diagram script now preserves existing files by default. Choose a new
`--out` folder for a revision. The brief and hours searches sort timestamps
across offsets and report when no selected chat files could be read.
Billable hours groups ready rows by date, customer, project and milestone.
It never writes to Certinia or sends Slack messages. Any future submission
workflow needs a separate review, duplicate checks and readback after each
action. The Gateway and Council skills are unchanged from 0.8.3.

## Gateway pilot, December 16, 2026

The install-multi-model skill now handles both GPT-6.3 Astra and Claude Opus
5.5. Its normal proposal is one shared setup. Check-only and single-model
requests stay scoped to the user's choice. The plugin supplies catalog and
verification scripts. Codex builds the local server from the adapter
instructions on each new installation.

With Codex CLI 0.178.0-alpha.5 on a Zendesk Mac, both models completed live
tests on the existing provider and on a separate local adapter built from
the skill. The latter used the installed pinned runtime, an isolated profile
and a process-supplied Gateway credential. Opus read a random marker from a
temporary file. Direct Astra also passed without the adapter. An upgrade
on a copy of the previous picker retained all 12 entries, added Astra and
made no further change on a second run.

Before promoting to stable, test a new teammate's installation including
fresh npm dependency resolution, their own sign-in and renewal, desktop
startup and a new chat for each model. Check the original default still
works. Exercise rollback on that machine. Other platforms remain unverified.

## 1. Publish from the repository root

The root manifest is `.agents/plugins/marketplace.json`. Its local path
`./plugins/ta-skills` resolves inside the Git checkout Codex manages.
Keep both IDs (`zendesk-ta` and `ta-skills`) and that path stable. The
older version folders are snapshots. Do not copy the plugin into another
version folder or publish a bundle for routine updates.

Follow [Change a skill](../README.md#change-a-skill). Merges to `main`
reach the pilot. Review the diff before merging, since updates include
scripts as well as skill instructions. If a separate `stable` branch is
needed for a wider rollout, promote only an exact revision tested by the
pilots: `git push origin <tested-commit-id>:refs/heads/stable`. Do not
direct anyone to `stable` before that branch exists on the remote.
The old bundles have their own branch history.

## 2. Choose one installation method

### Individual pilot

Use the [two install commands](../README.md#install-the-plugin). New users
and users switching from an old local install run the same commands once.
A folder registration (`marketplace add "$PWD"`) stays local. A Git
registration follows the branch at Codex startup, provided Git can reach
GitHub. Check with `codex plugin list --marketplace zendesk-ta`.

To check delivery, start with the prior release installed from Git.
Publish the new version, restart Codex, then check the version and
the changed behavior in a new chat **before** running any upgrade command.
If needed, retry only this marketplace with
`codex plugin marketplace upgrade zendesk-ta`.

To temporarily return to a local snapshot, register the archived
[0.8.3 folder](../ta-skills-0.8.3/ta-skills/) by absolute path and run
`codex plugin add ta-skills@zendesk-ta`. This stops Git updates. Use the
normal install commands to rejoin the pilot. Changing the plugin does
not undo Gateway configuration.

### Optional workspace distribution

An admin can [import the marketplace from GitHub](https://learn.chatgpt.com/docs/enterprise/plugin-management)
instead of asking each TA to configure a Git source:

1. Go to **Admin > Plugins > Add > Import marketplace**.
2. Enter `https://github.com/patrickfang1124/TA-skills`, leave Path empty
   and select the pilot branch `main` or a previously promoted `stable`.
3. Review the import and choose **Available** or **Installed** for the
   intended roles. Members still need their own service access.

New marketplace imports sync daily by default. Check the workspace sync
and installed version separately from the local startup test. This is an
admin rollout option, not something the public repository enables by itself.

## 3. Gateway access for council

Nothing in this repository holds a credential. Council's Gateway helper looks
for the `CODEX_OPENAI_API_KEY` environment variable, then the installed `aigw`
token command. Each TA signs in with their own account:

```text
aigw --url https://ai-gateway.zende.sk login
```

Each TA then sends the plugin prompt in
`plugins/ta-skills/skills/council/START-HERE.md` once per workspace. Council
checks three provider families and reports what is blocked.

## 4. Checks to rerun inside Zendesk

These could not be proven outside Zendesk.

| Check | How |
| --- | --- |
| A second TA receives an update | On the selected branch, verify the prior version, publish a change, restart Codex for Git installs or wait for workspace sync, then check the new version and behavior without reinstalling. |
| Council reaches Claude through the Gateway | `python3 <council>/scripts/gateway_member.py --protocol anthropic --model <approved Claude model> --provider anthropic --smoke-test` |
| Council reaches a third provider family | Same helper with `--protocol openai` and the approved Z.ai model. |
| Council's OpenAI member runs | Check that `codex` is on PATH inside a Codex chat's shell. If not, council should use native sub-agents or the Gateway helper for the OpenAI member. |
| Skills behave on the models TAs have | Run each skill once on a real but non-sensitive task. |
| Python is present | Council's helpers, the diagram script, the page and customer-safe checks, the ledger validator, the run log and the chat search need Python 3.9 or newer on each TA's machine. |
| A TA can save a personal preference | In the desktop app, tell a skill "from now on, always ..." and confirm it writes `~/.ta-skills/<skill-name>.md`. The app may ask for approval, because the file is outside the project folder. |
| A problem report reaches the repository | Run `report-problem` once on a harmless example and approve it. Confirm an issue appears, or that the saved file and the address to paste it into are given when GitHub's command-line tool is missing. |
| Run tests before publishing | Run the command in [AGENTS.md](../AGENTS.md). If enabling Actions later, the archived [test workflow](../ta-skills-0.8.3/ta-skills/.github/workflows/tests.yml) is a starting point. |
| The Datadog skill reaches the logs | Connect Datadog in Codex as the Zendesk Datadog MCP client guide describes, with your US or EU application key, then run `aiaa-log-troubleshooter` on one real conversation ID. This skill has never run against Datadog. |
| Usage counts work in the desktop app | Use two skills in the ChatGPT desktop app, then say "share my TA skills usage" and confirm both are counted. |
| The model setup works | On a second Zendesk machine, run `$ta-skills:install-multi-model` for both models, confirm Astra and Opus answer in new desktop chats, then confirm rollback restores the old setup. |
| The diagram editor opens | Run `visualize-architecture` once and confirm the editor page loads in the browser. |
| A standard POC opens in Sheets | Run poc-doc from fictional evidence. Confirm all six tabs, dropdowns, Zendesk colors, review counts, private access and no HTML. On a test copy, mark one decision resolved and confirm only the unresolved count drops. |
| Connectors a TA's Codex has | List the connectors in a TA's chat (Gmail, Slack, Calendar, Zendesk, Drive, Gong), and whether zdtechservices is reachable by connector or only by browser. `customer-brief` and `billable-hours` depend on it. |
| Skills can read their own shared files | Each skill keeps its own copy of the shared pieces. Check that a skill reads its `references/` files, and whether it can read another skill's folder (`design-doc` and `technical-discovery` already call scripts in neighbouring skills). |
| `bro` runs only when called | Confirm Codex honours `allow_implicit_invocation: false`: an unclear answer should not start `bro` on its own. |
| Local chat search | Run `search_local_chats.py` from `customer-brief` inside a Codex chat. It should find recent chats, or report `"searched": false` with a reason if the sandbox cannot read them. |
| Certinia from a Codex chat | Confirm the TA can read their own timecard and identify existing rows. Keep this release read-only. |
| A rehearsal of the hours flow | Run the read-only review twice for one week and check already recorded entries and unapproved estimates stay out of the remaining grid. |

## 5. What was verified on the personal Mac (2026-11-22)

Codex CLI 0.169.0-alpha.11.1, model `gpt-6.1-terra`, fictional data only.

| Check | Result |
| --- | --- |
| Install from a Git repository | Passed. A stand-in Git server on the same Mac played the role of GitHub. |
| Update reaches an installed plugin | Passed. See the update test below. |
| A new chat lists the three skills | Passed, as `ta-skills:council`, `ta-skills:poc-html` (now `design-doc`), `ta-skills:technical-discovery`. |
| `technical-discovery` | Passed. Asked one question with a labeled guess, then wrote a record with confirmed, assumed and unknown items. |
| `poc-html` (now `design-doc`) | Passed. Produced the HTML page, an editable diagram and a ZIP that passed integrity and link checks. |
| `council` | Partly proven. A two-provider review completed and returned one combined report: an OpenAI member (`gpt-6.1-terra`, Codex helper) and an Anthropic member (`claude-opus-5-5`, Claude Code helper, standing in for the Gateway route). A full council needs three provider families, which needs the Gateway. `codex` and `claude` had to be added to PATH for the helpers to find them. |
| `visualize-architecture` | Passed. Codex chose a sequence diagram for an API flow and a swimlane for a refund process, wrote the specs, and ran the script. Both files opened as editable drawings in the Excalidraw editor page. |
| Design document in print | Passed after fixes. Printed to PDF from Chrome and checked page by page. |
| Design document under stress | Passed after fixes. Long names, a pale customer colour, a 25-row table, a six-system diagram and a screenshot. |
| Personal preferences survive updates | Passed. `visualize-architecture` followed a preference file in `~/.ta-skills/`, `technical-discovery` saved a new preference there when asked, the plugin's own files were unchanged, and the files were still there after the plugin was refreshed. |
| Release lane | Passed. With the plugin installed from the stand-in Git server on `stable`, a change pushed to `main` alone did not arrive when Codex started. After `main` was promoted to `stable`, the next start installed it. |
| `report-problem` | Passed, except sending. From a fictional complaint Codex wrote the report with the setup list (plugin version, source, branch, revision, operating system, Codex, Python, tools), left out the customer's name and a fake key, and saved it as a file. Filing the issue with GitHub's command-line tool was not tested: it is not installed on this Mac. |
| `stakeholders` | Passed, except sending. From fictional notes and a discovery record Codex wrote the stakeholder list with channels and gaps (no security reviewer named, one day-to-day contact), a sourced work summary with an honest "at risk" status, and separate drafts for the customer sponsor and the account team. Hours appeared only in the internal version. Nothing was sent; sending through chat or email tools was not tested. |
| `aiaa-log-troubleshooter` | Partly proven (2026-11-30). Without a Datadog connection it said so, gave the exact manual query and the setup pointers, and asked for no key. On a synthetic log export built from its own first review case it reported the 30 minutes from webhook to confirmed send, the 29-minute gap after the failed cleanup and the 58-second successful attempt, and did not invent a retry or claim inbox delivery. Never run against live Datadog. |
| `share-usage` | Passed, except sending (2026-11-30). It counted the two test chats above and itself, showed the count, and saved it as a file because GitHub's command-line tool is not installed here. |
| `install-multi-model` | Only its safety behaviour was checked (2026-11-30), in a sandbox that cannot change files. A plain request for Claude in the model picker did not start it. Called by name, it inspected, found no Gateway provider on this Mac, stopped, and showed the plan without installing or changing anything. The setup itself has never been run from this plugin. |
| Gateway helper against a stand-in | Passed, 5 unit tests. Proves request and response handling only. |
| Real Gateway | Not tested. Not reachable from this Mac. |

Update test: with version 0.1.0 installed from the stand-in Git server, a
change to `technical-discovery` was committed as 0.1.1 and pushed. After
`codex plugin marketplace upgrade`, the installed copy was 0.1.1, and a new
chat quoted the changed sentence from the 0.1.1 path. No reinstall was needed.
The same refresh also worked without a version change.

Automatic update test: with 0.2.1 installed from the stand-in Git server, 0.2.2
was pushed and no upgrade command was run. Starting Codex once (`codex exec`)
replaced the installed copy with 0.2.2. This was run with the command-line
Codex; the desktop app uses the same start-up check
(https://github.com/openai/codex/issues/38401) but was not tested here.

## 6. Design review of the design document (2026-11-22)

The design document template was reviewed for visual polish over seven rounds
by five models from different providers. Each round used fresh reviewers who
saw only the current page (1280px and 390px screenshots, the rendered HTML and
the template) and no earlier scores.

| Reviewer | R1 | R2 | R3 | R4 | R5 | R6 | R7 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6.2 Astra | 7 | 8 | 8 | 8 | 8 | 8 | 8 |
| Claude Opus 5.5 | 6 | 7 | 8 | 8 | 7 | 8 | 8 |
| Gemini 4 Neon | 7 | 7 | 7 | 7 | 8 | 8 | 8 |
| Muse Wonder Full 1.0 | 6 | 7 | 7 | 7 | 7 | 7 | 7 |
| Kimi K3.1 Pro | 6 | 8 | 8 | 8 | 8 | 8 | 8 |

Scores are opinions out of 10, not measurements. In rounds 6 and 7, four of
the five reviewers scored it 8 and one scored it 7. Later rounds mostly raised
points of taste, several of which reversed advice from earlier rounds, so the
template was left at the round 7 state plus the small fixes listed in the Git
history after it.

After the review the summary panel was changed from black to Zendesk green
(Fern) at Patrick's choice, and the print layout and diagrams were reworked.
Those changes were checked by eye and by tests, not re-scored.

The review looked only at the template with fictional content. It did not
cover the official Zendesk logo, the Vanilla Sans typeface, or Zendesk's own
brand team's opinion.

## 7. Known gaps

- The Excalidraw editor page downloads the Excalidraw program from the public
  CDN `esm.sh`. If Zendesk's network blocks it, the page shows a static picture
  and tells the user to open the `.excalidraw` file at excalidraw.com instead.
  Check which of the two Zendesk allows. The diagram itself is never uploaded.
- `--open` uses the machine's default browser. Check it behaves inside the
  Codex app's sandbox on a Zendesk machine.
- `billable-hours` (which replaced `billable-work-ledger` and
  `certinia-time-entry`), `customer-brief` and `zendesk-monitor-assume` were
  built from the architect's own copies and made portable. Only their scripts
  were tested (unit tests). None was run against a real calendar, mailbox,
  zdtechservices or Certinia, because none is reachable outside Zendesk.
  `billable-hours` stops at the review grid until the Certinia check in section
  4 passes.
- Renamed and merged skills read the old preference files
  (`~/.ta-skills/poc-html.md`, `billable-work-ledger.md`,
  `certinia-time-entry.md`) and offer to move them to the new name.
- The design document shows "Zendesk" as text until the official logo is
  added. Download the primary logo from the Zendesk brand portal and save it as
  `plugins/ta-skills/skills/design-doc/assets/zendesk-logo.svg`.
- The design document uses the public Zendesk brand colors. It has not been
  reviewed by Zendesk's brand team, and the brand typeface (Vanilla Sans) only
  appears on machines that have it installed.
- `stakeholders` is a first draft adapted from public templates. Its list of
  usual roles and its four audiences are guesses at how the team works; replace
  them with the team's own. Sending an update through Slack or email from
  Codex depends on which tools Zendesk has connected and was not tested.
- `aiaa-log-troubleshooter` was ported from the consultant harness as it stood
  on 2026-11-17 and has never been run against Datadog. Each TA needs Datadog
  access to the AI agents log index and a Datadog connection in Codex; the
  harness sets that connection up for its users, and this plugin does not.
  Check with the harness's maintainers whether a newer version exists.
- `share-usage` counts a chat when the skill's instructions file was opened in
  it. That was checked with the command-line Codex only. Chats run with the
  option not to keep a record are not counted.
- `install-multi-model` pins its two packages but not the packages they depend
  on. Generating a lockfile on a machine where the setup works, and bundling
  it, would fix what gets installed.
- The scripts were run on macOS only. `validate_ledger.py` needs time-zone
  data that Windows does not ship with Python, so treat Windows as untested.
- `technical-discovery` is a first draft written without Zendesk's own
  discovery prompts. Replace its question areas with the team's when available.
- `install-multi-model` still relies on Codex to write the shared adapter
  from instructions on each new machine. Both routes passed the CLI pilot
  above. Test a fresh install and desktop rollback with another TA before
  promoting the update.
- The design document's check script (`check_customer_safe.py`) is a backstop.
  It cannot read pictures, so the TA still looks at every screenshot and reads
  the page before sending it.
- Council's files name the Gateway address and internal Zendesk links. That is
  by design: the helper only ever talks to that one address. Keep the
  repository private.
- If a TA already has a standalone `council` skill, both copies appear. Council
  reports the conflict; removing the older copy is the TA's choice.

## 7a. Validation of the merged package on the personal Mac (2026-12-01)

Version 0.8.0 with all 13 skills, Codex CLI 0.171.0-alpha.13, model
`gpt-6.1-terra`, fictional data only. Nothing here touches Zendesk's systems.

| Check | Result |
| --- | --- |
| Install from Git on `stable` | Passed. All 13 skills arrived. |
| Release lane | Passed. A change on `main` alone did not arrive; after promoting the tested commit, the next start installed it. |
| What a new chat lists | Passed. 11 skills; `bro` and `install-multi-model` stay hidden until called by name. |
| Tests | Passed on Python 3.9.6 and 3.12.8 (72 tests at the time; 83 after the second review's fixes). |
| `technical-discovery` | Passed. Wrote a record with a requirement register, confirmed, assumed and unknown items. |
| `visualize-architecture` | Passed. Chose a sequence diagram and wrote the editable file, picture and editor page. |
| `design-doc` | Passed. Page, diagram and ZIP produced; the page check and the customer-safe check both passed; looked right at 1280px and 390px. |
| `stakeholders` | Passed. List, summary and two drafts; nothing sent. |
| `customer-brief` | Passed from a notes file. Ranked what the architect owes, with overdue items first. No connectors were available. |
| `billable-hours` | Passed up to its gate. Built the grid from a calendar export, held the unconfirmed call and the estimate for review, counted nothing on the leave day, and stopped before saving anything. |
| `zendesk-monitor-assume` | Passed its refusal path. With no browser or Monitor access it said so and guessed no ids. |
| `aiaa-log-troubleshooter` | Passed on a synthetic export, as on 2026-11-30. |
| `bro` | Passed when called by name. |
| `report-problem`, `share-usage` | Passed. Each saved its report as a file because GitHub's command-line tool is not installed here. The usage count included every run above. |
| Council helpers | Offline checks only. The Gateway helper's preflight passed; the Codex and Claude helpers reported that their command-line tools are not on PATH. |

Found and fixed during this run: a long label on a decision's side branch sat on
top of the decision box at phone width.

Still only checkable at Zendesk: everything in section 4.

## 8. Package review (2026-11-30)

Four model providers reviewed the whole package at version 0.6.0, each on its
own and read-only. A fifth reviewer (Kimi) could not run because its
subscription had reached its monthly limit. Two internal reference pages (the
Gateway page and the Datadog log reference) were kept out of the review.

Three rounds were run, each with fresh reviewers who were not shown earlier
ratings. The ratings are for readiness to hand to a pilot group, out of 10.

| Reviewer | Round 1 (0.6.0, 10 skills) | Round 2 (0.8.0, 13 skills) | Round 3 (0.8.1) |
| --- | --- | --- | --- |
| GPT 6.2 Astra | 6/10 | 6/10 | 6/10 |
| Claude Opus 5.5 | 7/10 | 7/10 | 7/10 |
| Gemini 4 Neon | 7/10 | 7/10 | 7/10 |
| Muse Wonder Full 1.0 | 6/10 | 8/10 | 8/10 |
| Kimi K3.1 Pro | no score | no score | no score |

Kimi could not run in any round: its subscription had reached its monthly
limit. The ratings stayed level while each round's findings were fixed, because
every round turned up a new set of edge cases, mostly in the checking scripts.
The fixes after round 3 (version 0.8.2) have not been reviewed again.

Fixed in version 0.6.1:

- `certinia-time-entry` (since replaced by `billable-hours`, which shows a
  review grid before it saves or sends) now shows the planned rows before the first save, and
  shows each message and its recipient before sending.
- Problem reports no longer show a local folder path, a token in a Git
  address, or the names of files other than this plugin's preference files.
- Usage counts report only this plugin's skill names and skip the list of
  installed skills that every chat receives.
- The page checker catches more ways a page can reach the network, leaves a
  customer logo alone, allows more than one diagram, and compares each cell
  label with its column heading.
- The diagram script breaks long words to fit, explains malformed specs,
  keeps its ids unique, and limits the editor page to the Excalidraw CDN.
- The ledger validator warns when counted time overlaps excluded time or a day
  passes 12 counted hours.
- Promotion to `stable` now names the tested commit; council's resume step
  works for the plugin copy; the hours and stakeholder skills no longer claim
  the same request.

Not changed, with the reason:

- The wording problems in `poc-html` and the dense wording of the two billing
  skills were held for the merge of the other skill set, which replaced those
  files. After the merge (version 0.8.0), `design-doc` names a default
  variant, says how the ZIP is named, and runs its checker by full path; the
  shortcuts to skills that are not bundled were already gone.
- Council's own files stay as their author wrote them; only the plugin
  section was changed.
- The summary panel's counts are not checked against the tables, because a
  count does not say which table it comes from.

### Second round (2026-12-01)

The same four providers, with fresh reviewers who were not shown the first
round's ratings, reviewed the merged package at version 0.8.0 (13 skills).
Fixed in version 0.8.1:

- `billable-hours`: nothing is saved in Certinia before the grid is approved,
  even after the rollout gate is removed. The run log now tells a saved draft
  from a submission and two milestones on one day apart, and refuses to mark
  an action when the log is missing.
- The local chat search says when its result was cut at the limit, and both
  skills that use it search by account with a high limit.
- The customer-safe check no longer prints a secret it finds, checks two-letter
  account names, and decodes pictures whose data is wrapped over lines.
- `stakeholders`, `visualize-architecture` and `aiaa-log-troubleshooter` now
  carry the shared customer-file rules: ask before writing inside a Git
  repository, and no customer or personal names in the preferences folder.
- `install-multi-model` stops if its folders already exist, says that the
  third-party package handles the Gateway credential, and only deletes folders
  it created.
- Problem reports show no local path at all. Usage counts a skill only when it
  was opened or called by name, not when its path is mentioned.
- The page checker also catches redirects, link pings and form buttons that
  post elsewhere.
- Diagram boxes grow to show all of their text; text far too long is refused
  with a plain message; phone-width flowcharts keep their detail line.
- The questionnaire check command now includes the customer's name; `bro` is
  documented as called by name; ledger timestamps with fractional seconds
  parse on Python 3.9.

Not changed, with the reason:

- Council's own files, including its starter prompt, stay as published.
- An existing diagram file is still overwritten when its spec is run again:
  the spec is the source, and the skill asks first when the user has edited
  the drawing.
- Customer-facing stakeholder drafts are shown to the TA for approval but are
  not run through the customer-safe check script.

### Third round (2026-12-01)

Fresh reviewers at version 0.8.1. Three of the four said the package is fit for
a pilot. Fixed in version 0.8.2:

- The customer-safe check finds more kinds of credential (JSON-style values,
  private keys, cloud access keys, basic authorization and cookie headers),
  refuses an account list that is not a table instead of passing, and no
  longer mistakes an API route such as `/users/me` for a local file path.
- The page checker refuses script hidden in attributes or in an encoded
  address, and its phone-label check now runs on the template's real tables.
- No skill writes a customer's name, an ID or a person's name into the
  preferences folder; a test covers every skill.
- `zendesk-monitor-assume` only looks unless asked, and shows each change
  before saving it.
- `share-usage` sends counts only, with no free-text comment; it dates each
  use by its own record and still counts when the report skill is unreadable.
- The chat search uses the Codex profile in use and hides JSON-style secrets.
- `billable-hours`: under the gate no run log is started; the plan's shape is
  written out with its week; milestones are always given; one message per
  person.
- `install-multi-model` offers to clean up after a failed check and stops its
  server on rollback.
- The template no longer tells a model to draw diagrams by hand.

Not changed, with the reason:

- The reviewer who called the hours gate a blocker read "save nothing" as "write
  no file". The gate is about Certinia and Slack; the ledger file in the
  working folder is the skill's purpose and follows the customer-file rules.
- Council's own starter prompt still uses the short name `$council`. It is part
  of the published council package.
- The run log does not compare hours or notes; a row that changes after it was
  saved is brought back to the TA by the exact-grid rule in the skill.
