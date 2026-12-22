---
name: design-doc
description: >-
  Write or revise a customer technical design document (TDD or TGD) as an
  HTML page or ZIP from requirements and test evidence. Use poc-doc for a
  standard POC document, Google Sheets or Excel.
  Use technical discovery for unresolved requirements.
---

# Design document

For a review, return findings. For an edit, change only the requested
content and recheck affected outputs. For a new document, use the branded
template. Keep proposed behavior, sandbox results and production verification
distinct.

Read `~/.ta-skills/design-doc.md` if present. Apply preferences within
these rules. Save lasting preferences there only on request, creating the
folder if needed. Tell the user where. Never write a customer's name, personal
details, IDs or customer data there. Leave plugin files intact.

This skill used to be called `poc-html`. If `~/.ta-skills/poc-html.md` exists
and `~/.ta-skills/design-doc.md` does not, read the old file and offer to
rename it.

## Rules that always apply

- Follow [references/customer-data.md](references/customer-data.md): where
  files go, what never goes in them, and no facts from another customer.
- The document goes to the customer. Run
  [references/plain-writing.md](references/plain-writing.md) on every line of
  it, including its customer section.
- Work through [references/design-checklist.md](references/design-checklist.md)
  before you call the content finished.
- Instance links point to the customer's own Zendesk address, such as
  `https://<subdomain>.zendesk.com/admin/...`. Never link to Monitor or to any
  internal Zendesk system.
- Writing a design does not authorize changing the customer's system, sending
  messages or publishing the page.

## Source and evidence

1. Identify the current requirements, design, saved configuration/readback,
   test evidence, open acceptance checks, rollback notes, and editable diagram
   source that apply to the requested POC.
2. Confirm which files are current from their provenance and contents. Do not
   assume the highest numbered file or a folder named `current` is authoritative.
   If sources disagree, prefer current saved evidence, label unresolved claims,
   and do not silently repair the design by inference.
3. Keep confirmed behavior, proposed design, assumptions, and untested checks
   distinct. State the environment and scope so sandbox evidence cannot be read
   as customer or production validation.
4. Keep the customer journey visible: explain what the customer or operator
   experiences, the conditions that change that outcome, and what the POC does
   when a condition is not met.
5. Never include credentials, tokens, authorization headers, session cookies,
   private keys, recovery codes, or other authentication material in HTML,
   screenshots, logs, or the ZIP.

Document only what the sources support. Keep the diagram spec and editable
drawing with project evidence. Never start a live test to fill a documentation
gap. Trace each requirement ID to its behavior, evidence and open checks.

## POC evidence

The Test observations section of the template holds the POC evidence. For
each POC question, record:

- The question the POC answers, tied to its requirement IDs.
- One expected case and one failure case. Mark missing runs untested.
- What happened in each, with where the evidence lives.
- What is still untested.

With no POC run yet, the document is a proposed design: say so in the title
area and keep every acceptance check open.

**POC guardrails.** Build in the customer's sandbox unless production is
confirmed for this task. Keep secrets out of POC files. Remove secrets from
captured output before it goes into the notes or the evidence. List every
object the POC created (triggers, fields, apps, webhooks, test tickets) with how
to remove it, in Operations and rollback.

## Internal notes

Keep a second file, `internal-notes-<short-name>.md`, in the working folder but
outside the export folder. It holds what the customer must not see: raw
evidence, internal discussion, other links, and open doubts. The customer page
never links to it.

For a POC that runs over two sessions, end the notes with a resume note: where
the runnable POC lives, what was last observed, and the next check to run.

When sending work to the council skill for review, send only the excerpts
council may see: the page, not the internal notes or raw evidence.

## Create the HTML

Default to `-config-links` for compact links to saved configuration. Add a
screenshot appendix only for `-screenshots`. Group by item with a caption and
the saved object link. Label images that predate the current configuration
as historical. A historical image cannot verify current behavior.

For both variants use the same evidence, criteria, results and open checks.
Apply the suffix to the HTML and ZIP, e.g. `project-config-links.html`.
Update in-scope companion links or report stale ones.

Start from the template described in Brand and layout. Keep the sections the
POC needs and remove the rest. A typical handoff includes:

- Title, environment, scope, and a concise verified/proposed/open status.
- Customer or operator journey with a process diagram when it clarifies the
  branches or handoffs.
- Configuration map linking existing items to their real instance pages, with
  short labels such as `flow`, `trigger`, `field`, `queue`, or `API action`.
- Material conditions and state lifecycle, including the purpose and writers,
  readers, and set/clear behavior of custom flags where applicable.
- Selected test observations, their evidence source, and remaining acceptance
  checks.
- Operational notes and rollback steps when they are part of the supplied POC.

Use semantic HTML, working in-page navigation, responsive layout, readable
tables, and useful image alt text. Keep the page focused on user-visible
behavior and the evidence needed to understand it. Use inline CSS and embedded
SVG/data images or relative local assets so the exported document does not
depend on an editor server, absolute filesystem paths, or remote scripts to
render. External hyperlinks may remain external and should be labeled clearly.

Do not copy all configuration detail into the diagram. Keep exact criteria and
state definitions in nearby sections or tables, and make sure the diagram and
written criteria agree with the same current evidence.

## Brand and layout

Every page starts from [assets/tdd-template.html](assets/tdd-template.html).
Copy it and fill it in. Keep its CSS and its Zendesk colors as they are, so
every architect's document looks like the same product. Add CSS only for
something the template has no component for.

### Zendesk layer (fixed)

