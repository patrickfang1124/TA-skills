#!/usr/bin/env python3
"""Lay out an architecture diagram from a small JSON spec.

Usage: python3 diagram.py spec.json [--out DIR] [--open] [--fragment] [--overwrite]

Writes, next to the spec or in --out:
  <name>.excalidraw     the editable diagram (opens in Excalidraw)
  <name>.html           a local page with the Excalidraw editor and the diagram loaded
  <name>.svg            a static picture of the diagram
  <name>.fragment.html  with --fragment: wide and tall drawings for the design document page

The spec says what is in the diagram. This script decides where everything
goes, so boxes never overlap and text always fits. Python 3.9 or newer,
standard library only. Nothing is sent anywhere; the editor page loads the
Excalidraw library from a CDN and keeps the diagram in the browser.
"""
import argparse
import hashlib
import html
import json
import re
import sys
import webbrowser
from pathlib import Path

LICORICE, COCONUT, SESAME = "#11110D", "#FFFFFF", "#F5F5F2"
MATCHA, PINEAPPLE = "#D1F470", "#FEEB7E"
INK2, INK3, RULE = "#4A4A44", "#6E6E66", "#C9C9C1"
DEFAULT_ACCENT = "#6E6E66"
TYPES = ("sequence", "swimlane", "flowchart")
ACTOR_KINDS = ("zendesk", "customer", "person", "external")
NODE_KINDS = ("step", "customer", "decision", "start", "end", "outcome", "handoff", "external")
EXCALIDRAW_VERSION = "0.18.0"


class SpecError(Exception):
    pass


# ---------------------------------------------------------------- text helpers

def text_width(text, size, bold=False):
    total = 0.0
    for char in text:
        if char in "iljtfr.,:;|!'()[]{} /":
            total += 0.32
        elif char in "mwMW@":
            total += 0.88
        elif char.isupper():
            total += 0.68
        elif char.isdigit():
            total += 0.57
        else:
            total += 0.53
    return total * size * (1.06 if bold else 1.0)


def pieces(word, size, max_width, bold):
    """Split one word that is wider than the line (a URL or an endpoint) into parts that fit."""
    parts = []
    while len(word) > 1 and text_width(word, size, bold) > max_width:
        cut = len(word) - 1
        while cut > 1 and text_width(word[:cut], size, bold) > max_width:
            cut -= 1
        parts.append(word[:cut])
        word = word[cut:]
    return parts + [word]


def wrap(text, size, max_width, bold=False):
    lines, current = [], ""
    words = [part for word in str(text).split() for part in pieces(word, size, max_width, bold)]
    for word in words:
        trial = (current + " " + word).strip()
        if current and text_width(trial, size, bold) > max_width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines or [""]


def slug(text):
    plain = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return plain or "diagram-" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def seed(*parts):
    return int(hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:8], 16) % 2000000000


# ---------------------------------------------------------------- scene model

class Scene:
    def __init__(self, title):
        self.title = title
        self.compact = False
        self.boxes, self.paths, self.texts, self.bands, self.badges = [], [], [], [], []
        self.steps = []          # numbered step labels (tall sequence)
        self.kinds = []          # kinds used, for the legend
        self.w = self.h = 0

    def box(self, **kw):
        self.boxes.append(kw)
        if kw["kind"] not in self.kinds:
            self.kinds.append(kw["kind"])

    def path(self, pts, dashed=False, head="arrow", cls="edge", start=None, end=None):
        self.paths.append(dict(pts=[(round(x, 1), round(y, 1)) for x, y in pts], dashed=dashed, head=head,
                               cls=cls, start=start, end=end))

    def text(self, x, y, text, anchor="start", cls="edge-label", size=12, bold=False, upright=False):
        self.texts.append(dict(x=round(x, 1), y=round(y, 1), text=text, anchor=anchor, cls=cls, size=size, bold=bold,
                               upright=upright))

    def fit(self, pad=6):
        xs, ys = [0], [0]
        for b in self.boxes + self.bands:
            xs += [b["x"], b["x"] + b["w"]]
            ys += [b["y"], b["y"] + b["h"]]
        for p in self.paths:
            xs += [x for x, _ in p["pts"]]
            ys += [y for _, y in p["pts"]]
        for t in self.texts:
            width = text_width(t["text"], t["size"], t["bold"])
            if t["upright"]:                         # reads bottom to top, centred on (x, y)
                xs += [t["x"] - t["size"], t["x"] + 4]
                ys += [t["y"] - width / 2, t["y"] + width / 2]
                continue
            left = t["x"] - (width if t["anchor"] == "end" else width / 2 if t["anchor"] == "middle" else 0)
            xs += [left, left + width]
            ys += [t["y"] - t["size"], t["y"] + 4]
        for b in self.badges:
            xs += [b["x"] - 10, b["x"] + 10]
            ys += [b["y"] - 10, b["y"] + 10]
        dx, dy = pad - min(xs), pad - min(ys)
        for b in self.boxes + self.bands:
            b["x"] += dx
            b["y"] += dy
        for p in self.paths:
            p["pts"] = [(x + dx, y + dy) for x, y in p["pts"]]
        for t in self.texts + self.badges:
            t["x"] += dx
            t["y"] += dy
        self.w, self.h = round(max(xs) + dx + pad), round(max(ys) + dy + pad)


# ---------------------------------------------------------------- validation

def need(condition, message):
    if not condition:
        raise SpecError(message)


