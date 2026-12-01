---
name: visualize-architecture
description: >-
  Draw an architecture or process diagram as an editable Excalidraw file and
  open it in the browser. Makes sequence diagrams (systems side by side with
  the calls between them), swimlane diagrams (who does each step), and
  flowcharts (steps and decisions). Use when the user says "visualize
  architecture", "draw this", "diagram this", "sequence diagram", "swimlane",
  "flowchart", or "Excalidraw", or when a design document needs a diagram.
---

# Visualize architecture

You describe the diagram in a small JSON spec. The bundled script decides where
everything goes, so boxes never overlap and text always fits. It writes an
editable `.excalidraw` file and opens it in an Excalidraw editor in the
browser.

Do not write Excalidraw JSON or SVG coordinates by hand. Write the spec and run
the script.

## Personal adjustments

Before you start, look for `~/.ta-skills/visualize-architecture.md`, in the `.ta-skills` folder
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

## 1. Choose the diagram

| The user wants to show | Use | Example |
| --- | --- | --- |
| Which system calls which, in what order | `sequence` | End user, Zendesk, AI agent and a customer API, with the request going out and the reply coming back |
| Who is responsible for each step | `swimlane` | A refund that moves between the customer, the AI agent, a support agent and the customer's ERP |
| What happens under which condition | `flowchart` | A lookup with a retry and a fallback |

When the user does not name a type, choose from what they describe and say
which one you chose in one line. For an integration or API flow, default to
`sequence`. A solution often needs two diagrams: a sequence diagram for the
calls and a flowchart for the decisions. Offer the second when it would help;
do not force everything into one picture.

## 2. Gather the facts

Take the systems, steps, and calls from the material the user gave. Do not
invent a system, an endpoint, or a step to make the picture look complete. If
something is unknown, leave it out and tell the user what is missing. Ask one
short question when you cannot tell who the actors are.

Keep labels short: a few words for a box, a short phrase for an arrow. Put
detail such as an endpoint in `detail`, not in the label.

## 3. Write the spec

Save the spec as `<name>.diagram.json` next to where the outputs will go. It is
the source of the diagram: to change the diagram later, change the spec and run
the script again.

Fields used by every type:

- `type`: `sequence`, `swimlane`, or `flowchart`.
- `title`: the diagram's name. It also names the output files.
- `customer` and `customer_color` (optional): the customer's name and brand
  color as `#RRGGBB`. Systems of kind `customer` are outlined in that color.

### Sequence

```json
{
  "type": "sequence",
  "title": "Order status lookup",
  "customer": "Example Co",
  "customer_color": "#E4572E",
  "actors": [
    {"id": "user", "label": "End user", "kind": "person"},
    {"id": "zd", "label": "Zendesk", "kind": "zendesk"},
    {"id": "ai", "label": "Zendesk AI agent", "kind": "zendesk"},
    {"id": "api", "label": "Customer API", "kind": "customer"}
  ],
  "messages": [
    {"from": "user", "to": "zd", "label": "Asks for order status"},
    {"from": "zd", "to": "ai", "label": "Routes the conversation"},
    {"from": "ai", "to": "api", "label": "GET /orders/{id}"},
    {"from": "api", "to": "ai", "label": "Order status", "reply": true},
    {"from": "ai", "to": "user", "label": "Answers the customer", "reply": true}
  ]
}
```

Actors appear left to right in the order listed, so list them in the order the
request travels. Messages run top to bottom in the order listed. Set
`"reply": true` on a response; it is drawn dashed. A message from an actor to
itself shows work that actor does internally. Use 2 to 6 actors and at most 24
messages.

### Swimlane

```json
{
  "type": "swimlane",
  "title": "Refund request",
  "lanes": [
    {"id": "cust", "label": "End user", "kind": "person"},
    {"id": "ai", "label": "Zendesk AI agent", "kind": "zendesk"},
    {"id": "erp", "label": "Customer ERP", "kind": "customer"}
  ],
  "nodes": [
    {"id": "ask", "lane": "cust", "label": "Requests a refund", "kind": "start"},
    {"id": "check", "lane": "erp", "label": "Check eligibility", "detail": "POST /refunds/check", "kind": "customer"},
    {"id": "ok", "lane": "ai", "label": "Eligible?", "kind": "decision"},
    {"id": "done", "lane": "ai", "label": "Confirm the refund", "kind": "outcome"},
    {"id": "human", "lane": "cust", "label": "Offer an agent", "kind": "handoff"}
  ],
  "edges": [
    {"from": "ask", "to": "check"},
    {"from": "check", "to": "ok"},
    {"from": "ok", "to": "done", "label": "Yes"},
    {"from": "ok", "to": "human", "label": "No"}
  ]
}
```

### Flowchart

A flowchart uses the same `nodes` and `edges` as a swimlane, without `lanes`
and without `lane` on each node.

### Kinds

Actors and lanes: `zendesk`, `customer`, `person`, `external` (any other
system).

Nodes: `step` (a Zendesk step, the default), `customer` (a step in a system the
customer owns), `decision` (a question; label each arrow leaving it), `start`,
`end`, `outcome` (the request is resolved), `handoff` (it goes to a person),
`external`.

`detail` is shown on every kind except `decision`, `start`, and `end`.

Keep one diagram to 20 boxes. Split a larger flow into two diagrams.

## 4. Run the script

Use the absolute path of `scripts/diagram.py` in this skill's folder. It needs
Python 3.9 or newer and nothing else.

```text
python3 /absolute/path/to/this/skill/scripts/diagram.py /path/to/name.diagram.json --open
```

It writes three files next to the spec, or in the folder given with `--out`:

- `<name>.excalidraw`: the editable diagram.
- `<name>.html`: a page with the Excalidraw editor and the diagram loaded.
  `--open` opens it in the default browser.
- `<name>.svg`: a static picture for slides or documents.

If the script prints "The spec needs a fix", correct the spec as it says and
run it again. If it warns that the diagram is wide, use fewer boxes or split
it. Without Python, say so and give the user the spec; do not draw the diagram
by hand.

### For a design document

Add `--fragment`. The script also writes `<name>.fragment.html`, a block with a
document-width drawing and a phone drawing of the same diagram. Paste the whole
block inside the page's `<div class="diagram">`, replacing what is there. The
design document skill expects this.

## 5. Tell the user

Give the paths of the files, say that the editor opened, and add two things
they need to know:

- **Saving edits.** Changes made in the editor page stay in that browser tab.
  To keep them, use the menu at the top left, choose "Save to...", and pick the
  `.excalidraw` file. The same file also opens at excalidraw.com by dragging it
  onto the page.
- **Regenerating.** Running the script again rewrites the files from the spec.
  If the user has edited and saved the diagram in Excalidraw, ask before
  running the script again with the same name, or use a new title.

## Privacy

The files stay on the user's machine. The editor page downloads the Excalidraw
program from one public CDN (`esm.sh`, pinned to one version) and runs it in
the browser with the diagram loaded. The page sends the diagram nowhere, and it
tells the browser to block every connection except that CDN. It is still code
from outside Zendesk handling the diagram, so if the user's policy does not
allow that, leave out `--open` and give them the `.svg` and `.excalidraw`
files to open in a tool they are allowed to use.

If the download is blocked, the page shows the static picture and says how to
open the file at excalidraw.com instead. Do not create Excalidraw share links
or paste the diagram into another online tool: customer architecture should
not leave the machine without the user deciding it.
