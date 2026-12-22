# Working in this repository

This repository is a Codex plugin marketplace with one plugin, `ta-skills`, for
Zendesk Technical Architects. Git installs follow `main` for the pilot.
Codex checks for updates on startup. Keep the marketplace and plugin names
stable. Edit the root package, not the archived `ta-skills-0.8.x/` folders.
Only promote a tested commit to `stable` after the pilot. Never commit to
`stable` directly.

## Layout

```text
.agents/plugins/marketplace.json       marketplace "zendesk-ta", lists the plugin
plugins/ta-skills/.codex-plugin/plugin.json   plugin manifest and version
plugins/ta-skills/skills/<skill>/SKILL.md     one folder per skill
tests/                                 checks, Python standard library only
tests/fixtures/                        example diagram specs
.github/ISSUE_TEMPLATE/                the problem report shape, same as report-problem
docs/HANDOFF.md                        rollout steps and verification status
```

## Checks

Run before every commit. Needs Python 3.9 or newer and nothing else.

```text
python3 -m unittest discover -s tests -v
```

For local development only, use an isolated Codex home. Adding a local
source to your regular profile can replace the Git registration:

```text
codex plugin marketplace add /absolute/path/to/this/repository
codex plugin add ta-skills@zendesk-ta
```

A local marketplace is copied at install time. After an edit, run
`codex plugin add ta-skills@zendesk-ta` again and start a new chat.

## Rules

- No credentials, tokens, customer data or customer names. Each person supplies
  Gateway access through their own approved sign-in.
- No paths from one person's machine. A test enforces this.
- Skills must work on a standard Zendesk Codex install. Do not depend on a
  skill, tool or model that is not bundled here unless the text says to use it
  only when it is installed.
- Do not assume the frontier OpenAI model. Technical Architects do not have it.
- Raise the plugin `version` with every change to a skill.
- Every skill reads the user's own preferences from
  `~/.ta-skills/<skill-name>.md` and saves lasting preferences there, so a
  person's changes survive updates. A test enforces the mention. Keep it when
  you add a skill, and never tell people to edit the installed plugin files.
- Customer details never go in `~/.ta-skills/`. It holds preferences and
  high-level notes only. Customer files go in the chat's working folder; see
  `references/customer-data.md` in the skills that write them.
- Four shared pieces are copied into each skill that uses them, because a skill
  may not be able to read another skill's folder: `references/plain-writing.md`,
  `references/customer-data.md`, `references/active-accounts.md` and
  `scripts/search_local_chats.py`. A test keeps the copies identical, so edit
  one and copy it to the others.
- `bro` runs only when called (`agents/openai.yaml`,
  `allow_implicit_invocation: false`). A test enforces it.
- Skill names inside the plugin are namespaced, for example
  `ta-skills:council`. When one bundled skill mentions another, name it in
  plain words rather than with a `$` shortcut.

## Design document (design-doc)

`plugins/ta-skills/skills/design-doc/assets/tdd-template.html` is the one
template every design document starts from. It fixes the Zendesk brand layer
and leaves one customer value, `--customer-accent`, plus slots for the
customer's name and logo.

- The Zendesk colors come from https://www.zendesk.com/company/brand-guidelines
  (Coconut, Licorice, Matcha, Fern, Shamrock, Cactus, Pineapple, Sesame). A test
  pins the values. Change them only when the brand guidelines change.
- The Zendesk logo is not in this repository. Download the official primary
  logo from the Zendesk brand portal and save it as
  `plugins/ta-skills/skills/design-doc/assets/zendesk-logo.svg`. Until then the
  template shows the word "Zendesk" as text. Never redraw the logo.
- The brand typeface is Vanilla Sans. The template asks for it by name and
  falls back to system fonts, because the font file is not bundled.
- The layout rules in `SKILL.md` (edges, grouping, visuals before text, quiet
  default states, no nested boxes) are adapted from
  https://www.youtube.com/watch?v=neE6wOuBIP8.
- The template must stay self-contained: no scripts, no network resources.
- `scripts/check_page.py` is what keeps pages consistent when a mid-tier model
  fills the template. It checks placeholders, the palette, both diagram
  drawings and their text length, cell labels, contents links, group counts and
  the contents disclosure. When you add a template rule a model could break,
  add a check for it and a test in `tests/test_package.py`.
- To see a change, install the plugin locally, ask Codex for a design document
  from fictional evidence, and look at the page at 1280px and 390px wide. A
  design review of the template ran on 2026-11-22; its result is in
  `docs/HANDOFF.md`.

## POC in Google Sheets (poc-doc)

The standard POC uses `poc-doc/scripts/make_sheet.mjs` with the optional
Spreadsheets runtime. Keep its palette in sync with the HTML template.
Run a copy of the builder with the bundled Node and `@oai/artifact-tool`
as described in `references/sheet-format.md`. The plugin does not ship
dependencies. Keep the Python package checks independent of this runtime.
To include the workbook export tests, set `TA_SHEETS_RUNTIME` for the
test command to the absolute folder containing `bin/node` and `node_modules`.

