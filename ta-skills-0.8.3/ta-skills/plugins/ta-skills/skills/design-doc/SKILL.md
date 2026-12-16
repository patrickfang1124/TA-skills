---
name: design-doc
description: >-
  Create the Technical Architect's technical design document (TDD) for a
  customer: a branded, compact HTML page built from discovery, configuration
  evidence, POC tests and diagrams, then packaged as a portable ZIP after a
  customer-safe check. Use when the user asks for a TDD, TGD, design document,
  solution design, technical design document, POC write-up, HTML technical
  handoff, local preview, or portable HTML ZIP. Use technical-discovery first
  when the requirements are not settled.
---

# Design document

Turn the evidence for a solution into a clear HTML design document that the
customer can open locally or receive as a portable ZIP. The document records
what the design is and what the POC proved. It does not configure anything, and
it does not prove that untested behavior works.

## Personal adjustments

Before you start, look for `~/.ta-skills/design-doc.md`, in the `.ta-skills` folder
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

If the POC has no evidence ledger or stable configuration source, create only
the documentation the available material supports and call out the evidence
needed to make stronger claims. Do not turn the HTML task into a live-system
change. For a new or changed diagram, use the bundled `visualize-architecture`
skill, and keep its `.diagram.json` spec and `.excalidraw` file alongside the
project evidence as the editable source.

## POC evidence

The Test observations section of the template holds the POC evidence. For
each POC question, record:

- The question the POC answers, tied to its requirement IDs.
- One expected case and one failure case, run in the customer's sandbox.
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

Choose the requested variant from the output purpose and use the matching
filename suffix. When the user does not name one, make `-config-links` and say
so in one line:

### `-config-links`

Use this for the compact process and configuration handoff. Center it on the
customer journey, current flow diagram, short labeled links to saved
configuration, exact criteria, evidence, open checks, and rollback. Keep the
configuration section link-focused and omit the large screenshot appendix.

### `-screenshots`

Use this for the same process handoff with configuration screenshots added.
Include the shared journey, criteria, evidence, open checks, and rollback, then
add a dedicated screenshot section or appendix grouped by configuration item.
Use concise captions that explain what the reader should see and why it
matters, and retain links to the saved objects. Label screenshots as
historical whenever they predate the configuration version described in the
text; a screenshot is not proof of the current saved state unless it was
captured from that state.

When both are requested, create both from the same current evidence and shared
content baseline. Keep status, criteria, test outcomes, and open checks aligned;
let the variants differ in navigation and visual evidence, not in POC claims.
Use `-config-links` and `-screenshots` in the HTML and ZIP filenames, for
example `project-config-links.html` and `project-screenshots.html`.
If a companion guide links to either variant, update those references to the
produced filenames when that guide is in scope. Otherwise report any stale
companion links instead of implying they point to the new versions.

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

Ask for these in one short question before building. Continue with the
fallback when the user does not have one.

1. **Customer name.** It appears in the title, the lockup, the diagram legend,
   and the footer.
2. **Customer logo.** Use only an official file the user supplies. Embed it
   unchanged as inline SVG or a data URI so the page stays portable. Do not
   redraw, recolor, crop, or stretch it, and do not take one from an image
   search. Fallback: the customer name as text.
3. **Customer brand color.** Set `--customer-accent` to its hex value. If the
   user does not know it and you can open the customer's public website, take
   the primary brand color from there and tell the user which color you chose
   and where it came from. Fallback: leave the default.

The customer accent is decoration only: the top band, the section markers, and
the outline of customer-owned systems in the diagram. Never put text on it or
in it, so any customer color stays readable.

### Layout rules

Readers arrive with one question and scan for the answer. They do not read the
page from top to bottom. Lay it out for scanning.

- **Lock content to edges.** Left-align text. Put status, numbers, and dates at
  the right edge of their row. Do not center body text.
- **Keep lines short.** Leave paragraphs at the template's width. Do not
  stretch text across the full page.
- **Differentiate.** When a list or table has many similar rows, group them
  under headings the reader would search by, such as what blocks the design,
  the owner, or the system. More spacing does not fix a wall of similar rows.
- **Show before you explain.** Put the diagram before the paragraph, a status
  pill in place of a sentence about status, and a type label in place of "this
  is a trigger". When something is unclear, replace text with a recognizable
  visual before adding more text.
- **Keep the expected state quiet.** Confirmed and passed items stay gray.
  Color is for assumed, open, untested, and blocked items, so those are what
  the eye finds. If most of a table is highlighted, regroup it.
- **No boxes inside boxes.** One rule separates sections. Do not wrap
  sections, tables, or lists in cards.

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

All bundled with TA Skills:

- The technical-discovery skill settles requirements, constraints and open
  questions before a design is written. Its discovery record and requirement
  register are a valid source for this page.
- The visualize-architecture skill makes the page's diagram, and a standalone
  Excalidraw diagram of the same solution.
- The council skill gives an independent review of the finished page by
  several model providers. This skill must work without it.
