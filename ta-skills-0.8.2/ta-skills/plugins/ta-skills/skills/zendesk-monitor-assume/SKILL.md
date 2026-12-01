---
name: zendesk-monitor-assume
description: >-
  Open a customer's Zendesk instance in the browser through Monitor's assume
  flow, with the sandbox by default unless production is confirmed. Use when
  the user says "open the customer's sandbox", "check the customer's Zendesk",
  "log into their instance", "look at their triggers", or any task needs
  browser access to a customer's Zendesk account.
---

# Customer Zendesk access

When a task needs browser access to a customer's Zendesk instance, go in
through Monitor's assume flow. Never use a direct sign-in, single sign-on or a
copied subdomain URL.

## Personal adjustments

Before you start, look for `~/.ta-skills/zendesk-monitor-assume.md`, in the `.ta-skills` folder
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

## Rules

- Use the customer's sandbox unless the user confirms production for this
  task. Production still goes through Monitor.
- Only look, unless the TA asks for a change. Before saving any change in a
  customer's instance, show the exact change and wait for a yes. In
  production, ask again for each change.
- Build the link with this shape, using the real IDs for the target account
  and user:

  ```text
  https://monitor.zende.sk/assumes?account_id={account_id}&mobile=false&user_id={user_id}
  ```

- Never guess IDs, and never reuse IDs from an example or another task. The
  account ID and user ID are on the customer's account page in Monitor, and
  often in the engagement ticket in zdtechservices. If neither is available,
  ask the user.
- If the user gives a direct Zendesk URL, find the account and user IDs, then
  go in through Monitor instead.
- If Monitor asks for a reason, enter exactly `TA`.
- zdtechservices is Zendesk's own internal instance, not a customer's. Never
  open it through Monitor; use the TA's normal sign-in.
- Links that go into customer documents point to the customer's own address,
  such as `https://<subdomain>.zendesk.com/admin/...`, never to Monitor.