def validate(spec):
    need(isinstance(spec, dict), "The spec must be a JSON object.")
    need(spec.get("type") in TYPES, f'"type" must be one of: {", ".join(TYPES)}.')
    need(isinstance(spec.get("title"), str) and spec["title"].strip(), 'Give the diagram a "title".')
    color = spec.get("customer_color")
    need(color is None or re.fullmatch(r"#[0-9A-Fa-f]{6}", str(color)), '"customer_color" must look like #E4572E.')

    def ids(items, name, kinds):
        need(isinstance(items, list) and items, f'"{name}" must be a non-empty list.')
        seen = []
        for item in items:
            need(isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"],
                 f'Every item in "{name}" needs an "id".')
            need(item["id"] not in seen, f'The id "{item["id"]}" appears twice in "{name}".')
            need(isinstance(item.get("label"), str) and item["label"].strip(), f'"{item["id"]}" needs a "label".')
            need(item.get("kind", kinds[0]) in kinds,
                 f'"{item["id"]}" has kind "{item.get("kind")}"; use one of: {", ".join(kinds)}.')
            need(item.get("detail") is None or isinstance(item["detail"], str),
                 f'"{item["id"]}": "detail" must be text in quotes.')
            seen.append(item["id"])
        return seen

    if spec["type"] == "sequence":
        actors = ids(spec.get("actors"), "actors", ACTOR_KINDS)
        need(2 <= len(actors) <= 6, "A sequence diagram needs 2 to 6 actors.")
        need(isinstance(spec.get("messages"), list) and spec["messages"], '"messages" must be a non-empty list.')
        need(len(spec["messages"]) <= 24, "Keep a sequence diagram to 24 messages; split longer flows.")
        for number, message in enumerate(spec["messages"], 1):
            need(isinstance(message, dict), f'Message {number} must be an object with "from", "to" and "label".')
            for end in ("from", "to"):
                need(message.get(end) in actors, f'Message {number}: "{end}" must be one of the actor ids.')
            need(isinstance(message.get("label"), str) and message["label"].strip(), f"Message {number} needs a label.")
        return
    lanes = ids(spec.get("lanes"), "lanes", ACTOR_KINDS) if spec["type"] == "swimlane" else []
    nodes = ids(spec.get("nodes"), "nodes", NODE_KINDS)
    need(len(nodes) <= 20, "Keep a diagram to 20 boxes; split larger flows into two diagrams.")
    for node in spec["nodes"]:
        if spec["type"] == "swimlane":
            need(node.get("lane") in lanes, f'Node "{node["id"]}" needs a "lane" that is one of the lane ids.')
    need(isinstance(spec.get("edges"), list), '"edges" must be a list.')
    for number, edge in enumerate(spec["edges"], 1):
        need(isinstance(edge, dict), f'Edge {number} must be an object with "from" and "to".')
        for end in ("from", "to"):
            need(edge.get(end) in nodes, f'Edge {number}: "{end}" must be one of the node ids.')
        need(edge["from"] != edge["to"], f"Edge {number} connects a node to itself.")
        need(edge.get("label") is None or isinstance(edge["label"], str), f'Edge {number}: "label" must be text in quotes.')


# ---------------------------------------------------------------- sequence layout

def layout_sequence(spec, compact=None, widest=250):
    """compact is a width in pixels: arrows carry numbers and the labels go in a list under the
    drawing. Without it, each arrow carries its own label and the drawing is as wide as it needs."""
    scene = Scene(spec["title"])
    tall = compact is not None
    scene.compact = tall
    actors, count = spec["actors"], len(spec["actors"])
    stagger = tall and compact < 500 and count > 4     # two rows of heads so the names fit
    if tall:
        spacing = compact / count
        head_w, head_h = min(152, spacing - (8 if compact < 500 else 18)), 46
        if stagger:                                    # heads in the same row sit two steps apart
            head_w = (2 * compact / (count - 1) - 10) / (1 + 2 / (count - 1))
            spacing, head_h = (compact - head_w) / (count - 1), 34
        longest = max((word for actor in actors for word in actor["label"].split()), key=lambda w: text_width(w, 1, True))
        size = max(8.0, min(11.5 if compact < 500 else 13, (head_w - 10) / text_width(longest, 1, True)))
        size = round(size * 2) / 2
    else:
        index = {actor["id"]: n for n, actor in enumerate(actors)}
        needed = 172
        for message in spec["messages"]:
            span = abs(index[message["from"]] - index[message["to"]])
            if span:
                needed = max(needed, (text_width(message["label"], 12) + 30) / span)
        spacing = max(min(needed, widest), 680 / count)
        head_w, head_h, size = min(152, spacing - 24), 48, 14
    first = head_w / 2 if stagger else spacing / 2
    centre = {actor["id"]: first + spacing * index for index, actor in enumerate(actors)}
    head_top = {actor["id"]: (head_h + 8) * (index % 2) if stagger else 0 for index, actor in enumerate(actors)}
    for actor in actors:
        lines = wrap(actor["label"], size, head_w - 10, bold=True)[:2 if stagger else 3]
        scene.box(id=actor["id"], x=centre[actor["id"]] - head_w / 2, y=head_top[actor["id"]], w=head_w, h=head_h, shape="rect",
                  kind=actor.get("kind", "zendesk"), title=lines, sub=[], size=size)
    if stagger:
        head_h = head_h * 2 + 8
    y = head_h + (26 if tall else 34)
    arrows = []
    for number, message in enumerate(spec["messages"], 1):
        x1, x2 = centre[message["from"]], centre[message["to"]]
        reply = bool(message.get("reply"))
        if tall:
            if x1 == x2:
                arrows.append(dict(pts=[(x1, y), (x1 + 22, y), (x1 + 22, y + 14), (x1 + 2, y + 14)], reply=reply))
                scene.badges.append(dict(x=x1 + 22, y=y + 7, n=number))
                y += 14
            else:
                arrows.append(dict(pts=[(x1, y), (x2 + (2 if x2 < x1 else -2), y)], reply=reply))
                scene.badges.append(dict(x=(x1 + x2) / 2, y=y, n=number))
            scene.steps.append(message["label"])
            y += 32
            continue
        if x1 == x2:
            lines = wrap(message["label"], 12, 150)
            arrows.append(dict(pts=[(x1, y), (x1 + 34, y), (x1 + 34, y + 22), (x1 + 2, y + 22)], reply=reply))
            for index, line in enumerate(lines):
                scene.text(x1 + 42, y + 8 + index * 15, line, "start")
            y += max(22, len(lines) * 15) + 26
            continue
        lines = wrap(message["label"], 12, abs(x2 - x1) - 20)
        y += (len(lines) - 1) * 15
        for index, line in enumerate(lines):
            scene.text((x1 + x2) / 2, y - 8 - (len(lines) - 1 - index) * 15, line, "middle")
        arrows.append(dict(pts=[(x1, y), (x2 + (2 if x2 < x1 else -2), y)], reply=reply))
        y += 40
    bottom = y - (14 if tall else 12)
    for actor in actors:
        box = next(b for b in scene.boxes if b["id"] == actor["id"])
        scene.path([(centre[actor["id"]], box["y"] + box["h"]), (centre[actor["id"]], bottom)], dashed=True, head=None,
                   cls="lifeline")
    for arrow in arrows:
        scene.path(arrow["pts"], dashed=arrow["reply"], head="open" if arrow["reply"] else "arrow",
                   cls="edge-reply" if arrow["reply"] else "edge")
    scene.fit()
    return scene


