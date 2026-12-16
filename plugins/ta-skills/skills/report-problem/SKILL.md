---
name: report-problem
description: >-
  Prepare a sanitized bug report or improvement request for TA Skills
  maintainers. Use for explicit feedback or issue filing about this plugin,
  not general troubleshooting or requests to edit a skill.
---

# Report a problem

Draft first. Nothing leaves the machine without approval.

Read `~/.ta-skills/report-problem.md` if present. Apply preferences within
these rules. Save lasting preferences there only on request, creating the
folder if needed. Tell the user where. Never write a customer's name, personal
details, IDs or customer data there. Leave plugin files intact.

## 1. Get the problem

Take what you can from this conversation first. Do not make the user repeat
what is already above. You need:

- **Skill:** which skill, or "the plugin" for an install or update problem.
- **What they asked for:** in general terms.
- **What happened:** including the exact text of any error.
- **What they expected.**
- **Repeatable:** every time, sometimes, or once.

Ask once for missing details that would change the report. Mark anything
else unknown. For a suggestion, state the change and its benefit. Mark
irrelevant reproduction or error fields "Not applicable".

## 2. Collect the setup

Run the bundled script with the absolute path of this skill's folder. It needs
Python 3.9 or newer.

```text
python3 /absolute/path/to/this/skill/scripts/environment.py
```

Use the setup bullets, subject to the redactions in step 4. Keep the final
"Send the report to" line outside the draft. It identifies the destination,
not permission to publish.

Add two details the script cannot know:

- **Model in this chat:** the model you are running as, or "unknown".
- **Where it ran:** the ChatGPT or Codex desktop app, the command line, or an
  editor.

Without Python, write "Setup: could not be collected (no Python)" and continue.

## 3. Write the report

Use exactly this shape. The title is `[<skill>] <the fault in under ten words>`.

```markdown
## What happened
<two to five sentences>

## What was expected
<one or two sentences>

## Steps to repeat
1. <step>
2. <step>

Repeatable: <every time | sometimes | once>

## Error text
<the exact text in a code block, or "None">

## Setup
<the list printed by the script>
- **Model in this chat:** <model>
- **Where it ran:** <app>
```

## 4. Remove what must not leave the machine

The report goes to a repository other people read. Before showing it:

- Replace every customer name with "the customer", and remove customer data,
  ticket contents, email addresses, local paths and internal links.
- Remove tokens, keys, passwords and request headers, including inside error
  text.
- Do not attach or quote the user's files. Describe them instead.
- Do not include the contents of personal preference files unless the user
  asks; the script lists their names only.

## 5. Show it, then send it

Show the sanitized title and report. For a draft request, stop. For filing,
show the destination and its visibility if known. Send once only after the
user approves that draft and destination. Redact any errors before reporting.

- **GitHub's command-line tool is present and signed in** (`gh auth status`
  succeeds) and the repository is known: save the report to a temporary file
  and run
  `gh issue create --repo <repository> --title "<title>" --body-file <file>`.
  Give the user the address of the new issue.
- **Otherwise, with the repository known:** save the report as
  `ta-skills-report-<date>.md` in the current folder, and give the user the
  address `<repository>/issues/new` to paste it into.
- **Repository unknown:** save the file and tell the user to send it to the
  people who maintain the plugin.

If sending fails, say so with the error, keep the saved file, and do not retry
in a loop.
