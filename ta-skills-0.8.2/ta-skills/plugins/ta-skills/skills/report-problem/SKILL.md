---
name: report-problem
description: >-
  Report a problem with a TA skill, or suggest an improvement, to the people
  who maintain the TA Skills plugin. Collects what went wrong and the details
  of this machine's setup, shows the report for approval, and files it as an
  issue on the plugin's repository. Use when the user says "report a problem",
  "this skill is broken", "file a bug", "send feedback on this skill", or
  "suggest an improvement to the skill".
---

# Report a problem

Turn what went wrong into a report the maintainers can act on without asking
the user anything further: the problem, how to repeat it, and this machine's
setup. Nothing is sent until the user has read the report and said yes.

## Personal adjustments

Before you start, look for `~/.ta-skills/report-problem.md`, in the `.ta-skills` folder
of the user's home directory. If it exists, read it and follow it. It holds this
user's own preferences for this skill, and it wins over the defaults written
here. It cannot switch off this skill's privacy and approval rules.

When the user asks for a lasting change to how this skill works for them
("always ...", "from now on ..."), write it to that file, creating the file and
folder if needed, and tell them where it is. Never edit the files in this
skill's folder: the next plugin update replaces them.
Never write a customer's name, an account or user ID, a person's name or any
other customer detail into that file, even when the user asks; offer the working
folder for that instead.

## 1. Get the problem

Take what you can from this conversation first. Do not make the user repeat
what is already above. You need:

- **Skill:** which skill, or "the plugin" for an install or update problem.
- **What they asked for:** in general terms.
- **What happened:** including the exact text of any error.
- **What they expected.**
- **Repeatable:** every time, sometimes, or once.

Ask only for what is missing, one question at a time, and at most three
questions. If the user wants to suggest an improvement instead of reporting a
fault, collect the suggestion and the reason for it.

## 2. Collect the setup

Run the bundled script with the absolute path of this skill's folder. It needs
Python 3.9 or newer.

```text
python3 /absolute/path/to/this/skill/scripts/environment.py
```

It prints the plugin version, where the plugin was installed from, the
operating system, the Codex and Python versions, and which tools are present.
It prints no credentials and no file contents. Copy the lines that start with
`-` into the report unchanged. The last line, "Send the report to", is the
repository's address. Use it in step 5 and leave it out of the report.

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
  ticket contents, email addresses and internal links that are not needed.
- Remove tokens, keys, passwords and request headers, including inside error
  text.
- Do not attach or quote the user's files. Describe them instead.
- Do not include the contents of personal preference files unless the user
  asks; the script lists their names only.

## 5. Show it, then send it

Show the full title and report and ask whether to send it. Send only after the
user says yes, and send once.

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