# ---------------------------------------------------------------- graph layout (flowchart, swimlane)

def layout_graph(spec, flow="lr", node_w=164, collapse_lanes=False):
    """flow "lr" runs left to right, "tb" top to bottom. With collapse_lanes a swimlane is drawn
    as a plain flow and each box names its lane, which is what fits on a phone."""
    scene = Scene(spec["title"])
    tall = flow == "tb"
    swim = spec["type"] == "swimlane" and not collapse_lanes
    nodes = {node["id"]: node for node in spec["nodes"]}
    order = list(nodes)
    edges = [dict(edge) for edge in spec["edges"]]
    lane_list = spec.get("lanes", []) if spec["type"] == "swimlane" else []
    lanes = [lane["id"] for lane in lane_list]
    lane_name = {lane["id"]: lane["label"] for lane in lane_list}

    # Every box shows all of its text. Boxes grow together to fit the longest one, and text that
    # would need an unreadably tall box is refused with a plain message instead of being cut off.
    box_text = {}
    for name, node in nodes.items():
        kind = node.get("kind", "step")
        inner = (node_w - 64) if kind == "decision" else (node_w - 18)
        title = wrap(node["label"], 14, inner, bold=True)
        # On a phone a swimlane's box names its lane in place of the detail; a flowchart keeps its detail.
        named = collapse_lanes and spec["type"] == "swimlane"
        detail = lane_name.get(node.get("lane")) if named else node.get("detail")
        sub = wrap(detail, 12, inner) if detail and kind not in ("decision", "start", "end") else []
        most = 4 if kind == "decision" else 7
        need(len(title) + len(sub) <= most,
             f'The text in "{name}" is too long for its box. Shorten the label'
             + (" and the detail" if sub else "") + ", and put the rest in the document text.")
        box_text[name] = (title, sub)
    node_h = max(64, max(14 + (len(title) + len(sub)) * 17 for title, sub in box_text.values()))
    base_gap = 40 if tall else 56
    gap_c = (20 if tall else 30) if swim else (18 if tall else 34)
    len_p, len_c = (node_h, node_w) if tall else (node_w, node_h)

    # 1. Back edges: an edge to a node already on the current path is a loop.
    outs = {name: [e for e in edges if e["from"] == name] for name in order}
    state, back = {}, set()

    def visit(name):
        state[name] = 1
        for edge in outs[name]:
            if state.get(edge["to"]) == 1:
                back.add(id(edge))
            elif edge["to"] not in state:
                visit(edge["to"])
        state[name] = 2

    for name in order:
        if name not in state:
            visit(name)
    forward = [e for e in edges if id(e) not in back]

    # 2. Layers: longest path from the start.
    layer = {name: 0 for name in order}
    for _ in range(len(order) + 1):
        for edge in forward:
            layer[edge["to"]] = max(layer[edge["to"]], layer[edge["from"]] + 1)

    # 3. Position across the flow.
    slot = {}
    if swim:
        for _ in range(len(order) * len(order) + 1):
            taken, moved = {}, False
            for name in sorted(order, key=lambda n: (layer[n], order.index(n))):
                if (layer[name], nodes[name]["lane"]) in taken:
                    layer[name] += 1
                    moved = True
                taken[(layer[name], nodes[name]["lane"])] = name
            for edge in forward:
                if layer[edge["to"]] <= layer[edge["from"]]:
                    layer[edge["to"]] = layer[edge["from"]] + 1
                    moved = True
            if not moved:
                break
        for name in order:
            slot[name] = float(lanes.index(nodes[name]["lane"]))
    else:
        for depth in range(max(layer.values()) + 1):
            members = [name for name in order if layer[name] == depth]
            wants = {}
            for name in members:
                parents = [slot[e["from"]] for e in forward if e["to"] == name and e["from"] in slot]
                wants[name] = sum(parents) / len(parents) if parents else 0.0
            groups = {}
            for name in members:
                groups.setdefault(tuple(sorted(e["from"] for e in forward if e["to"] == name)), []).append(name)
            target = {}
            for group in groups.values():
                for index, name in enumerate(group):
                    target[name] = wants[name] + (index - (len(group) - 1) / 2)
            members.sort(key=lambda n: (target[n], order.index(n)))
            for index, name in enumerate(members):
                slot[name] = target[name] if index == 0 else max(target[name], slot[members[index - 1]] + 1)
            drift = sum(slot[n] - target[n] for n in members) / len(members)
            for name in members:
                slot[name] -= drift
        low = min(slot.values())
        for name in order:
            slot[name] -= low

    # Room between layers grows to fit the labels of the arrows that cross it.
    depth = max(layer.values())
    gaps = [base_gap] * (depth + 1)
    if not tall:
        for edge in forward:
            if edge.get("label") and layer[edge["to"]] == layer[edge["from"]] + 1:
                gaps[layer[edge["from"]]] = max(gaps[layer[edge["from"]]], text_width(edge["label"], 12) + 56)
    head = (40 if tall else 120) if swim else 0     # lane label area before the first step
    start_p = [head]
    for index in range(depth):
        start_p.append(start_p[-1] + len_p + gaps[index])
    cell_c = len_c + gap_c

    def xy(p, c):
        return (c, p) if tall else (p, c)

    # 4. Boxes.
    for name in order:
        node = nodes[name]
        kind = node.get("kind", "step")
        cx, cy = xy(start_p[layer[name]] + len_p / 2, slot[name] * cell_c + cell_c / 2)
        width, height = node_w, node_h + (22 if kind == "decision" else 0)
        title, sub = box_text[name]
        scene.box(id=name, x=cx - width / 2, y=cy - height / 2, w=width, h=height, kind=kind, title=title, sub=sub,
                  size=14, shape="diamond" if kind == "decision" else "pill" if kind in ("start", "end") else "rect")
    boxes = {box["id"]: box for box in scene.boxes}

    def ports(name):
        box = boxes[name]
        cx, cy = box["x"] + box["w"] / 2, box["y"] + box["h"] / 2
        if tall:
            return dict(out=(cx, box["y"] + box["h"]), inn=(cx, box["y"]), plus=(box["x"] + box["w"], cy),
                        minus=(box["x"], cy), c=(cx, cy))
        return dict(out=(box["x"] + box["w"], cy), inn=(box["x"], cy), plus=(cx, box["y"] + box["h"]),
                    minus=(cx, box["y"]), c=(cx, cy))

    def blocked(source, target):
        lo, hi = layer[source], layer[target]
        return any(lo < layer[n] < hi and abs(slot[n] - slot[target]) < 0.75 for n in order if n not in (source, target))

    # 5. Lanes.
    if swim:
        extent = start_p[-1] + len_p + (16 if tall else 20)
        for index, lane in enumerate(lane_list):
            x, y = xy(0, index * cell_c)
            w, h = (cell_c, extent) if tall else (extent, cell_c)
            scene.bands.append(dict(x=x, y=y, w=w, h=h, kind=lane.get("kind", "zendesk"), index=index))
            lines = wrap(lane["label"], 11, (cell_c - 16) if tall else (head - 24), bold=True)[:2]
            for row, line in enumerate(lines):
                if tall:
                    scene.text(x + w / 2, y + 16 + row * 13, line.upper(), "middle", cls="lane-label", size=11, bold=True)
                else:
                    scene.text(x + 12, y + h / 2 - (len(lines) - 1) * 7 + 4 + row * 13, line.upper(), "start",
                               cls="lane-label", size=11, bold=True)

    # 6. Arrows.
    def label_on(a, b, label):
        """Put a label on the run from a to b, near a."""
        if abs(a[1] - b[1]) < 1:                     # horizontal run: just above the line
            if b[0] >= a[0]:
                scene.text(a[0] + 8, a[1] - 6, label, "start")
            else:
                scene.text(a[0] - 8, a[1] - 6, label, "end")
        else:                                        # vertical run: beside the line
            scene.text(a[0] + 7, (a[1] + b[1]) / 2 + 4, label, "start")

    far = max(b["x"] + b["w"] if tall else b["y"] + b["h"] for b in scene.boxes)
    stub, loops = 18, 0
    for name in order:
        source = ports(name)
        decision = nodes[name].get("kind") == "decision"
        for edge in outs[name]:
            target = ports(edge["to"])
            label = edge.get("label")
            if id(edge) in back:
                loops += 1
                channel = far + 12 + loops * 16
                if tall:
                    pts = [source["plus"], (channel, source["plus"][1]), (channel, target["plus"][1]), target["plus"]]
                else:
                    pts = [source["plus"], (source["plus"][0], channel), (target["plus"][0], channel), target["plus"]]
                scene.path(pts, start=name, end=edge["to"])
                if label:
                    if tall:
                        scene.text(pts[1][0] + 15, (pts[1][1] + pts[2][1]) / 2, label, "middle", upright=True)
                    else:
                        scene.text((pts[1][0] + pts[2][0]) / 2, pts[1][1] - 6, label, "middle")
                continue
            delta = (target["c"][0] - source["c"][0]) if tall else (target["c"][1] - source["c"][1])
            clear = not blocked(name, edge["to"])
            if abs(delta) < 1 and clear:
                pts = [source["out"], target["inn"]]
                if label:
                    middle = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
                    if tall:
                        scene.text(middle[0] + 7, middle[1] + 4, label, "start")
                    else:
                        scene.text(middle[0], middle[1] - 6, label, "middle")
            elif decision and clear and abs(delta) > cell_c * 0.9:
                start = source["plus"] if delta > 0 else source["minus"]
                corner = (target["inn"][0], start[1]) if tall else (start[0], target["inn"][1])
                pts = [start, corner, target["inn"]]
                if label:                              # on the horizontal run, at the corner
                    corner = pts[1]
                    if tall:
                        right = corner[0] > pts[0][0]
                        run = abs(corner[0] - pts[0][0]) - 14
                        if text_width(label, 12) <= run:
                            scene.text(corner[0] + (-8 if right else 8), corner[1] - 6, label, "end" if right else "start")
                        else:                          # too long for the run: start at the diamond's tip, not over it
                            scene.text(pts[0][0] + (6 if right else -6), corner[1] - 6, label, "start" if right else "end")
                    else:
                        scene.text(corner[0] + 8, corner[1] - 6, label, "start")
            else:
                if tall:
                    mid = source["out"][1] + stub
                    pts = [source["out"], (source["out"][0], mid), (target["inn"][0], mid), target["inn"]]
                    if not clear:
                        side, last = target["c"][0] + cell_c / 2, target["inn"][1] - stub
                        pts = [source["out"], (source["out"][0], mid), (side, mid), (side, last),
                               (target["inn"][0], last), target["inn"]]
                else:
                    mid = source["out"][0] + stub
                    pts = [source["out"], (mid, source["out"][1]), (mid, target["inn"][1]), target["inn"]]
                    if not clear:
                        side, last = target["c"][1] + cell_c / 2, target["inn"][0] - stub
                        pts = [source["out"], (mid, source["out"][1]), (mid, side), (last, side),
                               (last, target["inn"][1]), target["inn"]]
                if label and tall:                     # beyond the corner above the child, clear of the trunk
                    corner = pts[-2]
                    right = corner[0] >= pts[-3][0]
                    scene.text(corner[0] + (8 if right else -8), corner[1] - 6, label, "start" if right else "end")
                elif label:
                    label_on(pts[-2], pts[-1], label)
            scene.path(pts, start=name, end=edge["to"])
    scene.fit()
    return scene


