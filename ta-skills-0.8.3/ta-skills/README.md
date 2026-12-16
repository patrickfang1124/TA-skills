# TA Skills

A shared set of skills for Zendesk Technical Architects (TAs), packaged as one
plugin for the ChatGPT/Codex desktop app. The skills live in this repository,
so a change released here reaches every TA who has the plugin.

## Start here

**1. Install it once.** If your workspace admin has synced this repository, the
plugin is already in your Codex app and you can skip this step. Otherwise run
these two commands. `<owner>/<repo>` is this repository's GitHub name.

```text
codex plugin marketplace add <owner>/<repo> --ref stable
codex plugin add ta-skills@zendesk-ta
```

If your terminal says `codex` is not found, the command ships inside the
ChatGPT desktop app; [docs/HANDOFF.md](docs/HANDOFF.md) section 2 says where.

**2. Open a new chat and say what you want.** Each skill starts from a plain
sentence.

| Skill | What it does | What it writes or sends | Say this to start |
| --- | --- | --- | --- |
| `technical-discovery` | Questions you one step at a time before a call, alongside a live call from answers you paste, or after a call from the transcript. Can turn open questions into a questionnaire. | A discovery record and questionnaires, in your working folder. Sends nothing. | "Prep me for my discovery call on this solution." |
| `visualize-architecture` | Draws a sequence diagram, swimlane or flowchart from your description as an editable Excalidraw file, and opens it in the browser. | Diagram files in your working folder. | "Visualize the architecture of this solution." |
| `design-doc` | The technical design document (TDD): a branded HTML page built from your evidence, with what the POC proved, then a check that it is safe to send. | The page, a ZIP and internal notes, in your working folder. Sends nothing. | "Create the design document for this proof of concept." |
| `stakeholders` | Builds the list of people around an engagement and the channels that reach them, summarizes the work done, and writes the update for each audience. | A stakeholder list and a work summary, in your working folder. Sends an update only after you approve it. | "Write this week's update for the customer and the account team." |
| `customer-brief` | Catches you up across all your accounts, or one: what is waiting on you, what changed, and what others owe. | Nothing. It only reads. | "Brief me." or "Catch me up on <customer>." |
| `billable-hours` | Works out your week's hours from every source, shows a grid by day and customer for you to approve, then fills Certinia and messages project owners about blocked hours. | A ledger in your working folder. After you approve the grid: Certinia entries and Slack messages. Until that is verified at Zendesk, it stops at the grid and gives you the entries and drafts to copy. | "Do my hours for last week." |
| `aiaa-log-troubleshooter` | Traces one AI agent conversation through the Datadog logs from its conversation ID, and explains a slow reply, a failed action or an escalation with the evidence. Needs your own Datadog access. | A diagnosis in the chat. It only reads. | "Conversation <ID> took a long time to reply. Why?" |
| `zendesk-monitor-assume` | Opens a customer's Zendesk through Monitor, sandbox first. | Nothing. | "Open the customer's sandbox." |
| `council` | Three model providers review the same work independently, then you decide which findings to act on. | A review in the chat. | "Set up council for this workspace." |
| `bro` | Says the last answer again in plain words. Runs only when you call it by name. | Nothing. | Pick it in the skill picker, or type `$ta-skills:bro`. |
| `report-problem` | Writes up what went wrong with a skill and adds the details of your setup. | An issue on this repository, only after you approve it. | "Report a problem with this skill." |
| `share-usage` | Counts how often you used each skill, from Codex's own records on your machine. | The count, to this repository, only if you say yes. | "Share my TA skills usage." |

In the skill picker they appear with the plugin's name in front, for example
`ta-skills:technical-discovery`.

**3. Follow the usual order for a solution:** discovery, then the diagram and
the design document, then a council review, with stakeholder updates along the
way. Council needs a one-time setup per
workspace to check which model providers you can reach. Send the prompt in
[START-HERE](plugins/ta-skills/skills/council/START-HERE.md).

**Updates arrive on their own.** How depends on how you got the plugin:

- **You installed it yourself:** Codex checks this repository each time it
  starts. Quit and reopen the app to pick up a change, then start a new chat.
  To check without restarting, run `codex plugin marketplace upgrade`.
- **Your workspace admin synced it:** the workspace refreshes once a day.
  Restarting does not make it arrive sooner.

## Make a skill work your way

Do not edit the plugin's files on your machine: every update replaces them.
Tell the skill what you want instead, for example "from now on, always ask
about data residency first". It saves the preference in your own file,
`~/.ta-skills/<skill-name>.md`, and reads that file every time it runs. Updates
never touch that folder, so your preferences stay and you still get every
improvement. You can also write or edit the file yourself.

If your change would help every TA, open a pull request here instead.

`~/.ta-skills/` holds only your preferences and high-level notes about how you
use the skills. Customer details never go there: discovery records, design
documents, hours and account lists stay in the chat's working folder. A skill
asks before writing customer files into a Git repository.

## When something goes wrong

Say "report a problem with this skill" in the chat where it happened. The
`report-problem` skill writes the report, adds your plugin version, operating
system and Codex version, removes customer names, and shows it to you. Nothing
is sent until you say yes. You can also open an issue here by hand.

## Optional Gateway models

Select the install-multi-model skill in Codex and ask it to set up GPT-6.3
Astra and Claude Opus 5.5 together through Zendesk AI Gateway. You can also
ask for either model alone. Use your own Gateway sign-in.

The skill checks what works before proposing changes. Existing compatible
adapters can keep their other models. A fresh setup for both models uses
one local adapter with Bun and OpenCodex. Those third-party packages handle
Gateway requests, so review the plan with your team first. Astra alone can
use a direct Codex profile without installing either package.

Choose the desktop picker or an optional CLI profile. Expect a short test
for each model, a list of any changes and instructions to undo them.
To check an existing installation without changing settings, type
`$ta-skills:install-multi-model Verify Astra and Opus only.`

## Help us see what is used

Nothing is recorded while you work. Once a month, say "share my TA skills
usage". The `share-usage` skill counts the chats in which you used each skill,
shows you the count, and sends it here only if you say yes. It contains no
chat text, file names or customer names.

## Change a skill

This repository has two branches that matter:

- `main` is where changes are merged. A few pilot TAs follow it and see changes
  first. They install with `--ref main` in place of `--ref stable`.
- `stable` is what every other TA follows. It only moves when someone promotes
  `main` to it.

To make a change:

1. Edit the skill under `plugins/ta-skills/skills/` on a branch.
2. Raise `version` in `plugins/ta-skills/.codex-plugin/plugin.json`, so people
   can tell which version they have.
3. Run `python3 -m unittest discover -s tests -v`. The same tests run on every
   pull request.
4. Open a pull request into `main`. Once merged, pilots receive it the next
   time they start Codex.
5. When the pilots have used it without trouble, promote the commit they
   tested to everyone. Use that commit's id, not whatever is newest on `main`,
   so nothing untested rides along:

   ```text
   git fetch origin
   git push origin <tested commit id>:stable
   ```

To undo a bad change, revert it on `main` and promote again.

Keep credentials, customer data and paths from your own machine out of this
repository. See [AGENTS.md](AGENTS.md) for the layout and checks, and
[docs/HANDOFF.md](docs/HANDOFF.md) for rollout steps and what has been verified.
