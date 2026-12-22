---
name: poc-doc
description: >-
  Create or revise the standard Zendesk proof of concept (POC) document in
  Google Sheets. Use for poc-doc, non-HTML POC handoffs, POC spreadsheets,
  or a customer technical design (TDD or TGD) requested in Sheets or Excel.
  Use design-doc for HTML. For a narrative Google Doc, use the Google Docs
  skill when available.
---

# POC document

Use **Google Sheets** for a standard POC document or a non-HTML POC with
no other format specified. For Excel only, stop after the workbook check.
Keep explicit requests for a different format in that format.
For revisions, read the existing file first and preserve edits and comments.

Read `~/.ta-skills/poc-doc.md` if present. Apply preferences within these
rules. Save lasting preferences there only on request, creating the folder if
needed. Tell the user where. Never write a customer's name, personal details,
IDs or customer data there. Leave plugin files intact.

## Rules that always apply

- Follow [references/customer-data.md](references/customer-data.md): where
  files go, what never goes in them, and no facts from another customer.
- The document goes to the customer. Run
  [references/plain-writing.md](references/plain-writing.md) on every line.
- Work through [references/design-checklist.md](references/design-checklist.md)
  before you call the content finished.
- Use the evidence rules of the design document: keep confirmed behavior,
  proposed design, assumptions and untested checks distinct, and name where
  each result was observed. A sandbox pass is not production approval.
- Instance links point to the customer's own Zendesk address, such as
  `https://<subdomain>.zendesk.com/admin/...`. Never link to Monitor or to any
  internal Zendesk system.
- Never include credentials, tokens, authorization headers, session cookies
  or other authentication material.
- Writing the document does not authorize changing the customer's system,
  sharing the file, sending it or changing its access or classification.

## 1. Gather the evidence

Use the requirements, discovery record, saved configuration, test evidence,
open checks, rollback notes and diagram spec for this POC. Confirm which files
are current from their contents. If sources disagree, prefer current saved
evidence and label what is unresolved. Never start a live test to fill a gap.

For each POC question, record one expected case and one failure case, what
happened, where the evidence lives and what is still untested. With no POC
run yet, call the document a proposed design and keep every check open.

Keep raw evidence and internal discussion in `internal-notes-<short-name>.md`
in the working folder. Never link to it from the customer file.

## 2. Create and verify the workbook

Follow [the workbook instructions](references/sheet-format.md) for the
six tabs, Zendesk formatting, evidence checks, private import and readback.
For an existing Sheet, use the in-place edit instructions there.

The customer check is at `../design-doc/scripts/check_customer_safe.py`
relative to this skill. Run it on the workbook before importing it.
Return the verified Google Sheets link or the local workbook when requested
or when Drive is unavailable. State what is still untested.
