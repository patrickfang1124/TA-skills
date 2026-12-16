"""Check the diagram layout script on one example of each diagram type.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import copy
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/ta-skills/skills/visualize-architecture/scripts"))
sys.path.insert(0, str(ROOT / "plugins/ta-skills/skills/design-doc/scripts"))
import check_page  # noqa: E402
import diagram  # noqa: E402

SPECS = {name: json.loads((ROOT / f"tests/fixtures/diagram-{name}.json").read_text(encoding="utf-8"))
         for name in ("sequence", "flowchart", "swimlane")}


def overlaps(a, b):
    return (a["x"] < b["x"] + b["w"] - 1 and b["x"] < a["x"] + a["w"] - 1
            and a["y"] < b["y"] + b["h"] - 1 and b["y"] < a["y"] + a["h"] - 1)


class Diagram(unittest.TestCase):
    def test_existing_drawing_and_companions_survive_regeneration(self):
        spec = ROOT / "tests/fixtures/diagram-sequence.json"
        with tempfile.TemporaryDirectory() as folder:
            args = [str(spec), "--out", folder, "--fragment"]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(diagram.main(args), 0)
                files = list(Path(folder).iterdir())
                self.assertEqual(len(files), 4)
                for f in files:
                    f.write_text("manual edit", encoding="utf-8")
                self.assertNotEqual(diagram.main(args), 0)
                self.assertTrue(all(f.read_text() == "manual edit" for f in files))
                self.assertEqual(diagram.main(args + ["--overwrite"]), 0)
                self.assertTrue(all(f.read_text() != "manual edit" for f in files))

    def test_conflict_on_last_output_writes_no_other_files(self):
        spec = ROOT / "tests/fixtures/diagram-sequence.json"
        with tempfile.TemporaryDirectory() as folder:
            existing = Path(folder) / (diagram.build(SPECS["sequence"])["name"] + ".fragment.html")
            existing.write_text("edited", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(diagram.main([str(spec), "--out", folder, "--fragment"]), 0)
            self.assertEqual(list(Path(folder).iterdir()), [existing])
            self.assertEqual(existing.read_text(), "edited")

    def test_no_two_boxes_overlap_in_any_layout(self):
        for name, spec in SPECS.items():
            for mode in ("canvas", "doc", "phone"):
                scene = diagram.layout(spec, mode)
                boxes = scene.boxes
                for i, first in enumerate(boxes):
                    self.assertGreaterEqual(first["x"], 0, (name, mode))
                    self.assertLessEqual(first["x"] + first["w"], scene.w, (name, mode))
                    for second in boxes[i + 1:]:
                        self.assertFalse(overlaps(first, second), (name, mode, first["id"], second["id"]))

    def test_document_and_phone_layouts_fit_their_columns(self):
        for name, spec in SPECS.items():
            self.assertLessEqual(diagram.layout(spec, "doc").w, 760, name)
            self.assertLessEqual(diagram.layout(spec, "phone").w, 370, name)

    def test_excalidraw_file_is_well_formed(self):
        for name, spec in SPECS.items():
            scene = diagram.build(spec)["excalidraw"]
            self.assertEqual((scene["type"], scene["version"]), ("excalidraw", 2))
            ids = [element["id"] for element in scene["elements"]]
            self.assertEqual(len(ids), len(set(ids)), name)
            for element in scene["elements"]:
                if element["type"] == "text" and element["containerId"]:
                    self.assertIn(element["containerId"], ids)
                for key in ("startBinding", "endBinding"):
                    if element.get(key):
                        self.assertIn(element[key]["elementId"], ids)
                for link in element.get("boundElements") or []:
                    self.assertIn(link["id"], ids)

    def test_every_label_from_the_spec_reaches_the_drawing(self):
        spec = SPECS["sequence"]
        picture = diagram.build(spec)["svg"]
        flat = re.sub(r"<[^>]+>", " ", picture)
        for actor in spec["actors"]:
            for word in actor["label"].split():
                self.assertIn(word, flat)
        self.assertIn("Routes the conversation", flat)

    def test_fragment_drops_into_the_design_document_template(self):
        template = (ROOT / "plugins/ta-skills/skills/design-doc/assets/tdd-template.html").read_text(encoding="utf-8")
        page = re.sub(r"<!--.*?-->", "", template, flags=re.S)
        page = page.replace('class="count">{{COUNT}}<', 'class="count">1<')
        page = re.sub(r"\{\{[^}]*\}\}", "x", page)
        start, end = page.index('<div class="diagram">') + len('<div class="diagram">'), page.index("</figure>")
        closing = page.rindex("</div>", start, end)
        for name, spec in SPECS.items():
            block = re.sub(r"<!--.*?-->", "", diagram.build(spec)["fragment"], flags=re.S)
            self.assertEqual(check_page.check(page[:start] + block + page[closing:]), [], name)

    def test_a_wrong_spec_gets_a_plain_explanation(self):
        broken = copy.deepcopy(SPECS["sequence"])
        broken["messages"][0]["to"] = "nobody"
        with self.assertRaisesRegex(diagram.SpecError, 'Message 1: "to" must be one of the actor ids'):
            diagram.build(broken)
        broken = copy.deepcopy(SPECS["swimlane"])
        del broken["nodes"][0]["lane"]
        with self.assertRaisesRegex(diagram.SpecError, "lane"):
            diagram.build(broken)
        with self.assertRaisesRegex(diagram.SpecError, "type"):
            diagram.build({"type": "mindmap", "title": "x"})

    def test_a_node_named_like_an_internal_element_keeps_ids_unique(self):
        spec = copy.deepcopy(SPECS["flowchart"])
        first = spec["nodes"][0]["id"]
        spec["nodes"][0]["id"] = "title"
        for edge in spec["edges"]:
            for end in ("from", "to"):
                if edge[end] == first:
                    edge[end] = "title"
        ids = [element["id"] for element in diagram.build(spec)["excalidraw"]["elements"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_a_long_endpoint_is_broken_to_fit_its_box(self):
        spec = copy.deepcopy(SPECS["flowchart"])
        endpoint = "POST /api/v2/customers/{customer_id}/orders/refund-eligibility"
        spec["nodes"][1]["detail"] = endpoint
        spec["nodes"][2]["label"] = "https://example.com/a/long/path/that/does/not/break"
        for mode in ("canvas", "doc", "phone"):
            scene = diagram.layout(spec, mode)
            shown = {box["id"]: "".join(box["title"] + box["sub"]) for box in scene.boxes}
            # Nothing is dropped: the whole endpoint is still in the box.
            self.assertIn(endpoint.replace(" ", ""), shown[spec["nodes"][1]["id"]].replace(" ", ""), mode)
            for i, box in enumerate(scene.boxes):
                lines = len(box["title"]) + len(box["sub"])
                self.assertLessEqual(14 + lines * 17, box["h"], (mode, box["id"]))
                for line in box["title"]:
                    self.assertLessEqual(diagram.text_width(line, box.get("size", 14), True), box["w"], (mode, line))
                for line in box["sub"]:
                    self.assertLessEqual(diagram.text_width(line, 11), box["w"], (mode, line))
                for other in scene.boxes[i + 1:]:
                    self.assertFalse(overlaps(box, other), (mode, box["id"], other["id"]))

    def test_text_far_too_long_for_a_box_is_refused_not_cut_off(self):
        spec = copy.deepcopy(SPECS["flowchart"])
        spec["nodes"][1]["label"] = "word " * 60
        with self.assertRaisesRegex(diagram.SpecError, "too long for its box"):
            diagram.build(spec)

    def test_titles_without_ascii_letters_get_different_file_names(self):
        self.assertNotEqual(diagram.slug("注文状況"), diagram.slug("返金フロー"))
        self.assertEqual(diagram.slug("Order status lookup"), "order-status-lookup")

    def test_malformed_items_get_a_plain_explanation(self):
        broken = copy.deepcopy(SPECS["flowchart"])
        broken["edges"] = ["a->b"]
        with self.assertRaisesRegex(diagram.SpecError, "Edge 1 must be an object"):
            diagram.build(broken)
        broken = copy.deepcopy(SPECS["flowchart"])
        broken["edges"][0]["label"] = 5
        with self.assertRaisesRegex(diagram.SpecError, '"label" must be text'):
            diagram.build(broken)
        broken = copy.deepcopy(SPECS["sequence"])
        broken["messages"][0] = ["not", "an", "object"]
        with self.assertRaisesRegex(diagram.SpecError, "Message 1 must be an object"):
            diagram.build(broken)

    def test_a_long_branch_label_does_not_sit_on_the_decision(self):
        spec = {"type": "flowchart", "title": "Lookup", "nodes": [
            {"id": "ask", "label": "Customer asks", "kind": "start"},
            {"id": "result", "label": "Lookup result?", "kind": "decision"},
            {"id": "yes", "label": "Answer status", "kind": "outcome"},
            {"id": "again", "label": "Ask again"},
            {"id": "human", "label": "Human agent", "kind": "handoff"}],
            "edges": [{"from": "ask", "to": "result"}, {"from": "result", "to": "yes", "label": "Match"},
                      {"from": "result", "to": "again", "label": "Wrong email"},
                      {"from": "result", "to": "human", "label": "Unknown order or an API error"}]}
        for mode in ("canvas", "doc", "phone"):
            scene = diagram.layout(spec, mode)
            for text in scene.texts:
                width = diagram.text_width(text["text"], text.get("size", 12))
                left = text["x"] - (width if text["anchor"] == "end" else width / 2 if text["anchor"] == "middle" else 0)
                self.assertGreaterEqual(left, 0, (mode, text["text"]))
                self.assertLessEqual(left + width, scene.w, (mode, text["text"]))
                for box in scene.boxes:
                    covered = (left < box["x"] + box["w"] - 1 and box["x"] < left + width - 1
                               and text["y"] - 10 < box["y"] + box["h"] and box["y"] < text["y"])
                    self.assertFalse(covered, (mode, text["text"], box["id"]))

    def test_two_diagrams_can_share_a_page(self):
        first = set(re.findall(r'id="([^"]+)"', diagram.build(SPECS["flowchart"])["fragment"]))
        second = set(re.findall(r'id="([^"]+)"', diagram.build(SPECS["sequence"])["fragment"]))
        self.assertEqual(first & second, set())

    def test_editor_page_may_only_reach_the_excalidraw_cdn(self):
        page = diagram.build(SPECS["sequence"])["html"]
        policy = re.search(r'Content-Security-Policy" content="([^"]+)"', page).group(1)
        self.assertIn("default-src 'none'", policy)
        self.assertEqual(set(re.findall(r"https://[^\s;]+", policy)), {"https://esm.sh"})

    def test_same_spec_gives_the_same_files(self):
        first, second = diagram.build(SPECS["flowchart"]), diagram.build(SPECS["flowchart"])
        self.assertEqual(first["excalidraw"], second["excalidraw"])
        self.assertEqual(first["fragment"], second["fragment"])


if __name__ == "__main__":
    unittest.main()
