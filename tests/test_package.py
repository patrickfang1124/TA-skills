"""Check that the marketplace, plugin manifest and skills are consistent.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))


class Package(unittest.TestCase):
    def test_each_marketplace_entry_points_at_a_matching_plugin(self):
        self.assertTrue(MARKETPLACE["plugins"])
        for entry in MARKETPLACE["plugins"]:
            plugin = ROOT / entry["source"]["path"]
            manifest = json.loads((plugin / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], entry["name"])
            self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
            self.assertTrue((plugin / manifest["skills"]).is_dir())

    def test_each_skill_has_a_name_matching_its_folder_and_a_description(self):
        skills = sorted((ROOT / "plugins").glob("*/skills/*/SKILL.md"))
        self.assertTrue(skills)
        for path in skills:
            front = path.read_text(encoding="utf-8").split("---")[1]
            name = re.search(r"^name:\s*(\S+)", front, re.M).group(1)
            self.assertEqual(name, path.parent.name, path)
            self.assertRegex(front, r"(?m)^description:", path)

    def test_each_skill_reads_the_users_personal_adjustments(self):
        for path in sorted((ROOT / "plugins").glob("*/skills/*/SKILL.md")):
            name = path.parent.name
            self.assertIn(f"`~/.ta-skills/{name}.md`", path.read_text(encoding="utf-8"), name)

    def test_setup_skills_run_only_when_called_by_name(self):
        skill = ROOT / "plugins/ta-skills/skills/install-multi-model"
        self.assertIn("allow_implicit_invocation: false", (skill / "agents/openai.yaml").read_text(encoding="utf-8"))
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        # Exact versions only, and a look before anything changes.
        self.assertIn("bun@1.4.2", text)
        self.assertIn("@bitkyc08/opencodex@2.50.0", text)
        self.assertLess(text.index("## 2. Show the plan and wait for a yes"), text.index("## 3. Install the two packages"))
        # It must not write into a setup that is already there.
        self.assertIn("already exists", text[:text.index("## 2. Show the plan and wait for a yes")])

    def test_shared_pieces_are_identical_in_every_skill_that_keeps_a_copy(self):
        # Each skill keeps its own copy, because a skill may not be able to read
        # another skill's folder. Change every copy together.
        skills = ROOT / "plugins/ta-skills/skills"
        for shared in ("references/plain-writing.md", "references/customer-data.md",
                       "references/active-accounts.md", "scripts/search_local_chats.py"):
            copies = sorted(skills.glob("*/" + shared))
            self.assertGreaterEqual(len(copies), 2, shared)
            first = copies[0].read_bytes()
            for copy in copies[1:]:
                self.assertEqual(copy.read_bytes(), first, f"{copy} differs from {copies[0]}")

    def test_skills_that_handle_customer_files_keep_them_out_of_the_preferences_folder(self):
        skills = ROOT / "plugins/ta-skills/skills"
        for name in ("technical-discovery", "design-doc", "customer-brief", "billable-hours",
                     "stakeholders", "visualize-architecture", "api-audit"):
            text = (skills / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("references/customer-data.md", text, name)
            self.assertTrue((skills / name / "references/customer-data.md").is_file(), name)
        rule = (skills / "technical-discovery/references/customer-data.md").read_text(encoding="utf-8")
        self.assertIn("Never write customer details to `~/.ta-skills/`", rule)

    def test_api_audit_replaces_the_standalone_conversation_skill(self):
        skills = ROOT / "plugins/ta-skills/skills"
        self.assertFalse((skills / "aiaa-log-troubleshooter").exists())
        audit = skills / "api-audit"
        entry = (audit / "SKILL.md").read_text()
        self.assertIn("references/conversation.md", entry)
        self.assertIn("references/incidents.md", entry)
        for path in audit.rglob("*.md"):
            for target in re.findall(r"\]\(([^)#]+)", path.read_text()):
                if not target.startswith("https://"):
                    self.assertTrue((path.parent / target).is_file(), (path, target))

    def test_api_audit_bundles_only_public_documentation_links(self):
        audit = ROOT / "plugins/ta-skills/skills/api-audit"
        for path in audit.rglob("*"):
            if path.suffix in (".md", ".py", ".yaml"):
                for host in re.findall(r"https?://([^/\s]+)", path.read_text()):
                    self.assertEqual(host, "developer.zendesk.com", path)

    def test_billable_hours_keeps_its_rollout_gate(self):
        # Delete this test on purpose, in the same change that removes the gate after the Certinia check.
        text = (ROOT / "plugins/ta-skills/skills/billable-hours/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Rollout gate", text)
        self.assertIn("Do not start a run log", text)

    def test_no_skill_lets_customer_details_into_the_preference_file(self):
        for path in sorted((ROOT / "plugins").glob("*/skills/*/SKILL.md")):
            self.assertIn("Never write a customer's name", path.read_text(encoding="utf-8"), path.parent.name)

    def test_bro_runs_only_when_called(self):
        settings = (ROOT / "plugins/ta-skills/skills/bro/agents/openai.yaml").read_text(encoding="utf-8")
        self.assertRegex(settings, r"(?m)^policy:\n\s+allow_implicit_invocation: false\s*$")

    def test_bundled_skills_name_each_other_in_plain_words(self):
        for path in sorted((ROOT / "plugins").glob("*/skills/*/SKILL.md")):
            if path.parent.name == "council":
                continue  # the portable council package is kept as published
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(?<![\w$])\$[a-z][a-z-]+\b", text), path)

    def test_no_personal_machine_paths_ship_in_the_plugin(self):
        for path in (ROOT / "plugins").rglob("*"):
            if path.is_file() and path.suffix in (".md", ".py", ".json", ".yaml"):
                text = path.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"/Users/[a-z]", text), path)

    def test_design_document_template_is_branded_and_self_contained(self):
        template = (ROOT / "plugins/ta-skills/skills/design-doc/assets/tdd-template.html").read_text(encoding="utf-8")
        for name, value in (("coconut", "#FFFFFF"), ("licorice", "#11110D"), ("matcha", "#D1F470"),
                            ("fern", "#203524"), ("shamrock", "#2D4C33"), ("cactus", "#A1D78F"),
                            ("pineapple", "#FEEB7E"), ("sesame", "#F5F5F2")):
            self.assertIn(f"--zd-{name}: {value};", template)
        self.assertIn("--customer-accent:", template)
        # Nothing may load from the network, so the page works offline and in a ZIP.
        self.assertIsNone(re.search(r"""(src|href)=["']https?://""", template))
        self.assertNotIn("@import", template)
        self.assertNotIn("<script", template)

    def test_page_checker_accepts_a_filled_template_and_rejects_the_raw_one(self):
        skill = ROOT / "plugins/ta-skills/skills/design-doc"
        sys.path.insert(0, str(skill / "scripts"))
        import check_page
        raw = (skill / "assets/tdd-template.html").read_text(encoding="utf-8")
        self.assertTrue(check_page.check(raw))
        filled = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
        filled = filled.replace('class="count">{{COUNT}}<', 'class="count">1<')
        filled = re.sub(r"\{\{[^}]*\}\}", "x", filled)
        self.assertEqual(check_page.check(filled), [])
        self.assertTrue(check_page.check(filled.replace("diagram-tall", "diagram-other")))

    def filled_page(self):
        skill = ROOT / "plugins/ta-skills/skills/design-doc"
        sys.path.insert(0, str(skill / "scripts"))
        import check_page
        raw = (skill / "assets/tdd-template.html").read_text(encoding="utf-8")
        filled = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
        filled = filled.replace('class="count">{{COUNT}}<', 'class="count">1<')
        return check_page, re.sub(r"\{\{[^}]*\}\}", "x", filled)

    def test_page_checker_catches_every_way_a_page_can_reach_the_network(self):
        check_page, page = self.filled_page()
        for addition in ('<div style="background:url(https://example.com/a.png)"></div>',
                         '<video src="https://example.com/a.mp4"></video>',
                         '<img src="//example.com/a.png" alt="">',
                         '<form action="https://example.com/collect"></form>',
                         '<object data="https://example.com/a.pdf"></object>',
                         '<meta http-equiv="refresh" content="0;url=https://example.com/">',
                         '<a href="#x" ping="https://example.com/track">x</a>',
                         '<button formaction="https://example.com/post">x</button>'):
            found = check_page.check(page.replace("</main>", addition + "</main>"))
            self.assertTrue(any("network" in problem for problem in found), addition)
        # A link the reader chooses to click is allowed.
        self.assertEqual(check_page.check(page.replace("</main>", '<a href="https://example.com/doc">Source</a></main>')), [])

    def test_page_checker_refuses_script_hidden_in_attributes_or_encoded_addresses(self):
        check_page, page = self.filled_page()
        for addition, word in (('<img alt="" src="data:image/png;base64,iVBORw0KGgo=" onerror="alert(1)">', "script"),
                               ('<a href="javascript:alert(1)">x</a>', "script"),
                               ('<svg viewBox="0 0 10 10" onload="alert(1)"></svg>', "script"),
                               ('<link rel="stylesheet" href="https&#58;//example.com/a.css">', "network")):
            found = check_page.check(page.replace("</main>", addition + "</main>"))
            self.assertTrue(any(word in problem for problem in found), addition)

    def test_page_checker_checks_cell_labels_in_the_templates_own_tables(self):
        check_page, page = self.filled_page()
        label = re.search(r'<td data-label="([^"]+)"', page)
        self.assertIsNotNone(label)
        broken = page.replace('<td data-label="' + label.group(1) + '"', '<td data-label="Totally wrong label"', 1)
        self.assertTrue(any("Totally wrong label" in problem for problem in check_page.check(broken)))

    def test_page_checker_leaves_a_logo_alone_and_allows_a_second_diagram(self):
        check_page, page = self.filled_page()
        logo = '<svg viewBox="0 0 120 30"><text font-size="18" y="20">Example</text></svg>'
        self.assertEqual(check_page.check(page.replace("<main", logo + "<main", 1)), [])
        second = '<svg class="diagram-wide" data-generated="diagram.py"></svg><svg class="diagram-tall" data-generated="diagram.py"></svg>'
        self.assertEqual(check_page.check(page.replace("</main>", second + "</main>")), [])
        self.assertTrue(check_page.check(page.replace("</main>", '<svg class="diagram-wide"></svg></main>')))

    def test_page_checker_compares_each_cell_label_with_its_column_heading(self):
        check_page, page = self.filled_page()
        table = ('<table><thead><tr><th>Owner</th><th>Due</th></tr></thead><tbody>'
                 '<tr><td data-label="{first}">A</td><td data-label="Due">B</td></tr></tbody></table>')
        self.assertEqual(check_page.check(page.replace("</main>", table.format(first="Owner") + "</main>")), [])
        found = check_page.check(page.replace("</main>", table.format(first="Status") + "</main>"))
        self.assertTrue(any('"Status"' in problem and '"Owner"' in problem for problem in found), found)
        status = ('<table><thead><tr><th>Owner</th><th></th></tr></thead><tbody>'
                  '<tr><td data-label="Owner">A</td><td class="col-status" data-label="Status"></td></tr></tbody></table>')
        self.assertEqual(check_page.check(page.replace("</main>", status + "</main>")), [])


if __name__ == "__main__":
    unittest.main()
