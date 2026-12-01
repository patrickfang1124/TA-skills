# Active accounts

How to list the customer accounts a Technical Architect is working on. A test
keeps every copy of this file identical, so change all of them together.

Build the list fresh on each run. Do not reuse an old list from a file.

## Sources, in order

1. **zdtechservices tickets.** Engagement tickets assigned to the TA in the
   internal zdtechservices Zendesk instance, including technical assists that
   have no Certinia assignment. Use a Zendesk connector when one reaches
   zdtechservices; otherwise the browser, signed in as the TA. zdtechservices
   is internal, so it is never opened through Monitor.
2. **Certinia assignments.** Assignments active now. For hours, also the
   assignments that were valid on each work date, including projects that have
   since closed.
3. **Recent activity.** Slack, email and calendar from the period, to catch
   accounts the first two miss. Mark these "found by activity, not confirmed".
4. **The TA's own list.** If access to the sources above is limited, ask the TA
   for their accounts and label the result "partial".

## Merge

One account can appear under several names: a short name, the legal name, a
project code. Merge them into one row and keep every alias, so searches use
all of them. Keep different engagements at the same customer as separate rows
when their commitments differ.

## Output

A Markdown table with exactly these columns, one row per account. Separate
aliases with commas. The design document's check reads this table, and a
bullet list or a spreadsheet export would not be checked:

| Account | Aliases | Project | Found in | Confirmed |
| --- | --- | --- | --- | --- |

"Confirmed" is yes only for rows found in zdtechservices or Certinia. After the
table, list every source that could not be searched and why. Never describe an
unsearched source as checked.

Save the list only in the chat's working folder, never in `~/.ta-skills/`.