def layout(spec, mode="canvas"):
    """canvas: for Excalidraw, no width limit. doc: fits a 680px text column. phone: fits 340px."""
    if spec["type"] == "sequence":
        if mode == "phone":
            return layout_sequence(spec, compact=340)
        if mode == "canvas":
            return layout_sequence(spec)
        scene = layout_sequence(spec, widest=180)
        return scene if scene.w <= 760 else layout_sequence(spec, compact=700)
    if mode == "phone":
        scene = layout_graph(spec, "tb", node_w=138)
        return layout_graph(spec, "tb", node_w=138, collapse_lanes=True) if scene.w > 360 else scene
    across = layout_graph(spec, "lr")
    if mode == "canvas" or across.w <= 720:
        return across
    return layout_graph(spec, "tb")


# ---------------------------------------------------------------- SVG

STYLE = {
    "step": ("node", COCONUT, LICORICE), "zendesk": ("node", COCONUT, LICORICE),
    "customer": ("node node-customer", COCONUT, None), "person": ("node node-person", SESAME, LICORICE),
    "external": ("node node-external", SESAME, INK3), "decision": ("node node-decision", COCONUT, LICORICE),
    "start": ("node node-terminal", SESAME, LICORICE), "end": ("node node-terminal", SESAME, LICORICE),
    "outcome": ("node node-outcome", MATCHA, LICORICE), "handoff": ("node node-handoff", PINEAPPLE, LICORICE),
}
LEGEND = {"zendesk": "Zendesk", "step": "Zendesk step", "customer": "{customer} system", "person": "Person",
          "external": "Other system", "outcome": "Resolved", "handoff": "Handed to a person", "decision": "Decision"}