Use the fictional `references/sheet-example.json` for the import check.
Test a blank result, a failed case and a resolved decision on a local copy.
Check the entire header row after creating the native tables in Sheets.
The customer checker reads the workbook package, including rich text and
link targets. Never commit generated workbooks or customer inputs.

## Diagrams (visualize-architecture)

`plugins/ta-skills/skills/visualize-architecture/scripts/diagram.py` turns a
small JSON spec into an Excalidraw file, a local editor page, an SVG, and a
block for the design document. The model writes the spec; the script does the
layout. Keep it that way: mid-tier models place coordinates badly.

- Three diagram types: `sequence`, `swimlane`, `flowchart`. Each is laid out
  three times: for the Excalidraw canvas, for a document column, and for a
  phone.
- `tests/fixtures/diagram-*.json` holds one example of each type.
  `tests/test_diagram.py` checks that boxes never overlap, the layouts fit
  their widths, the Excalidraw file is well formed, and the block passes the
  design document's page checker.
- The editor page loads Excalidraw from `esm.sh`, pinned to one version in
  `EXCALIDRAW_VERSION`. Check that it still loads after changing the version.
- The editor page carries a Content-Security-Policy that allows `esm.sh` and
  nothing else. Keep it when changing the page; a test checks it.
- `design-doc` uses this skill for its diagram. A change to the block's markup or
  class names needs a matching change in `tdd-template.html` (the `svg.gen`
  rules) and in `check_page.py`.

## Stakeholder updates (stakeholders)

The update formats, the three status levels and the risk wording in
`plugins/ta-skills/skills/stakeholders/SKILL.md` are adapted from the
`stakeholder-update`, `stakeholder-map` and `status-report` skills in
https://github.com/anthropics/knowledge-work-plugins (Apache License 2.0),
rewritten for a Technical Architect's audiences. The list of usual roles is a
first draft; replace it with the team's own.

## AI agent logs (aiaa-log-troubleshooter)

Ported from `skills/aiaa-log-troubleshooter` in `zendesk/ai-consultant-harness`
(MIT), as that repository stood on 2026-11-17. `references/` is copied from it
with the Clientloop mentions removed; `SKILL.md` is the same guidance reshaped
into steps, with the Clientloop storage section replaced by plain rules. To
take a newer version, copy the two reference files again and carry any changed
guidance into the matching step. The skill needs each TA's own Datadog
connection through the Zendesk gateway; nothing here stores a key.

## Usage counts (share-usage)

`plugins/ta-skills/skills/share-usage/scripts/usage.py` counts, per skill, the
chats in which that skill's `SKILL.md` was opened, by scanning Codex's local
chat records under `sessions/`. It must print counts only, never chat text or
paths, and only this plugin's own skill names; `tests/test_usage.py` checks
this. It counts a chat when the model opened the skill's file or the user
called the skill by name, and ignores the list of installed skills and any
path that is only mentioned.
Nothing is logged while skills run,
so do not add a logging step to other skills. It imports
`report-problem/scripts/environment.py` to find where to send the summary.

## Model setup (install-multi-model)

`plugins/ta-skills/skills/install-multi-model/SKILL.md` is the setup that puts
Astra and Claude Opus in the Codex picker through Zendesk AI Gateway.
A new shared adapter installs two pinned third-party packages. The direct
Astra profile needs neither. Keep this skill explicit-only: `agents/openai.yaml` sets
`allow_implicit_invocation: false`, and a test checks that, the pinned
versions, and that the plan is shown before anything is installed. Change a
pinned version only after testing the whole setup on a Zendesk machine. The
skill describes the local server in words; it does not bundle the server's
code.

## T3 Code setup (setup-t3)

Keep the skill explicit-only. Test with separate `T3CODE_HOME` and
`CODEX_HOME` directories and an empty project. Use the user's approved
Gateway route without changing their regular Codex provider. A live test
must start a new T3 thread without a model override and read back Astra
and Persistent. Check both release digests and the signed app before
changing the pinned Mac installer. See `docs/HANDOFF.md` for pilot scope.

## Problem reports (report-problem)

`plugins/ta-skills/skills/report-problem/scripts/environment.py` prints the
setup details for a report. It must never print credentials, file contents,
the user's home folder name, a local folder path, or the name of any file
other than this plugin's own preference files; `tests/test_report_problem.py` checks this. It
finds where to send the report from `repository` in `plugin.json`, or failing
that from the Git source the plugin was installed from. Keep the report
headings in `SKILL.md` and `.github/ISSUE_TEMPLATE/skill-problem.md` the same.

## Council

`plugins/ta-skills/skills/council/` is the portable council package (11 files,
listed in its `scripts/setup.py`) with two local additions: the "Delivered by
the TA Skills plugin" section in `SKILL.md` and the plugin section at the top
of `START-HERE.md`. The `SKILL.md` section includes the bullet about
`~/.ta-skills/council.md`. To take a newer council package, replace the 11
files and reapply those two additions. Do not add machine-specific extensions such as
`references/local-setup.md`.

`tests/test_gateway_standin.py` checks the Gateway helper against a fake
connection. It does not prove Gateway access. That can only be checked inside
Zendesk; see `docs/HANDOFF.md`.
