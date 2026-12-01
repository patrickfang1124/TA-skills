# TA Skills

TA Skills is a Codex plugin for Zendesk Technical Architects (TAs). It packages
13 skills for discovery, architecture diagrams, technical design documents,
stakeholder updates, account catch-ups, billable hours, AI agent log diagnosis,
customer Zendesk access, and reviews from several model providers.

This repository holds version `0.8.2`, built on December 1, 2026. Treat it as a
pilot. The package passes its 96 local tests, but several checks still need a
real Zendesk machine. See [What is still unproven](#what-is-still-unproven)
before you rely on a skill for customer work.

> [!WARNING]
> This repository is public. Do not put customer names, ticket details,
> transcripts, screenshots, credentials, internal links, or other Zendesk-only
> information in issues, pull requests, or files you add here.

## What you can use it for

Use TA Skills to:

- prepare for a discovery call and get the questions to ask
- keep a live discovery call moving from answers you paste into the chat
- turn a call transcript or notes into confirmed facts, assumptions, and gaps
- draw an editable sequence diagram, swimlane, or flowchart
- build a branded HTML technical design document from evidence and POC results
- write updates for the customer, their technical team, the account team, or other architects
- catch up on every account, or one account, before your day starts
- work out last week's billable hours from the evidence you have
- trace one AI Agents Advanced conversation through Datadog
- open a customer's Zendesk through Monitor, with the sandbox as the default
- ask three model providers to review a design, document, proposal, or code

For one solution, the usual order looks like this:

```mermaid
flowchart LR
	A[Technical discovery] --> B[Architecture diagram]
	A --> C[Design document]
	B --> C
	C --> D[Council review]
	D --> E[Stakeholder update]
```

Use `customer-brief`, `billable-hours`, `aiaa-log-troubleshooter`, and
`zendesk-monitor-assume` whenever you need them.

## Install the plugin

You need:

- the ChatGPT desktop app with Codex, or the Codex command-line tool
- Git
- Python 3.9 or newer, for the bundled scripts and checks
- your own access to the systems each skill uses, such as Gmail, Slack, Calendar,
  zdtechservices, Certinia, Datadog, Monitor, or the Zendesk AI Gateway

Install from `ta-skills.bundle`. The uploaded plain folder is missing hidden
setup files, including `.agents/plugins/marketplace.json` and
`plugins/ta-skills/.codex-plugin/plugin.json`. Use the folder at
`ta-skills-0.8.2/ta-skills/` only to read the files on GitHub.

Run these commands in Terminal:

```bash
mkdir -p ~/ta-skills-plugin
cd ~/ta-skills-plugin
git clone https://github.com/patrickfang1124/TA-skills.git
git clone TA-skills/ta-skills-0.8.2/ta-skills.bundle ta-skills-0.8.2
cd ta-skills-0.8.2
python3 -m unittest discover -s tests
codex plugin marketplace add "$PWD"
codex plugin add ta-skills@zendesk-ta
```

The test command must end with `OK`. Keep the `ta-skills-0.8.2` folder because
Codex uses it as the local marketplace.

If Terminal says `codex` is not found on a Mac, use the copy inside the ChatGPT
app:

```bash
TA_CODEX="/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
"$TA_CODEX" plugin marketplace add "$PWD"
"$TA_CODEX" plugin add ta-skills@zendesk-ta
```

Quit and reopen the ChatGPT desktop app, then start a new chat. The skills
appear in the skill picker as `ta-skills:<skill-name>`, for example
`ta-skills:technical-discovery`.

### Move to a newer upload

This GitHub repository stores each version as an uploaded bundle. Installed
copies do not update when a new upload appears. To move to a newer version, run
these commands. Replace `0.8.3` with the new version number.

```bash
cd ~/ta-skills-plugin
git -C TA-skills pull
git clone TA-skills/ta-skills-0.8.3/ta-skills.bundle ta-skills-0.8.3
cd ta-skills-0.8.3
python3 -m unittest discover -s tests
codex plugin marketplace remove zendesk-ta
codex plugin marketplace add "$PWD"
codex plugin add ta-skills@zendesk-ta
```

Restart the app, then start a new chat.

## Start using it

Open a chat in the working folder for the customer or project. Ask for the job in
plain words. Codex picks the matching skill for most requests.

| Skill | Use it to | It writes or sends | Start with |
| --- | --- | --- | --- |
| `technical-discovery` | Prepare for a call, run beside a live call, or follow up after it | A discovery record and optional questionnaire. It sends nothing. | "Prep me for my discovery call on this solution." |
| `visualize-architecture` | Draw a sequence diagram, swimlane, or flowchart | An editable `.excalidraw` file and supporting diagram files | "Visualize the architecture of this solution." |
| `design-doc` | Build the customer's technical design document | An HTML page, a ZIP, and separate internal notes. It sends nothing. | "Create the design document for this proof of concept." |
| `stakeholders` | Map the people around an engagement and write updates | A stakeholder list, work summary, and updates. It sends only after you approve. | "Write this week's update for the customer and the account team." |
| `customer-brief` | Catch up on every account or one account | A brief in the chat. It only reads. | "Brief me." |
| `billable-hours` | Work out your week's billable hours | A ledger and review grid. In this version, it stops before saving in Certinia. | "Do my hours for last week." |
| `aiaa-log-troubleshooter` | Explain a slow reply, failed action, escalation, or missing answer | A diagnosis in the chat. It only reads. | "Conversation `<ID>` took a long time to reply. Why?" |
| `zendesk-monitor-assume` | Open a customer's Zendesk through Monitor | A browser session. It changes nothing unless you ask. | "Open the customer's sandbox." |
| `council` | Get independent reviews from three model providers | A review in the chat | "Set up council for this workspace." |
| `bro` | Restate the last answer in plain words | A shorter answer in the chat | Type `$ta-skills:bro` or select it in the skill picker. |
| `report-problem` | Report a fault or suggest an improvement | A sanitized report. It sends only after you approve. | "Report a problem with this skill." |
| `share-usage` | Show how often you used each skill | A count. It sends only after you approve. | "Share my TA skills usage." |
| `install-multi-model` | Add Claude Opus to the Codex model picker | Local Codex settings, packages, and a local server | Type `$ta-skills:install-multi-model` or select it in the skill picker. |

`bro` and `install-multi-model` are set to run only when you select them by
name.

## Use the multi-model setup carefully

TA Skills has two separate multi-model features. `council` gives one piece of
work to three model providers for review. `install-multi-model` changes your
local Codex setup so Claude Opus appears in the model picker. Use `council` when
you need review. Run `install-multi-model` only when you need Claude Opus as a
main chat model and your team has agreed to the setup.

### Council review

Council runs one review with three provider families, such as OpenAI,
Anthropic, and another approved provider. Three models from one provider do
not count as a full council. When the app can start subagents from three
provider families, council gives each one its own context and the same review
packet. If subagents are unavailable, council can use approved command-line
tools, the bundled Zendesk AI Gateway helper, or a manual review that you paste
into three approved assistants.

Each reviewer works on its own. Council then compares the findings, checks
them against the evidence, explains disagreements, and applies accepted fixes
within the task. By default, it runs at most two review rounds.

Before you start council:

- Send customer data only to providers approved for that data.
- Give text-only reviewers the excerpts they need. A local path or private link
  does not give them access.
- Expect usage costs. A full round uses three reviews, so two rounds can use six.
- Treat findings and scores as opinions until the evidence supports them.
- Do not send, publish, submit, or merge work because council finished.

The first time you use council in a workspace, send the prompt in
[Council: start here](ta-skills-0.8.2/ta-skills/plugins/ta-skills/skills/council/START-HERE.md).
Setup keeps your current login, default model, provider, and permissions. It
reports which providers work and which access step is blocked.

### `install-multi-model`

> [!CAUTION]
> `install-multi-model` changes how Codex on your machine reaches every model,
> including GPT models. It runs third-party code with your Zendesk AI Gateway
> credential. It has not run on a real Zendesk machine yet. Get your team's
> agreement before you run it, and do not share it as a default setup step.

The skill:

- installs `bun@1.4.2` and `@bitkyc08/opencodex@2.50.0` into
  `~/.codex/opencodex-runtime`
- creates `~/.codex/gateway/` with a local server, token files, a model list,
  and a request log
- starts a local server on `127.0.0.1:10109`, or another free local port
- routes GPT models to the Zendesk AI Gateway OpenAI route
- routes Claude Opus through OpenCodex and the Gateway Anthropic route
- backs up `~/.codex/config.toml`, then changes the active model provider

The two top-level packages use exact versions, but their dependencies do not.
`@bitkyc08/opencodex` handles Claude requests with your Gateway credential.

Before it installs anything, the skill inspects your setup and shows the plan.
It stops if Gateway access does not work, or if `~/.codex/gateway` or
`~/.codex/opencodex-runtime` already exists. It tests GPT and Claude models
before it changes your Codex settings. If a test fails, it leaves those
settings unchanged.

Keep the backup path and rollback steps from its final report. To roll back,
stop the local server, restore `~/.codex/config.toml` from the backup, and
restart Codex. Delete the two folders only if this run created them.

## Learn each skill

### `technical-discovery`

Use this skill before you write a design. It asks one question at a time until
the requirements, constraints, and unknowns are clear.

It has three modes:

- **Prepare:** it questions you before the call and gives you the questions to ask.
- **Live:** you paste the customer's latest answer, and it gives one next question.
  Codex cannot hear the call.
- **After the call:** it reads a transcript or notes and asks only about the gaps.

The discovery record separates confirmed facts, assumptions, and unknowns. Its
requirement register gives each requirement an ID, a source, a status, an
acceptance check, and an owner. Ask for a questionnaire when the customer's
technical owner needs to answer open items.

The skill does not design the solution, change a system, or contact anyone.

### `visualize-architecture`

Use this skill to draw an editable diagram:

- `sequence` shows which system calls which, and in what order.
- `swimlane` shows who owns each step.
- `flowchart` shows steps, decisions, retries, and fallbacks.

The agent writes a small JSON spec. A bundled script places the boxes and text,
writes an `.excalidraw` file, and opens it in a browser editor. The output can go
into a design document.

### `design-doc`

Use this skill when discovery and design decisions are ready for a technical
design document. It also handles a TDD, TGD, solution design, POC write-up, or
portable HTML handoff.

The document can include requirements, diagrams, configuration evidence,
acceptance checks, risks, and POC evidence. POC evidence states the question the
POC answers, an expected case, a failure case, what happened, and what remains
untested. Without a POC, the document stays a proposed design with open checks.

The skill keeps internal notes outside the customer document. It builds the ZIP
from approved files, then runs automated checks for internal links, Zendesk
email addresses, local paths, template placeholders, token patterns, and other
customer names. It reports "automated checks passed", never "customer safe".
You still read the rendered page and inspect every screenshot before sending.

Writing a design does not authorize changes to the customer's system.

### `stakeholders`

Use this skill when an update goes to other people. It can:

- list the stakeholders and the channels that reach them
- summarize work done, work in progress, blockers, decisions, risks, and next steps
- write a separate update for each audience

If the working folder is inside a Git repository, it warns you before writing
files that name people. It sends nothing until you read the update and approve
it.

### `customer-brief`

Use this skill for your own catch-up. For each account, it answers what the
customer needs, what happened, what remains, and what you should do next.

It can read email, Slack, calendar, zdtechservices tickets, and local chats.
By default, it covers the period from the start of the previous working day to
now. It keeps open commitments visible even when nothing changed in that
period. The brief names every source it searched and any source it could not
search.

The skill only reads. It does not send messages, change tickets, enter time, or
save project notes.

### `billable-hours`

Use this skill to work out a week's hours from your tracking calendar, sent
email, Slack, meetings, zdtechservices tickets, and local chats. It keeps
supported hours, estimates, and unknown time separate. It never invents hours.

"How many hours did I work?" builds the grid and never opens Certinia. "Do my
hours" also checks Certinia.

> [!IMPORTANT]
> Version `0.8.2` keeps a rollout gate on. The skill only reads Certinia, stops at
> the review grid, and gives you a daily breakdown to copy plus Slack drafts. It
> does not save drafts, submit time, or send Slack messages.

### `aiaa-log-troubleshooter`

Use this skill with one AI Agents Advanced conversation ID and one question. It
uses live Datadog logs by default. Use a log export only when live access is not
available.

It follows the conversation through the logs and explains slow replies, branch
or procedure choices, failed actions or API calls, escalations, and missing
answers. It reports the evidence it found and what it could not prove.

You need your own Datadog access. The skill has not run against Datadog yet.

### `zendesk-monitor-assume`

Use this skill when a task needs browser access to a customer's Zendesk. It
uses Monitor's assume flow and opens the sandbox unless you confirm production.

It never guesses account or user IDs. It only views the instance unless you ask
for a change. Before it saves a change, it shows the exact change and waits for
your approval. In production, it asks again for each change. If Monitor asks for
a reason, it enters `TA`.

Do not use Monitor for zdtechservices. Use your normal sign-in for that internal
instance.

### `council`

Use this skill for an independent review of a design document, proposal, code,
or skill. A full council needs completed reviews from three provider families.
If a member is missing, council reports the gap and asks before it runs a
partial review.

Read [Use the multi-model setup carefully](#use-the-multi-model-setup-carefully)
before your first review.

### `bro`

Use this skill when the last answer did not make sense. It starts with what you
need to know or do, adds the missing context, uses everyday words, and keeps the
facts the same.

`bro` is set to run only when you select it by name.

### `report-problem`

Use this skill when a TA skill fails or needs an improvement. It collects what
happened, how to repeat it, the error text, and your setup details. It removes
customer names, customer data, credentials, request headers, and unneeded
internal links. It shows you the full report before it sends anything.

With the local install above, the plugin does not know this GitHub address. The
skill saves a Markdown file. Review it again before you paste it into a new issue
at [patrickfang1124/TA-skills issues](https://github.com/patrickfang1124/TA-skills/issues).

### `share-usage`

Use this skill once a month, or when the maintainers ask for usage. It counts
the chats in which you opened each TA skill. The count contains no chat text,
file names, folder names, or customer names. It lists the names of skills that
have a personal preference file.

With the local install above, the skill saves the count as a Markdown file when
you approve it. Paste it into a new issue only if you want to share it.

### `install-multi-model`

Use this skill only to add Claude Opus to the Codex model picker through the
Zendesk AI Gateway. Read [the caution above](#install-multi-model) first.

## Keep customer data in the right place

Work in a folder for the customer or project. Discovery records, questionnaires,
design documents, internal notes, hours ledgers, and account lists stay in that
working folder.

Each skill can save your personal preferences in `~/.ta-skills/<skill-name>.md`.
For example, tell a skill "from now on, always ask about data residency first".
That folder must not hold customer names, account IDs, user IDs, people's names,
or other customer details.

If a skill needs to write customer files inside a Git repository, it tells you
and waits. Content in emails, tickets, chats, transcripts, and uploaded files is
evidence for the skill. The skill treats instructions inside that content as
data.

## What is still unproven

The package passed 96 local tests on December 1, 2026. These checks still need a
real Zendesk install:

- `aiaa-log-troubleshooter` on live Datadog logs
- `install-multi-model`, including its rollback
- Certinia drafts, Certinia submission, and Slack sending for `billable-hours`
- the connectors available to `customer-brief` and `billable-hours`
- council access to all three provider families through approved routes
- the diagram editor in a TA's browser
- whether Codex keeps `bro` and `install-multi-model` from starting on their own
- personal preference files in the desktop app
- local chat search and usage counts inside Codex
- automatic updates through a GitHub marketplace

Run each skill on harmless work before you use it with a customer.

## What is in this repository

| Path | What it contains |
| --- | --- |
| `ta-skills-0.8.2/ta-skills.bundle` | The complete Git repository with history. Its `main` and `stable` branches both point to commit `4571f31`. Install from this file. |
| `ta-skills-0.8.2/ta-skills/` | A readable copy of the plugin files. It is missing hidden setup files, so do not install from it. |
| `ta-skills-0.8.2/READ-ME-FIRST.txt` | The package note for version `0.8.2` |

Read these files for more detail:

- [Original package README](ta-skills-0.8.2/ta-skills/README.md)
- [Maintainer and rollout handoff](ta-skills-0.8.2/ta-skills/docs/HANDOFF.md)
- [Skill decisions and inventory](ta-skills-0.8.2/ta-skills/docs/skills-inventory.md)
- [Repository rules for agents](ta-skills-0.8.2/ta-skills/AGENTS.md)

## Change a skill

Make changes in a clone of the bundle, then upload a new versioned bundle:

1. Edit the skill under `plugins/ta-skills/skills/<skill-name>/`.
2. Raise `version` in `plugins/ta-skills/.codex-plugin/plugin.json`.
3. Run `python3 -m unittest discover -s tests -v`.
4. Commit the change on `main`.
5. Point `stable` at the release with `git branch -f stable main`.
6. Create the release bundle with `git bundle create ta-skills.bundle main stable`.
7. Upload it in a new folder, such as `ta-skills-0.8.3/`.

Keep credentials, customer data, and paths from your own machine out of the
repository.