def esc(text):
    return html.escape(str(text), quote=True)


def svg(scene, variant, accent, standalone=False):
    uid = ("s" if standalone else variant[0]) + "-" + hashlib.sha1(scene.title.encode("utf-8")).hexdigest()[:6]
    out = [f'<svg class="diagram-{variant} gen" xmlns="http://www.w3.org/2000/svg" width="{scene.w}" height="{scene.h}" '
           f'viewBox="0 0 {scene.w} {scene.h}" '
           f'role="img" aria-label="{esc(scene.title)}" data-generated="diagram.py">']
    out.append(f'<defs><marker id="ah-{uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
               f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{LICORICE}"/></marker>'
               f'<marker id="oh-{uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
               f'orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9" fill="none" stroke="{LICORICE}" '
               f'stroke-width="1.5"/></marker></defs>')
    if standalone:
        out.append("<style>"
                   f"text{{font-family:'Vanilla Sans','Helvetica Neue',Helvetica,Arial,sans-serif;font-size:14px;font-weight:600;fill:{LICORICE}}}"
                   f".sub{{font-size:12px;font-weight:400;fill:{INK2}}}.edge-label{{font-size:12px;font-weight:500;paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}}"
                   f".lane-label{{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;fill:{INK3}}}"
                   f".node rect,.node polygon{{fill:{COCONUT};stroke:{LICORICE};stroke-width:1.5}}"
                   f".node-customer rect{{stroke:{accent};stroke-width:3}}.node .ring{{fill:none;stroke:{RULE};stroke-width:1}}.node-outcome rect{{fill:{MATCHA}}}.node-handoff rect{{fill:{PINEAPPLE}}}"
                   f".node-person rect,.node-terminal rect,.node-external rect{{fill:{SESAME}}}.node-external rect{{stroke:{INK3};stroke-dasharray:5 4}}"
                   f".edge,.edge-reply{{fill:none;stroke:{LICORICE};stroke-width:1.5}}.edge-reply{{stroke-dasharray:6 4}}"
                   f".lifeline{{fill:none;stroke:{RULE};stroke-width:1.5;stroke-dasharray:4 5}}"
                   f".lane{{fill:{SESAME};stroke:{RULE};stroke-width:1}}.lane-alt{{fill:{COCONUT}}}.lane-customer{{stroke:{accent}}}"
                   f".num circle{{fill:{LICORICE}}}.num text{{fill:#fff;font-size:10px;font-weight:700}}"
                   "</style>")
        out.append(f'<rect width="{scene.w}" height="{scene.h}" fill="{COCONUT}"/>')
    for band in scene.bands:
        cls = "lane" + (" lane-alt" if band["index"] % 2 else "") + (" lane-customer" if band["kind"] == "customer" else "")
        out.append(f'<rect class="{cls}" x="{band["x"]:.1f}" y="{band["y"]:.1f}" width="{band["w"]:.1f}" height="{band["h"]:.1f}"/>')
    for path in scene.paths:
        if path["cls"] != "lifeline":
            continue
        (x1, y1), (x2, y2) = path["pts"]
        out.append(f'<path class="lifeline" d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"/>')
    for path in scene.paths:
        if path["cls"] == "lifeline":
            continue
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in path["pts"])
        marker = f' marker-end="url(#{"oh" if path["head"] == "open" else "ah"}-{uid})"' if path["head"] else ""
        out.append(f'<path class="{path["cls"]}" d="{d}"{marker}/>')
    for text in scene.texts:
        turn = f' transform="rotate(-90 {text["x"]:.1f} {text["y"]:.1f})"' if text["upright"] else ""
        out.append(f'<text class="{text["cls"]}" x="{text["x"]:.1f}" y="{text["y"]:.1f}" text-anchor="{text["anchor"]}"{turn}>{esc(text["text"])}</text>')
    for box in scene.boxes:
        cls = STYLE[box["kind"]][0]
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        if box["shape"] == "diamond":
            shape = f'<polygon points="{x + w / 2:.1f},{y:.1f} {x + w:.1f},{y + h / 2:.1f} {x + w / 2:.1f},{y + h:.1f} {x:.1f},{y + h / 2:.1f}"/>'
        else:
            radius = h / 2 if box["shape"] == "pill" else 10
            shape = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius:.0f}"/>'
            if box["kind"] == "customer":
                shape += (f'<rect class="ring" x="{x - 2.5:.1f}" y="{y - 2.5:.1f}" width="{w + 5:.1f}" '
                          f'height="{h + 5:.1f}" rx="{radius + 2:.0f}"/>')
        size = box.get("size", 14)
        lines = [(line, "") for line in box["title"]] + [(line, ' class="sub"') for line in box["sub"]]
        step = size + 3
        top = y + h / 2 - (len(lines) - 1) * step / 2 + size * 0.36
        small = ' font-size="%s"' % size if size != 14 else ""
        words = "".join('<text%s%s x="%.1f" y="%.1f" text-anchor="middle">%s</text>'
                        % (cls_, "" if cls_ else small, x + w / 2, top + i * step, esc(line))
                        for i, (line, cls_) in enumerate(lines))
        out.append(f'<g class="{cls}">{shape}{words}</g>')
    for badge in scene.badges:
        out.append(f'<g class="num"><circle cx="{badge["x"]:.1f}" cy="{badge["y"]:.1f}" r="9"/>'
                   f'<text x="{badge["x"]:.1f}" y="{badge["y"] + 3.5:.1f}" text-anchor="middle">{badge["n"]}</text></g>')
    out.append("</svg>")
    return "".join(out)


