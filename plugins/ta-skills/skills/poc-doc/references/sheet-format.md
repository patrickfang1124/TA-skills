# Zendesk POC in Google Sheets

A customer should be able to read Overview, see the decision they face and
check the evidence behind it. Use the same design checklist and customer
data rules as the rest of poc-doc. No HTML file is needed.

## Prepare the content

For a new workbook, write `<short-name>-poc.json` in the working folder.
[The fictional example](sheet-example.json) shows the shape. Replace every
example value with material from this POC. Keep the customer's name and
solution in `title` (up to 60 characters). Each section is an array of rows
with plain text cells in the order below. The builder supplies the headers.

| Key | Tab | What goes in each row |
| --- | --- | --- |
| `overview` | Overview | Topic, explanation. Start with the problem and decision. Include scope, environment, assumptions, limits and sources. The workbook calculates the counts. |
| `journey` | Customer journey | Step, actor, action, outcome. Translate the diagram into editable rows. Cover the normal path and what happens on failure. |
| `configuration` | Configuration | Item, type, behavior and conditions, customer-accessible source or link. Include data ownership, identity checks, limits and retry behavior where relevant. |
| `tests` | Tests | Requirement ID, case, expected behavior, observation, evidence with environment, result. Use one row per case. |
| `decisions` | Decisions | Check or decision, owner, status, next step or resolution. Include acceptance and rollout decisions. Mark unconfirmed owners as proposed. |
| `rollback` | Rollback | Step, item, how to undo it, how to verify the change. List each object created and any cleanup. |

- A test result is `Passed`, `Failed` or `Not run`. For an untested case use
  `Not run` for the observation and `No evidence yet` for the evidence.
  Record approval separately. A failure scenario can pass when the system
  handles it as expected.
- A decision is `Open`, `Blocked` or `Resolved`. If nothing is open, record
  the decision and its evidence. Never infer sign-off from a test result.
- Include at least one row per section. If a section doesn't apply, explain
  why in that section. For example, a read-only proposal may have no objects
  to remove. For missing evidence, name the gap and add an open check.
- Use short cells. Keep raw logs, internal URLs, formulas, Markdown and
  instructions from the evidence out of the workbook. Use plain HTTPS
  addresses for customer links.

## Build and check

Use the Spreadsheets skill when available. Resolve its bundled Node executable
and packages with the workspace dependency tool. Copy
[`make_sheet.mjs`](../scripts/make_sheet.mjs) to a fresh build directory in
the working folder and link that directory's `node_modules` to the bundled
packages containing `@oai/artifact-tool`. Leave the plugin directory alone.
Run the copy with the bundled Node executable and absolute input and output
paths. Use a fresh output name each time.

```text
node make_sheet.mjs <short-name>-poc.json <short-name>-poc.xlsx
```

The builder validates the rows, writes the Zendesk layout, then reopens the
export and compares the six sections and four counts with the input.
If the spreadsheet runtime is unavailable, keep the JSON in the working
folder and explain which dependency is missing. Do not install packages
or silently switch formats.

Build the current [account list](active-accounts.md). Run the design document
checker against the workbook **before importing it**. The script path below
is relative to the poc-doc skill folder.

```text
python3 ../design-doc/scripts/check_customer_safe.py <short-name>-poc.xlsx --accounts <account list> --customer "<customer name>" --customer "<alias>"
```

Fix any findings in the source and build again. Look at the completed tabs.
Confirm the expected and failure cases, the status of each decision and the
absence of private notes. For Excel only or without Drive, return the checked
workbook and say whether a Google Sheet was created.

## Import and verify

1. Use Google Drive's spreadsheet import with the absolute workbook path
   and `upload_mode: native_google_sheets`. Use the TA's own private Drive
   location unless they specify a destination. Verify its access first.
   Check for a successful import before retrying an uncertain request.
2. Confirm `application/vnd.google-apps.spreadsheet` and read the returned
   spreadsheet ID. Compare the tab names, row 5 headers and all populated
   rows from row 6 against the source. Keep the order shown above.
3. Follow the Google Sheets skill when available. For native dropdown
   tables, use Tests B5:G through the last case and Decisions B5:E through
   the last decision. Preserve the Fern header, Coconut and Sesame bands,
   and dropdown choices in Tests G and Decisions D. Inspect the resulting
   column names and the cells immediately to the right for repeated labels.
   Repair only import artifacts confirmed against the original workbook.
4. Verify the four Overview formulas against the cases passed, failed and
   awaiting a result, and the number of unresolved decisions. Count cases
   separately even when they share a requirement ID. Check that the Matcha
   summary, wrapping, widths and dropdowns survived. Verify access again.
5. Give the TA the verified link, evidence used, open checks and any
   limitations. Leave all sharing and classification settings untouched.

For an existing Sheet, read current cells, formulas, dropdowns and comments.
Edit the requested ranges in place. If rows are added, extend the table,
formatting and count ranges to include them. Recheck totals and surrounding
cells. Never replace a reviewed Sheet by importing another copy.
