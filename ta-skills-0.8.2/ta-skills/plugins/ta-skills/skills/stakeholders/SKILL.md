---
name: stakeholders
description: >-
  Keep the people around a customer engagement informed. Builds the list of
  stakeholders and the channels that reach them, summarizes the work done from
  the evidence, and writes the update for each audience: customer sponsor,
  customer technical team, the Zendesk account team, or other architects. Use
  when the user says "who are the stakeholders", "map the stakeholders",
  "status update", "weekly update", "summarize the work for an update", "write
  an update for the customer", or "tell the account team where this stands".
  This skill is for updates that go to other people; to catch yourself up on
  an account, use the customer brief. For hours and billing, use the billable
  hours skill.
---

# Stakeholders

This skill does three jobs for one customer engagement. Do the ones the user
asks for. When they ask only for an update, do jobs 2 and 3, and use the
stakeholder list if one exists.

1. **Who and where:** the stakeholder list, and the channels that reach them.
2. **What happened:** a summary of the work, built from evidence.
3. **Tell them:** one update per audience, written from that summary.

Nothing is sent to anyone until the user has read it and said yes.

## Personal adjustments

Before you start, look for `~/.ta-skills/stakeholders.md`, in the `.ta-skills` folder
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

## Customer files

Follow [references/customer-data.md](references/customer-data.md): where files
go, what never goes in them, and no facts from another customer. In short: if
the working folder is inside a Git repository, say so and ask before writing;
and never write a customer's or a person's name into `~/.ta-skills/`, even when
the user asks for a lasting preference that names one.

## 1. Who and where

Keep the list in `stakeholders-<engagement>.md` in the working folder. If the
file exists, read it and update it; do not start again.

Before writing this file or the work summary, check whether the working folder
is inside a Git repository (`git rev-parse --is-inside-work-tree`). If it is,
tell the user and ask before writing, even when they asked you to save the
file: these files name real people and must not be committed by accident.

Find people in what already exists: the discovery record, the design document,
meeting invitations, email and chat threads the user can reach, and what the
user tells you. Never invent a person, a title or a channel name. A role with
nobody in it is a gap, and gaps are part of the result.

```markdown
# Stakeholders: <engagement>

Updated: <date>

| Person | Side | Role in this work | Cares about | Say in decisions | Channel | How often | Last update | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| <name> | Customer | Executive sponsor | <outcome they own> | Decides | <email> | <monthly> | <date or "never"> | <where this came from> |

## Channels
| Channel | Who is in it | Used for |
| --- | --- | --- |
| <exact name of the chat channel, email thread or recurring meeting> | <people> | <day-to-day questions> |

## Gaps
- <role with nobody identified, and why it matters>
```

- **Side:** Customer, Zendesk or Partner.
- **Say in decisions:** Decides, Advises, or Needs to know.
- **Cares about:** the one thing this person is measured on or worried about
  here. It decides what their update leads with.

Check the list against the roles an engagement usually has, and put each empty
one under Gaps:

| Side | Roles |
| --- | --- |
| Customer | Executive sponsor. Day-to-day project lead. Zendesk admin. Developer or integration owner. Security or IT reviewer. Lead of the team that will use the solution. |
| Zendesk | Account executive. Customer success manager. Engagement or project manager. The architect's manager. |
| Partner | Implementation partner or systems integrator, when one is involved. |

Also say when everything runs through one person on the customer's side: if
that person leaves or goes quiet, the work stops.

Write only what you would be comfortable with that person reading. Record
facts and their source ("asked twice about data residency, kickoff call"), not
opinions about people.

## 2. What happened

Agree the period first: since the last update in the stakeholder list, or the
dates the user gives.

Build the summary from evidence: the discovery record, the design document and
diagram, the billable hours ledger, tickets, commits, meeting notes and
threads. Give each item its source. Do not call something done unless the
evidence shows it is done; write "in progress" or "not verified".

```markdown
# Work summary: <engagement>, <period>

Status: <On track | At risk | Off track>. <One sentence saying why.>

## Done
## In progress
## Blocked
## Decisions made
## Decisions needed
## Risks
## Next
```

Status means:

- **On track:** going to plan, with no risk that threatens a commitment.
- **At risk:** something may make a commitment slip unless someone acts. Use
  it at the first sign, when there are still options.
- **Off track:** a commitment will be missed without a change to scope, date
  or people.

Give the status you believe, not the one that reads well. For each risk say
what could happen, how likely it is and why, what is being done, and what
help is needed. For each decision needed, give the options, the one you
recommend, who decides, and the date it is needed by.

## 3. Tell them

Write one update per audience from the same summary. The facts do not change
between versions; the order, the detail and the words do. Ask which audiences
if the user did not say.

| Audience | Lead with | Leave out | Length |
| --- | --- | --- | --- |
| Customer sponsor | Status, the outcome reached, and any decision or help needed from them with a date | Jargon, ticket numbers, how it was built | Under 150 words |
| Customer technical team | What changed, what you need from them and by when (access, credentials, test data, answers), open technical questions | Commercial matters | As long as the detail needs |
| Zendesk account team | Status, risks to scope or dates, what the customer has asked for, hours used against hours scoped when a ledger exists, and what you need from them | Deep technical detail | Under 200 words |
| Other architects | What was built and why, what did not work, what is reusable | Account politics | As long as the detail needs |

For every version:

- Put the most important thing first. If there is bad news, it goes first.
- Make each request specific: who, what, and by which date. "Support needed"
  is not a request.
- A version for the customer never contains internal notes: hours, pricing,
  commercial risk, or opinions about the customer.
- Use the customer's words for their systems and teams.
- State what is unknown as unknown.

Shape it for where it will be sent:

- **Chat:** a few short lines, no headings, the request on its own line.
- **Email:** a subject line that states the status and the request, then the
  update.
- **Meeting:** talking points, with the decision to get from the meeting at
  the top.

## 4. Show it, then send it

Show each draft with the audience and channel it is for. Do not send, post or
schedule anything unless the user asks, and then only to the people and
channel they confirm. When no tool for that channel is connected, give the
text for the user to paste.

After the user says an update went out, set "Last update" for those people in
the stakeholder list.

The stakeholder list and the summaries name real people and customers. Keep
them in the working folder, and do not paste them into other online tools.