def fragment(spec, wide, tall, accent):
    customer = spec.get("customer") or "Customer"
    kinds = [k for k in wide.kinds if k in LEGEND and k != "decision"]
    swatch = {"customer": " swatch-customer", "outcome": " swatch-outcome", "handoff": " swatch-handoff"}
    legend = "".join(f'<li><span class="swatch{swatch.get(k, "")}"></span>{esc(LEGEND[k].format(customer=customer))}</li>' for k in kinds)
    steps = ""
    if tall.steps:
        cls = "diagram-steps diagram-steps-all" if wide.compact else "diagram-steps"
        steps = f'<ol class="{cls}">' + "".join(f"<li>{esc(s)}</li>" for s in tall.steps) + "</ol>"
    return ("<!-- Generated by visualize-architecture. Paste this whole block inside <div class=\"diagram\">. -->\n"
            + svg(wide, "wide", accent) + "\n" + svg(tall, "tall", accent) + "\n" + steps
            + (f'\n<ul class="legend">{legend}</ul>' if legend else "") + "\n")


# ---------------------------------------------------------------- Excalidraw

def excalidraw(spec, scene, accent):
    elements, bound = [], {}
    stamp = 1

    def base(ident, kind, x, y, w, h, **extra):
        element = dict(id=ident, type=kind, x=round(x, 1), y=round(y, 1), width=round(w, 1), height=round(h, 1), angle=0,
                       strokeColor=LICORICE, backgroundColor="transparent", fillStyle="solid", strokeWidth=2,
                       strokeStyle="solid", roughness=1, opacity=100, groupIds=[], frameId=None, roundness=None,
                       seed=seed(ident, "seed"), version=1, versionNonce=seed(ident, "nonce"), isDeleted=False,
                       boundElements=None, updated=stamp, link=None, locked=False)
        element.update(extra)
        return element

    def words(ident, x, y, text, size, align="left", container=None, color=LICORICE, w=None):
        lines = text.split("\n")
        width = w or max(text_width(line, size) for line in lines) + 4
        return base(ident, "text", x, y, width, len(lines) * size * 1.25, strokeColor=color, strokeWidth=1, text=text,
                    fontSize=size, fontFamily=2, textAlign=align, verticalAlign="middle" if container else "top",
                    containerId=container, originalText=text, autoResize=True, lineHeight=1.25)

    top = 56
    elements.append(words("title", 0, 0, spec["title"], 24))
    for band in scene.bands:
        elements.append(base(f"lane-{band['index']}", "rectangle", band["x"], band["y"] + top, band["w"], band["h"],
                             strokeColor=accent if band["kind"] == "customer" else RULE, strokeWidth=1,
                             backgroundColor=COCONUT if band["index"] % 2 else SESAME, roughness=0))
    for index, path in enumerate(scene.paths):
        (x0, y0) = path["pts"][0]
        points = [[round(x - x0, 1), round(y - y0, 1)] for x, y in path["pts"]]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        ident = f"line-{index}"
        lifeline = path["cls"] == "lifeline"
        element = base(ident, "line" if lifeline else "arrow", x0, y0 + top, max(xs) - min(xs), max(ys) - min(ys),
                       strokeColor=RULE if lifeline else LICORICE, strokeWidth=1 if lifeline else 2,
                       strokeStyle="dashed" if path["dashed"] else "solid", roughness=0 if lifeline else 1,
                       points=points, lastCommittedPoint=None, startBinding=None, endBinding=None,
                       startArrowhead=None, endArrowhead=None if lifeline else "arrow")
        if not lifeline:
            element["elbowed"] = False
            for end, key in (("start", "startBinding"), ("end", "endBinding")):
                if path[end]:
                    element[key] = dict(elementId="box-" + path[end], focus=0, gap=2)
                    bound.setdefault(path[end], []).append(dict(type="arrow", id=ident))
        elements.append(element)
    for box in scene.boxes:
        fill, stroke = STYLE[box["kind"]][1], STYLE[box["kind"]][2] or accent
        kind = "diamond" if box["shape"] == "diamond" else "ellipse" if box["shape"] == "pill" else "rectangle"
        box_id, text_id = "box-" + box["id"], "boxtext-" + box["id"]
        links = [dict(type="text", id=text_id)] + bound.get(box["id"], [])
        elements.append(base(box_id, kind, box["x"], box["y"] + top, box["w"], box["h"], strokeColor=stroke,
                             backgroundColor=fill, strokeWidth=4 if box["kind"] == "customer" else 2,
                             strokeStyle="dashed" if box["kind"] == "external" else "solid",
                             roundness=dict(type=3) if kind == "rectangle" else dict(type=2), boundElements=links))
        text = "\n".join(box["title"] + box["sub"])
        size = 14 if box.get("size", 14) >= 14 else 12
        tall_text = len(text.split("\n")) * size * 1.25
        elements.append(words(text_id, box["x"] + 8, box["y"] + top + (box["h"] - tall_text) / 2, text, size, "center",
                              box_id, w=box["w"] - 16))
    for index, text in enumerate(scene.texts):
        width = text_width(text["text"], 12) + 4
        x = text["x"] - (width if text["anchor"] == "end" else width / 2 if text["anchor"] == "middle" else 0)
        lane = text["cls"] == "lane-label"
        elements.append(words(f"label-{index}", x, text["y"] + top - 13, text["text"], 12,
                              color=INK3 if lane else INK2))
    return dict(type="excalidraw", version=2, source="ta-skills visualize-architecture", elements=elements,
                appState=dict(viewBackgroundColor="#ffffff", gridSize=None), files={})


