"""Check the setup collector used by the report-problem skill.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/ta-skills/skills/report-problem/scripts"))
import environment  # noqa: E402


class Environment(unittest.TestCase):
    def test_report_names_the_plugin_and_hides_the_home_folder(self):
        details, _ = environment.collect()
        found = dict(details)
        self.assertRegex(found["Plugin"], r"^ta-skills \d+\.\d+\.\d+$")
        for key in ("Operating system", "Codex", "Python", "Installed from", "Branch followed"):
            self.assertTrue(found[key], key)
        for value in found.values():
            self.assertNotIn(str(Path.home()), value)

    def test_git_sources_become_web_addresses_without_credentials(self):
        cases = {
            "zendesk/ta-skills": "https://github.com/zendesk/ta-skills",
            "git@github.com:zendesk/ta-skills.git": "https://github.com/zendesk/ta-skills",
            "ssh://git@github.com/zendesk/ta-skills": "https://github.com/zendesk/ta-skills",
            "https://github.com/zendesk/ta-skills.git?access_token=DEMO#frag": "https://github.com/zendesk/ta-skills",
            "https://github.com/zendesk/ta-skills.git": "https://github.com/zendesk/ta-skills",
            "https://someone:secret@git.example.com/team/ta-skills": "https://git.example.com/team/ta-skills",
            "/a/local/folder": None,
        }
        for source, expected in cases.items():
            self.assertEqual(environment.web_address(source), expected, source)
        self.assertEqual(environment.without_credentials("https://a:b@host/x/y"), "https://host/x/y")
        self.assertEqual(environment.without_credentials("https://host/x/y?access_token=DEMO"), "https://host/x/y")

    def test_a_report_never_shows_a_local_folder_a_token_or_another_users_home(self):
        self.assertEqual(environment.shown_source("/Users/someone/work/ta-skills"), "a local folder")
        self.assertEqual(environment.shown_source("C:\\Users\\someone\\ta-skills"), "a local folder")
        self.assertEqual(environment.shown_source("https://x:secret@github.com/zendesk/ta-skills?token=DEMO"),
                         "https://github.com/zendesk/ta-skills")
        self.assertEqual(environment.shown_source("zendesk/ta-skills"), "zendesk/ta-skills")
        self.assertEqual(environment.shown_source("file:///home/someone/customer-project/ta-skills"), "a local folder")
        for value in dict(environment.collect()[0]).values():
            self.assertNotIn("/", value.replace("https://", "").replace("zendesk/ta-skills", "").split(" (")[0]
                             if value.startswith(("/", "~")) else "")
        self.assertIn(dict(environment.collect()[0])["Installed at"].split(" (")[0],
                      ("a local folder", "the Codex plugin cache"))
        home = environment.HOME
        self.assertEqual(environment.tidy(home / ".codex/x"), "~/.codex/x")
        sibling = str(home) + "2/.codex/x"
        self.assertEqual(environment.tidy(sibling), sibling)

    def test_only_this_plugins_preference_files_are_named(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / ".ta-skills").mkdir()
            for name in ("stakeholders.md", "example-customer-notes.md"):
                (Path(folder) / ".ta-skills" / name).write_text("x", encoding="utf-8")
            real, environment.HOME = environment.HOME, Path(folder)
            try:
                found = dict(environment.collect()[0])
            finally:
                environment.HOME = real
        self.assertEqual(found["Personal preference files"], "stakeholders.md")

    def test_settings_reader_finds_the_marketplace_and_the_model(self):
        top, tables = environment.read_config("model = 'quoted-model'  # a comment\n[marketplaces.other]  # note\nref = 'main'\n")
        self.assertEqual((top["model"], tables["marketplaces.other"]["ref"]), ("quoted-model", "main"))
        top, tables = environment.read_config(
            'model = "example-model"\n\n[marketplaces.zendesk-ta]\nsource_type = "git"\n'
            'source = "zendesk/ta-skills"\nref = "stable"\n\n[plugins."ta-skills@zendesk-ta"]\nenabled = true\n'
        )
        self.assertEqual(top["model"], "example-model")
        self.assertEqual(tables["marketplaces.zendesk-ta"]["ref"], "stable")
        self.assertNotIn("enabled", tables["plugins.ta-skills@zendesk-ta"])


if __name__ == "__main__":
    unittest.main()