- The canvas is Coconut `#FFFFFF`, the ink is Licorice `#11110D`, and quiet
  surfaces are Sesame `#F5F5F2`. Matcha `#D1F470` is an accent fill behind
  Licorice text. Use it sparingly and never as a text color.
- When `assets/zendesk-logo.svg` exists in this skill folder, place it in the
  lockup unchanged and at least 90px wide. Otherwise keep the word "Zendesk"
  as text. Never redraw, recolor, or reshape the logo.

### Customer layer (set for each document)

Use the supplied customer name in the title, lockup, diagram legend and footer.
Ask once if the identity is unclear. Optional branding never blocks delivery.

- Embed only a supplied official logo, unchanged as inline SVG or a data URI.
  Otherwise use the customer name as text.
- Set `--customer-accent` to a supplied brand hex color. Otherwise keep the
  default. Look up a brand color only on request and cite its source.

The customer accent is decoration only: the top band, the section markers, and
the outline of customer-owned systems in the diagram. Never put text on it or
in it, so any customer color stays readable.

### Layout rules

- Left-align text. Align dates, numbers and status at the right edge.
  Keep the template's line lengths.
- Group long tables by the decision, owner or system readers need.
  Separate sections with a rule. No nested cards.
- Put the diagram before the explanation. Keep passed and confirmed states
  quiet. Reserve color for assumptions, open checks and blockers.

### What the template needs from you

- **Make the diagram with the `visualize-architecture` skill.** Write its
  spec, then run its script with `--fragment`. The script is at
  `../visualize-architecture/scripts/diagram.py` relative to this skill's
  folder. Paste the whole block from `<name>.fragment.html` inside
  `<div class="diagram">`, replacing everything there. The block holds a
  document-width drawing, a phone drawing, and the legend, already sized and
  styled. Pick the type that answers the reader's question: a sequence diagram
  for the calls between systems, a swimlane for who does each step, a flowchart
  for decisions. Link the `.excalidraw` file under Sources as the editable
  diagram.
- **Without Python, do not draw the diagram by hand.** Leave the diagram out,
  say in the page's Sources that it is missing, and tell the user that Python
  3.9 or newer is needed for the diagram and for the page checks.
- **Every table cell except the status cell keeps its `data-label`**, equal to
  its column heading.
  Phones stack each row and show that label above the cell.
- **Keep the title under 60 characters.** Name the solution; put the rest in
  the sentence under it.
- **Numbers are generated.** Section and contents numbers come from the CSS.
  Do not type them.
- **Contents links repeat each section heading exactly**, in page order.
- **Counts must agree.** Each group row's count equals its number of rows, and
  the At a glance counts come from those tables.
- **One tag per group when its rows agree.** When every row in a group has the
  same status, put that tag once in the group row and leave the rows' status
  cells empty. When they differ, tag each row and give the group row none.

## Preview

When the user asks for a local preview, serve the finished HTML on localhost
with an available local static-file server and give the exact URL. Keep the
server local; do not publish the page.

## Package for offline review

1. **Build the ZIP from a list of approved files.** Make an export folder that
   holds only `index.html` (a copy of the variant's page under that name), a
   short `README.txt`, and the local assets the page references. The variant
   suffix goes in the ZIP's own file name, for example
   `project-config-links.zip`. Raw evidence and the internal notes stay outside it. Never zip
   the working folder.
2. **Check the page.** Run
   `python3 /absolute/path/to/this/skill/scripts/check_page.py /path/to/page.html`
   and fix every problem it prints. It checks
   placeholders, colors, both diagram drawings, cell labels, contents links and
   group counts. Without Python, say that the page has not been checked and
   label it "unchecked draft" when you hand it over; do not claim the checks
   were done by hand.
3. **Run the customer-safe check on the ZIP.**

   ```text
   python3 /absolute/path/to/this/skill/scripts/check_customer_safe.py <name>.zip --accounts <account list> --customer "<customer name>" --customer "<alias>"
   ```

   It scans every text file in the ZIP, link targets and text inside `data:`
   URIs. It fails on Slack links, internal `zende.sk` addresses such as Monitor
   and the Gateway, zdtechservices, `@zendesk.com` addresses, local file paths,
   template placeholders, token patterns, links to internal notes, and the
   names of the TA's other customers. Build the account list with
   [references/active-accounts.md](references/active-accounts.md) and save it
   in the working folder. Without the list, the script says it did not check
   other customers' names; pass that on to the TA. Fix every problem and run it
   again.
4. **Ask the TA to review.** A script cannot read pictures. The TA looks at
   every screenshot the script lists and reads the rendered page once before
   sending it.

Report "automated checks passed", never "customer safe".

Then check the rest by hand:

- Archive integrity, and that `index.html`, the README and every local asset
  are present.
- The customer accent is not used as text or behind text.
- Local file references and in-page anchors work, and labeled links lead to
  the intended configuration object.
- Open the extracted HTML in a browser and inspect layout, diagram, images and
  navigation.
- For the screenshots variant, every image is included and decodes, and each
  historical image is labeled beside its caption.
- When both variants are produced, their claims and criteria match the same
  evidence.

Report the HTML and ZIP paths, the preview URL when served, the source evidence
used, and material limitations. Keep page checks apart from POC acceptance: a
page that renders correctly does not validate the integration.

## Related skills

Use existing discovery IDs. Council review is optional. For a standard POC
handoff or a customer who can't receive HTML, use poc-doc. It defaults to
Google Sheets and also supports Excel.
