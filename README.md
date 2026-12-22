# TA Skills

16 Codex skills for Zendesk Technical Architects. **Install once.** Codex
checks GitHub on startup and updates the installed plugin when `main` changes.
This is the pilot channel. [See the current version](plugins/ta-skills/.codex-plugin/plugin.json).

Already have TA Skills? Send `$ta-skills:setup-t3` in Codex to
[set up T3 Code with Astra 6.3 on Persistent](#set-up-t3-code-from-codex).

## Install the plugin

If your workspace manages TA Skills, use that copy. For a first install,
you can ask Codex to do it for you.

> Install the ta-skills plugin from the patrickfang1124/TA-skills GitHub
> marketplace on main. Use the Codex CLI, verify ta-skills@zendesk-ta is
> enabled and tell me when I can start a new chat.

You can also run the two commands below in Terminal. Use these commands
to switch from a downloaded 0.8.2 or 0.8.3 folder. Both methods need Git
and a Codex CLI with `plugin` support.

```bash
codex plugin marketplace add patrickfang1124/TA-skills --ref main
codex plugin add ta-skills@zendesk-ta
```

Quit and reopen Codex or the ChatGPT desktop app, then start a new chat.
Look for `ta-skills:technical-discovery` in the skill picker. The bundled
scripts need Python 3.9 or newer. Use your own access to the systems you need.

<details>
<summary>Mac: Terminal says “codex: command not found”</summary>

If your ChatGPT app includes Codex at this path, use its CLI:

```bash
TA_CODEX="/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
"$TA_CODEX" plugin marketplace add patrickfang1124/TA-skills --ref main
"$TA_CODEX" plugin add ta-skills@zendesk-ta
```

</details>

## Set up T3 Code from Codex

On a Mac, start a new **Codex** chat and send this one line.

```text
$ta-skills:setup-t3
```

Codex checks your Mac, shows you the plan, installs T3 Code if needed and
connects it to Zendesk AI Gateway. Approve the changes you want and complete
your own sign-in if prompted. Codex handles the files and tests. You don't
need to copy anyone's settings or paste a key into chat.

The [setup skill](plugins/ta-skills/skills/setup-t3/SKILL.md) makes
**GPT-6.3 Astra** with **Persistent** reasoning the T3 default. It offers
Patrick's layout and checks your access to Claude and Pi through the Gateway.
You choose whether to enable **Auto** permissions and
automatic resume after a rate limit. With no permissions set, the skill
proposes **Approval Required**. Your regular Codex default stays in place.

Look for a completed **TA Skills setup check** thread. Codex checks the
reply and reads back the model and reasoning effort that T3 used. For a
local check without changes or a new thread, send
`$ta-skills:setup-t3 Check only.` If you can't find the skill,
[refresh TA Skills](#how-updates-work) and open a new Codex chat.

## How updates work

Leave the Git registration in place. You don't need to clone the repository,
download releases or repeat the install. Existing local folders don't follow
GitHub until you run the commands above. Keep preferences in `~/.ta-skills/`;
updates replace the installed plugin files. Gateway setup is [optional](#install-multi-model)
and runs only when selected.

To check the installed version, run `codex plugin list --marketplace zendesk-ta`.
If the app has stayed open or GitHub was unreachable, restart while online.
To retry immediately, run `codex plugin marketplace upgrade zendesk-ta` and
start a new chat.

> [!WARNING]
> This repository is public. Do not put customer names, ticket details,
> transcripts, screenshots, credentials, internal links, or other Zendesk-only
> information in issues, pull requests, or files you add here.

## Start using it

Open a chat in the working folder for the customer or project. Ask for the job in
plain words. Codex picks the matching skill for most requests.

| Skill | Use it to | It writes or sends | Start with |
| --- | --- | --- | --- |
| `technical-discovery` | Prepare for a call, run beside a live call, or follow up after it | A discovery record and optional questionnaire. It sends nothing. | "Prep me for my discovery call on this solution." |
| `visualize-architecture` | Draw a sequence diagram, swimlane, or flowchart | Editable diagram files. Preserves existing files by default. | "Draw the handoffs in this refund process." |
| `design-doc` | Create the HTML version of a technical design | An HTML page, a ZIP and separate internal notes. | "Create an HTML design document for this proof of concept." |
| [`poc-doc`](#create-a-poc-in-google-sheets) | Document a POC in Zendesk format | An editable Google Sheet or an Excel workbook. It shares nothing. | "Create the standard POC in Google Sheets from these notes and test results." |
| `stakeholders` | Map decision makers or draft updates for different audiences | Drafts in chat. Map or summary on request. Sends only after approval. | "Draft separate sponsor and account team updates." |
| `customer-brief` | Catch up on every account or one account | A brief in the chat. It only reads. | "Brief me." |
| `billable-hours` | Reconcile time by date, customer, project and milestone | A ledger and daily grid. No Certinia writes or Slack sends. | "Prepare last week's hours and flag duplicates." |
| `aiaa-log-troubleshooter` | Explain a slow reply, failed action, escalation, or missing answer | A diagnosis in the chat. It only reads. | "Conversation `<ID>` took a long time to reply. Why?" |
| `zendesk-monitor-assume` | Open a customer's Zendesk through Monitor | A browser session. It changes nothing unless you ask. | "Open the customer's sandbox." |
| `council` | Get independent reviews from three model providers | A review in the chat | "Set up council for this workspace." |
| `bro` | Restate the last answer in plain words | A shorter answer in the chat | Type `$ta-skills:bro` or select it in the skill picker. |
| `feedback` | [Request a change or new skill](#request-a-change) | A public GitHub issue only after you approve the draft. | "Suggest an improvement to TA Skills." |
| `report-problem` | Report a bug | A sanitized report. It sends only after you approve. | "Report a problem with this skill." |
| `share-usage` | Count recorded chats per skill | Local summary. Sharing requires a separate request and approval. | "Show my usage over the last 30 days." |
| `install-multi-model` | Set up or verify Astra 6.3 and Opus 5.5 | Approved local provider and picker settings, plus an adapter if needed | [Run the setup skill](#install-multi-model) |
| [`setup-t3`](#set-up-t3-code-from-codex) | Set up T3 Code from Codex on a Mac | Approved installation and local settings, plus a test thread | `$ta-skills:setup-t3` |

`bro`, `install-multi-model` and `setup-t3` run only when you select them by
name.

## Create a POC in Google Sheets

Open the folder with the discovery notes, configuration and test results.
Connect Google Drive and make sure the Spreadsheets runtime is available.
Then try this prompt.

```text
$ta-skills:poc-doc Create the standard POC in Google Sheets. Show what we tested in the sandbox and what still needs customer approval.
```

Start on **Overview** for the proposed decision, scope and live counts.
**Customer journey** and **Configuration** explain how the solution works.
**Tests** puts expected behavior beside observations and evidence.
**Decisions** lists owners and next steps. **Rollback** explains what to
undo and how to check it. Changing a test result or decision status updates
the counts. A passing test doesn't record customer approval.

The skill checks the workbook before importing it into Drive. Review the
Sheet before sharing it. Without Drive, you get the Excel workbook. For an
HTML page, choose `design-doc`.

## Request a change

Tell Codex what you'd like to do differently. One sentence is enough:

```text
$ta-skills:feedback Request a weekly view of upcoming deadlines in customer briefs so I can plan my week.
```

Review the draft before approving a **public** GitHub issue. Keep customer
details and internal information out. If you don't use the GitHub CLI,
paste the draft into the [request form](https://github.com/patrickfang1124/TA-skills/issues/new?template=skill-request.md).
For a bug, use `$ta-skills:report-problem` instead.

[Open requests](https://github.com/patrickfang1124/TA-skills/issues?q=is%3Aissue%20is%3Aopen%20in%3Atitle%20%22%5BRequest%5D%22)
· [All issues and replies](https://github.com/patrickfang1124/TA-skills/issues)
· [Plugin changes](https://github.com/patrickfang1124/TA-skills/commits/main/)

## Use the multi-model setup carefully

`council` sends one piece of work to three model providers for review.
`install-multi-model` sets up models you can choose for your own Codex chats.
You can use either skill independently.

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
[Council: start here](plugins/ta-skills/skills/council/START-HERE.md).
Setup keeps your current login, default model, provider, and permissions. It
reports which providers work and which access step is blocked.

### `install-multi-model`

In a new Codex chat, select the skill by name or paste:

```text
$ta-skills:install-multi-model Set up Astra 6.3 and Opus 5.5 together in my Codex picker and verify both.
```

To test an existing setup without changing settings:

```text
$ta-skills:install-multi-model Verify Astra and Opus only.
```

Use your own Zendesk AI Gateway access. Complete sign-in locally. The skill
checks for a compatible provider, proposes any changes and waits for approval.
It reuses a working adapter and checks both the picker and its model routes.
For an optional command-line profile, ask for "CLI profile only".

Astra uses the OpenAI Responses route. Opus needs a local adapter to translate
requests to Anthropic Messages. Both can share one provider and picker. An
Astra-only CLI profile can connect directly without installing the adapter.

> [!CAUTION]
> A new shared setup installs `bun@1.4.2` and `@bitkyc08/opencodex@2.50.0`.
> OpenCodex handles Opus requests with your Gateway credential. Their own
> dependencies can change. Confirm the setup is approved by your team first.

The skill tests each requested model before a desktop switch. Save its backup
paths and undo steps. After switching, start a new chat with each model and
confirm your previous default still works.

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

Git installs can identify this public repository as the destination for
`report-problem` and `share-usage`. Review the contents and destination before
approving a post. You can keep either report local.

## Change a skill

1. Edit [the skill](plugins/ta-skills/skills/) on a branch and bump `version`
   in [plugin.json](plugins/ta-skills/.codex-plugin/plugin.json).
2. Run `python3 -m unittest discover -s tests -v` from the repository root.
3. Review and merge into `main`. That publishes the pilot update. Keep the
   marketplace and plugin names unchanged. No ZIP or new version folder is needed.
4. Check the installed version after startup and try the changed skill in a new chat.
   To undo a release, revert the change on `main` and bump the version again.

See the [rollout and test notes](docs/HANDOFF.md) and [repository rules](AGENTS.md).
[0.8.3](ta-skills-0.8.3/) and [0.8.2](ta-skills-0.8.2/) are archived snapshots.
