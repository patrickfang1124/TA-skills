---
name: share-usage
description: >-
  Count recorded chats using each TA skill on this machine. Use for local
  usage questions or an explicit request to share counts with maintainers.
---

# Share usage

Default to local counts. Nothing is sent without approval.

Read `~/.ta-skills/share-usage.md` if present. Apply preferences within
these rules. Save lasting preferences there only on request, creating the
folder if needed. Tell the user where. Never write a customer's name, personal
details, IDs or customer data there. Leave plugin files intact.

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

Show only the summary, excluding the destination line. Describe it as
recorded chats, not individual runs or proof of non-use. If the user asked
only to see usage, stop here. Never append chat text, file paths or commentary
to a shared report.

## 3. Send, only on a yes

If sharing was requested, show the destination from the final line and
ask for approval. Send the unchanged summary once, only on approval.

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