VIEWER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' https://esm.sh; style-src 'unsafe-inline' https://esm.sh; font-src https://esm.sh data:; img-src data: blob:; connect-src https://esm.sh; worker-src blob:">
<title>__TITLE__</title>
<link rel="stylesheet" href="https://esm.sh/@excalidraw/excalidraw@__V__/dist/prod/index.css">
<script>window.EXCALIDRAW_ASSET_PATH = "https://esm.sh/@excalidraw/excalidraw@__V__/dist/prod/";</script>
<script type="importmap">{"imports":{"react":"https://esm.sh/react@19.0.0","react/jsx-runtime":"https://esm.sh/react@19.0.0/jsx-runtime","react-dom":"https://esm.sh/react-dom@19.0.0","react-dom/client":"https://esm.sh/react-dom@19.0.0/client"}}</script>
<style>
html,body{height:100%;margin:0;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;color:#11110D}
#app{height:100%}
#fallback{max-width:960px;margin:0 auto;padding:32px 24px}
#fallback h1{font-size:1.3rem;margin:0 0 6px}#fallback p{margin:0 0 18px;color:#4A4A44;line-height:1.5}
#fallback svg{max-width:100%;height:auto;border:1px solid #E2E2DC;border-radius:10px}
#note{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:10;background:#11110D;color:#fff;font-size:12.5px;padding:7px 12px;border-radius:8px;opacity:.92;pointer-events:none}
.loaded #fallback{display:none}
</style></head>
<body>
<div id="app"></div>
<div id="fallback">
<h1>__TITLE__</h1>
<p id="status">Loading the Excalidraw editor. If it does not appear, the network is blocking it: open excalidraw.com and drag in the file <b>__FILE__</b> from the same folder as this page. This picture shows the same diagram.</p>
__SVG__
</div>
<div id="note" hidden>Edits stay in this tab. To keep them, use the menu at top left, then "Save to..." and choose __FILE__.</div>
<script type="application/json" id="scene">__SCENE__</script>
<script type="module">
import React from "https://esm.sh/react@19.0.0";
import { createRoot } from "https://esm.sh/react-dom@19.0.0/client";
import * as X from "https://esm.sh/@excalidraw/excalidraw@__V__/dist/prod/index.js?external=react,react-dom";
const scene = JSON.parse(document.getElementById("scene").textContent);
const elements = X.restoreElements(scene.elements, null, { refreshDimensions: true, repairBindings: true });
createRoot(document.getElementById("app")).render(React.createElement(X.Excalidraw, {
  name: __NAME__,
  initialData: { elements, appState: { viewBackgroundColor: "#ffffff" }, scrollToContent: true },
}));
document.body.classList.add("loaded");
const note = document.getElementById("note");
note.hidden = false;
setTimeout(() => { note.hidden = true; }, 9000);
</script>
</body></html>
"""


def viewer(spec, scene_json, picture, name):
    page = VIEWER.replace("__V__", EXCALIDRAW_VERSION).replace("__TITLE__", esc(spec["title"]))
    page = page.replace("__FILE__", esc(name + ".excalidraw")).replace("__NAME__", json.dumps(name))
    page = page.replace("__SVG__", picture)
    return page.replace("__SCENE__", json.dumps(scene_json).replace("</", "<\\/"))


# ---------------------------------------------------------------- command line

def build(spec):
    validate(spec)
    accent = spec.get("customer_color") or DEFAULT_ACCENT
    canvas, doc, phone = layout(spec, "canvas"), layout(spec, "doc"), layout(spec, "phone")
    scene_json = excalidraw(spec, canvas, accent)
    picture = svg(canvas, "wide", accent, standalone=True)
    name = slug(spec["name"] if isinstance(spec.get("name"), str) and spec["name"].strip() else spec["title"])
    return dict(name=name, excalidraw=scene_json, svg=picture, html=viewer(spec, scene_json, picture, name),
                fragment=fragment(spec, doc, phone, accent), size=(doc.w, doc.h))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("spec", type=Path, help="JSON file that describes the diagram")
    parser.add_argument("--out", type=Path, help="folder to write into (default: the spec's folder)")
    parser.add_argument("--open", action="store_true", help="open the editor page in the default browser")
    parser.add_argument("--fragment", action="store_true", help="also write the block for the design document page")
    parser.add_argument("--overwrite", action="store_true", help="replace existing outputs, including manual edits")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        result = build(spec)
    except (OSError, ValueError) as error:
        print(f"Could not read the spec: {error}", file=sys.stderr)
        return 2
    except SpecError as error:
        print(f"The spec needs a fix: {error}", file=sys.stderr)
        return 2
    folder = args.out or args.spec.parent
    folder.mkdir(parents=True, exist_ok=True)
    name = result["name"]
    outputs = {".excalidraw": json.dumps(result["excalidraw"], indent=1),
               ".html": result["html"], ".svg": result["svg"]}
    if args.fragment:
        outputs[".fragment.html"] = result["fragment"]
    paths = {suffix: folder / (name + suffix) for suffix in outputs}
    for path in paths.values():
        if path.is_symlink() or (path.exists() and not path.is_file()):
            print(f"Cannot replace {path.name}. Choose another --out folder.", file=sys.stderr)
            return 2
        if path.exists() and not args.overwrite:
            print(f"{path.name} already exists. Use a new --out folder or --overwrite to replace the set.",
                  file=sys.stderr)
            return 2
    for suffix, path in paths.items():
        with path.open("w" if args.overwrite else "x", encoding="utf-8") as stream:
            stream.write(outputs[suffix])
    written = {suffix: str(path.resolve()) for suffix, path in paths.items()}
    print(json.dumps(dict(status="written", files=written, size=dict(width=result["size"][0], height=result["size"][1])), indent=1))
    if result["size"][0] > 820:
        print("Note: this diagram is wider than a document column and will look small there. "
              "Consider fewer boxes or two diagrams.", file=sys.stderr)
    if args.open and not webbrowser.open(Path(written[".html"]).as_uri()):
        print("Browser did not open. Open the saved HTML file manually.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
