"""Check the design document's customer-safe check.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import base64
import io
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/design-doc"
sys.path.insert(0, str(SKILL / "scripts"))
import check_customer_safe  # noqa: E402

CLEAN = """<!doctype html><html><body>
<h1>Order lookup for Acme</h1>
<p>The trigger runs in <a href="https://acme.zendesk.com/admin/objects-rules/rules/triggers/1">the sandbox</a>.</p>
<img alt="trigger" src="data:image/png;base64,iVBORw0KGgo=">
</body></html>"""

ACCOUNTS = """| Account | Aliases | Project | Found in | Confirmed |
| --- | --- | --- | --- | --- |
| Acme Corporation | Acme | Order lookup | Certinia | yes |
| Globex | GBX, Globex Inc | Messaging | zdtechservices | yes |
"""


def run(path, *extra):
    out = io.StringIO()
    with redirect_stdout(out):
        code = check_customer_safe.main([str(path), *extra])
    return code, out.getvalue()


class CustomerSafeCheck(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        (self.folder / "accounts.md").write_text(ACCOUNTS, encoding="utf-8")

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_clean_page_passes_but_never_claims_customer_safe(self):
        code, out = run(self.write("index.html", CLEAN), "--accounts", str(self.folder / "accounts.md"),
                        "--customer", "Acme Corporation")
        self.assertEqual(code, 0, out)
        self.assertIn("Automated checks passed", out)
        self.assertIn("not proof", out)
        self.assertIn("Pictures to look at", out)

    def test_each_internal_item_is_found(self):
        cases = {
            "Slack link": '<a href="https://zendesk.slack.com/archives/C1">thread</a>',
            "zende.sk": '<a href="https://monitor.zende.sk/assumes?account_id=1">open</a>',
            "zdtechservices": "<p>See ZDTechServices ticket 42.</p>",
            "Zendesk email": "<p>Contact jane.doe@zendesk.com</p>",
            "local file path": '<img src="/Users/jane/Desktop/shot.png">',
            "placeholder": "<h1>{{TITLE}}</h1>",
            "internal notes": '<a href="internal-notes-acme.md">notes</a>',
            "token": "<pre>Authorization: Bearer abcdefghijklmnop1234</pre>",
        }
        for label, snippet in cases.items():
            with self.subTest(label):
                code, out = run(self.write("page.html", CLEAN.replace("</body>", snippet + "</body>")))
                self.assertEqual(code, 1, out)

    def test_other_customer_names_are_found_with_word_boundaries(self):
        accounts = ["--accounts", str(self.folder / "accounts.md"), "--customer", "Acme"]
        code, out = run(self.write("page.html", CLEAN.replace("</body>", "<p>As we did for GBX.</p></body>")), *accounts)
        self.assertEqual(code, 1, out)
        self.assertIn("another customer's name: GBX", out)
        # "Globexample" is not the name "Globex".
        code, out = run(self.write("page.html", CLEAN.replace("</body>", "<p>Globexample</p></body>")), *accounts)
        self.assertEqual(code, 0, out)

    def test_a_secret_that_is_found_is_never_printed(self):
        page = self.folder / "page.html"
        page.write_text(CLEAN.replace("</body>", "<p>password: FICTIONAL-VALUE-123</p></body>"), encoding="utf-8")
        code, out = run(page)
        self.assertEqual(code, 1)
        self.assertIn("token or secret", out)
        self.assertNotIn("FICTIONAL-VALUE-123", out)

    def test_a_two_letter_alias_of_another_customer_is_flagged(self):
        accounts = self.folder / "accounts.md"
        accounts.write_text(ACCOUNTS + "| Example Travel | ET | Discovery | Certinia | yes |\n", encoding="utf-8")
        page = self.folder / "page.html"
        page.write_text(CLEAN.replace("</body>", "<p>Reuse the ET macro set.</p></body>"), encoding="utf-8")
        code, out = run(page, "--accounts", str(accounts), "--customer", "Acme Corporation")
        self.assertEqual(code, 1)
        self.assertIn("short name", out)
        # The same letters inside an ordinary word are left alone.
        page.write_text(CLEAN.replace("</body>", "<p>Set the ticket status.</p></body>"), encoding="utf-8")
        self.assertEqual(run(page, "--accounts", str(accounts), "--customer", "Acme Corporation")[0], 0)

    def test_a_base64_picture_wrapped_over_lines_is_still_decoded(self):
        hidden = base64.b64encode(b"<svg><text>see monitor.zende.sk</text></svg>").decode()
        wrapped = "\n".join(hidden[i:i + 20] for i in range(0, len(hidden), 20))
        page = self.folder / "page.html"
        page.write_text(CLEAN.replace("</body>", '<img alt="x" src="data:image/svg+xml;base64,' + wrapped + '"></body>'),
                        encoding="utf-8")
        code, out = run(page)
        self.assertEqual(code, 1)
        self.assertIn("zende.sk", out)

    def test_more_kinds_of_credential_are_found(self):
        for secret in ('{"password": "fictional-demo-only"}', "-----BEGIN OPENSSH PRIVATE KEY-----",
                       "key id AKIAABCDEFGHIJKLMNOP here", "Authorization: Basic ZmljdGlvbmFsOmRlbW8=",
                       "Cookie: session=fictional123456"):
            page = self.folder / "page.html"
            page.write_text(CLEAN.replace("</body>", "<pre>" + secret + "</pre></body>"), encoding="utf-8")
            code, out = run(page)
            self.assertEqual(code, 1, secret)
            self.assertIn("token or secret", out, secret)
            self.assertNotIn("fictional-demo-only", out)

    def test_an_api_route_is_not_mistaken_for_a_local_file_path(self):
        page = self.folder / "page.html"
        page.write_text(CLEAN.replace("</body>", "<code>GET /users/me</code> <code>GET /home/status</code></body>"),
                        encoding="utf-8")
        self.assertEqual(run(page)[0], 0)
        page.write_text(CLEAN.replace("</body>", "<p>saved in /Users/someone/work/notes.md</p></body>"), encoding="utf-8")
        self.assertEqual(run(page)[0], 1)

    def test_an_account_list_that_is_not_a_table_is_refused_not_passed(self):
        page = self.folder / "page.html"
        page.write_text(CLEAN.replace("</body>", "<p>We did this for Globex.</p></body>"), encoding="utf-8")
        bullets = self.folder / "accounts.md"
        bullets.write_text("- Acme Corporation\n- Globex\n", encoding="utf-8")
        code, out = run(page, "--accounts", str(bullets), "--customer", "Acme Corporation")
        self.assertEqual(code, 2)
        self.assertIn("Markdown table", out)

    def test_a_list_with_only_this_customer_passes_and_says_so(self):
        only = self.folder / "accounts.md"
        only.write_text("| Account | Aliases | Project |\n| --- | --- | --- |\n| Acme Corporation | None supplied | Order lookup |\n",
                        encoding="utf-8")
        page = self.folder / "page.html"
        page.write_text(CLEAN, encoding="utf-8")
        code, out = run(page, "--accounts", str(only), "--customer", "Acme Corporation")
        self.assertEqual(code, 0)
        self.assertIn("no customer other than this one", out)

    def test_aliases_split_on_a_slash_and_not_available_is_not_a_name(self):
        accounts = self.folder / "accounts.md"
        accounts.write_text(ACCOUNTS + "| Other Co | Otherco / OC | Discovery | Certinia | yes |\n"
                            "| Third Co | N/A | Discovery | Certinia | yes |\n", encoding="utf-8")
        names = check_customer_safe.account_names(accounts, ["Acme Corporation"])
        self.assertIn("OC", names)
        self.assertNotIn("N/A", names)
        self.assertNotIn("N", names)

    def test_without_an_account_list_it_says_names_were_not_checked(self):
        code, out = run(self.write("index.html", CLEAN))
        self.assertEqual(code, 0, out)
        self.assertIn("other customers' names were not checked", out)

    def test_text_inside_data_uris_is_decoded_and_checked(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg"><text>monitor.zende.sk</text></svg>'
        encoded = base64.b64encode(svg.encode()).decode()
        page = CLEAN.replace("</body>", f'<img src="data:image/svg+xml;base64,{encoded}"></body>')
        code, out = run(self.write("page.html", page))
        self.assertEqual(code, 1, out)
        self.assertIn("embedded data", out)

    def test_every_text_file_in_a_zip_is_checked_and_pictures_are_listed(self):
        archive = self.folder / "export.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("index.html", CLEAN)
            z.writestr("README.txt", "Open index.html.")
            z.writestr("assets/diagram.svg", "<svg><text>zdtechservices</text></svg>")
            z.writestr("assets/shot.png", b"\x89PNG")
        code, out = run(archive)
        self.assertEqual(code, 1, out)
        self.assertIn("assets/diagram.svg", out)
        self.assertIn("assets/shot.png", out)

    def test_a_questionnaire_with_an_unfilled_prompt_fails(self):
        code, out = run(self.write("questionnaire.md", "# Questions for <recipient's role>\n"))
        self.assertEqual(code, 1, out)

    def test_unreadable_input_exits_2(self):
        code, _ = run(self.folder / "missing.html")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
