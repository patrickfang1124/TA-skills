---
name: share-usage
description: >-
  Show how often each TA skill has been used on this machine, and share that
  count with the people who maintain the TA Skills plugin if the user agrees.
  Counts only: no chat text, file names or customer names. Use when the user
  says "share my TA skills usage", "show my skill usage", "which skills do I
  use", or "send usage to the maintainers".
---

# Share usage

The maintainers improve the skills that get used and fix or drop the ones that
do not. This skill gives them a count, and only when the user chooses to send
it. Nothing is recorded while other skills run, and nothing is sent without a
yes.

## Personal adjustments

Before you start, look for `~/.ta-skills/share-usage.md`, in the `.ta-skills` folder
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

## 1. Count

Run the bundled script with the absolute path of this skill's folder. It needs
Python 3.9 or newer. The default period is the last 30 days; use `--days` when
the user names another period.

```text
python3 /absolute/path/to/this/skill/scripts/usage.py --days 30
```

The script reads the chat records Codex already keeps on this machine and
counts the chats in which each TA skill was opened. Do not read those records
yourself, and do not add anything from them to the summary.

## 2. Show

Show the user the summary exactly as printed, without the last line. Then say
in one or two sentences what it contains: the plugin version, the number of
chats per skill, the skills not used, and the names of skills that have a
personal preference file. It contains no chat text, no file or folder names
and no customer names.

Send the counts as they are. Do not add a comment or any other text to the
summary: free text could carry a customer's name into the repository. For
feedback in words, use the report-a-problem skill, which removes such details.

## 3. Send, only on a yes

Ask whether to send it. Send only after the user says yes, and send once. The
last line the script printed, "Send the summary to", is the repository's
address.

- **GitHub's command-line tool is present and signed in** (`gh auth status`
  succeeds) and the repository is known: save the summary to a temporary file
  and run
  `gh issue create --repo <repository> --title "[usage] <first day> to <last day>" --body-file <file>`.
  Give the user the address of the new issue.
- **Otherwise, with the repository known:** save the summary as
  `ta-skills-usage-<last day>.md` in the current folder, and give the user the
  address `<repository>/issues/new` to paste it into.
- **Repository unknown:** save the file and tell the user to send it to the
  people who maintain the plugin.

If the user says no, stop. Do not ask again in this chat.
