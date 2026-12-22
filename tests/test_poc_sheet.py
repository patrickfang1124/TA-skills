"""Customer checks for POC workbooks. Run with the standard library test suite."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/ta-skills/skills/design-doc/scripts"))
import check_customer_safe as checker  # noqa: E402

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
POC = ROOT / "plugins/ta-skills/skills/poc-doc"


@unittest.skipUnless(os.environ.get("TA_SHEETS_RUNTIME"), "Optional Spreadsheets runtime")
class WorkbookExport(unittest.TestCase):
    def setUp(self):
        runtime = Path(os.environ["TA_SHEETS_RUNTIME"])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        (self.work / "node_modules").symlink_to(runtime / "node_modules", target_is_directory=True)
        shutil.copy(POC / "scripts/make_sheet.mjs", self.work)
        self.node = runtime / "bin/node"
        self.data = json.loads((POC / "references/sheet-example.json").read_text(encoding="utf-8"))
        self.output = self.work / "review.xlsx"

    def build(self):
        (self.work / "poc.json").write_text(json.dumps(self.data), encoding="utf-8")
        return subprocess.run([self.node, "make_sheet.mjs", "poc.json", self.output],
                              cwd=self.work, text=True, capture_output=True, timeout=90)

    def test_export_includes_new_records_in_counts_and_dropdowns(self):
        self.data["tests"].append(["R3", "Retry", "One reply", "Two replies", "Sandbox run 3", "Failed"])
        self.data["decisions"][0][2] = "Resolved"
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(checker.check(self.output, ["Other Company"]), ([], []))
        with zipfile.ZipFile(self.output) as archive:
            def part(name):
                return ET.fromstring(archive.read("xl/" + name + ".xml"))
            fills = {c.get("rgb") for c in part("styles").findall(".//{*}fgColor")}
            self.assertTrue({"FF203524", "FFD1F470", "FFF5F5F2"} <= fills)
            overview = part("worksheets/sheet1")
            counts = [int(c.findtext("{*}v")) for c in overview.findall(".//{*}c") if c.find("{*}f") is not None]
            self.assertEqual(counts, [2, 1, 1, 1])
            rule = part("worksheets/sheet4").find(".//{*}dataValidation")
            self.assertEqual(rule.get("sqref"), "G6:G9")
            self.assertIn("Not run", rule.findtext("{*}formula1"))

    def test_rejects_untrusted_formulas_and_passes_without_evidence(self):
        for column, value in [(1, "=1+1"), (4, "No evidence yet")]:
            with self.subTest(value=value):
                row = self.data["tests"][0]
                previous, row[column] = row[column], value
                result = self.build()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Tests row 1", result.stderr)
                self.assertFalse(self.output.exists())
                row[column] = previous


class CustomerSafeWorkbook(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "poc.xlsx"

    def check_parts(self, parts):
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, body in parts.items():
                archive.writestr(name, body)
        problems, _ = checker.check(self.path, ["Other Company"])
        return "\n".join(problems)

    def test_scans_rich_text_per_cell_in_shared_and_inline_strings(self):
        runs = "<r><t>Other </t></r><r><t>Company</t></r>"
        cases = {
            "xl/sharedStrings.xml": f'<sst xmlns="{NS}"><si>{runs}</si></sst>',
            "xl/worksheets/sheet2.xml": f'<worksheet xmlns="{NS}"><sheetData><row><c t="inlineStr">'
                                        f'<is>{runs}</is></c></row></sheetData></worksheet>',
            "xl/comments1.xml": f'<comments xmlns="{NS}"><commentList><comment><text>{runs}</text>'
                                '</comment></commentList></comments>',
        }
        for name, xml in cases.items():
            with self.subTest(name=name):
                self.assertIn("another customer's name", self.check_parts({name: xml}))
        self.assertEqual(self.check_parts({
            "xl/sharedStrings.xml": f'<sst xmlns="{NS}"><si><t>Other </t></si><si><t>Company</t></si></sst>'
        }), "")

    def test_checks_hyperlink_targets_and_redacts_a_split_secret(self):
        text = self.check_parts({
            "xl/worksheets/_rels/sheet3.xml.rels":
                '<Relationships><Relationship Target="https://example.slack.com/archives/demo"/></Relationships>',
            "xl/sharedStrings.xml": f'<sst xmlns="{NS}"><si><r><t>Bearer </t></r>'
                                    '<r><t>fictionalvalue123</t></r></si></sst>'
        })
        self.assertIn("Slack link", text)
        self.assertIn("token or secret", text)
        self.assertNotIn("fictionalvalue123", text)

    def test_corrupt_workbook_cannot_pass(self):
        with zipfile.ZipFile(self.path, "w") as archive:
            archive.writestr("xl/sharedStrings.xml", "<broken>")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(checker.main([str(self.path)]), 2)
