"""Offline checks for fresh, existing and failed Codex Gateway setup."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/install-multi-model/scripts"
sys.path.insert(0, str(SCRIPTS))
import catalog
import gateway


class ModelSetup(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.picker = self.root / "models.json"
        self.routes = self.root / "upstream-models.json"
        self.routes.write_text('["openai.gpt-6.2-sol"]', encoding="utf-8")
        self.picker.write_text(json.dumps({"models": [{"slug": "other", "custom": True}]}))
        self.native = {slug: {"slug": slug, "visibility": "list", "supported_in_api": True,
                             "supported_reasoning_levels": [{"effort": "medium"}]}
                       for slug in [gateway.MODEL, "gpt-6.2-sol", "gpt-6-luna"]}
        stub = patch.object(catalog, "bundled", return_value=self.native)
        stub.start()
        self.addCleanup(stub.stop)
        for redirect in (contextlib.redirect_stdout, contextlib.redirect_stderr):
            hide = redirect(io.StringIO())
            hide.__enter__()
            self.addCleanup(hide.__exit__, None, None, None)

    def contents(self):
        return {f.name: f.read_bytes() for f in self.root.iterdir()}

    def test_existing_adapter_preview_upgrade_and_noop(self):
        before = self.contents()
        catalog.patch(self.picker, True, False, "both")
        self.assertEqual(self.contents(), before)
        catalog.patch(self.picker, True, True, "both")
        entries = json.loads(self.picker.read_text())["models"]
        self.assertEqual(entries[0], {"slug": "other", "custom": True})
        self.assertEqual([x["slug"] for x in entries[1:]], [gateway.MODEL, gateway.OPUS])
        self.assertEqual(json.loads(self.routes.read_text()), ["openai.gpt-6.2-sol", catalog.ROUTE])
        for name, data in before.items():
            backups = list(self.root.glob(name + ".before-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), data)
        after = self.contents()
        catalog.patch(self.picker, True, True, "both")
        self.assertEqual(self.contents(), after)

    def test_fresh_picker_requires_verified_astra_and_keeps_other_routed_gpt_models(self):
        new = self.root / "fresh.json"
        with self.assertRaises(SystemExit):
            catalog.patch(new, True, True, "both", True)
        self.assertFalse(new.exists())
        self.routes.write_text(json.dumps(["openai.gpt-6.2-sol", catalog.ROUTE]))
        catalog.patch(new, True, True, "both", True)
        self.assertEqual({m["slug"] for m in json.loads(new.read_text())["models"]},
                         {gateway.MODEL, gateway.OPUS, "gpt-6.2-sol"})
        with self.assertRaises(SystemExit):
            catalog.patch(new, True, True, "both", True)

    def test_adapter_keeps_native_persistent_only_for_astra(self):
        for model in self.native.values():
            model["supported_reasoning_levels"].extend([{"effort": "persistent"}, {"effort": "ultra"}])
        catalog.patch(self.picker, True, True, "both")
        entries = json.loads(self.picker.read_text())["models"]
        self.assertEqual(entries[1]["supported_reasoning_levels"], [{"effort": "medium"}, {"effort": "persistent"}])
        self.assertEqual(entries[2]["supported_reasoning_levels"], [{"effort": "medium"}])

    def test_no_invented_direct_opus_or_hidden_model_override(self):
        before = self.contents()
        with self.assertRaises(SystemExit):
            catalog.patch(self.picker, False, True, "opus")
        self.assertEqual(self.contents(), before)
        self.picker.write_text(json.dumps({"models": [{"slug": gateway.MODEL, "visibility": "hide"}]}))
        before = self.contents()
        with self.assertRaises(SystemExit):
            catalog.patch(self.picker, True, True, "both")
        self.assertEqual(self.contents(), before)

    def test_failed_second_write_preserves_concurrent_edit_and_undoes_first_write(self):
        before = self.routes.read_bytes()
        replace = catalog.replace

        def race(path, original, new):
            if path == self.picker:
                path.write_bytes(b"edited elsewhere")
            replace(path, original, new)

        with patch.object(catalog, "replace", side_effect=race), self.assertRaises(SystemExit):
            catalog.patch(self.picker, True, True, "both")
        self.assertEqual(self.routes.read_bytes(), before)
        self.assertEqual(self.picker.read_bytes(), b"edited elsewhere")

    def test_optional_profile_never_embeds_key_and_retains_existing_settings(self):
        with patch.dict(os.environ, {gateway.KEY: "sample-value"}):
            content = gateway.profile("env")
        self.assertNotIn("sample-value", content)
        self.assertIn(gateway.KEY, content)
        before = self.contents()
        with patch.object(gateway, "verify", side_effect=SystemExit("failed")), self.assertRaises(SystemExit):
            gateway.install(self.root, content)
        self.assertEqual(self.contents(), before)
        existing = self.root / "zendesk-astra.config.toml"
        existing.write_bytes(b"custom")
        with self.assertRaises(SystemExit):
            gateway.install(self.root, content)
        self.assertEqual(existing.read_bytes(), b"custom")

    def test_smoke_test_rejects_correct_reply_on_wrong_provider(self):
        reply = subprocess.CompletedProcess([], 0, "GATEWAY_sample", "model: gpt-6.3-astra\nprovider: another\n")
        with patch.object(gateway, "codex", return_value="codex"), \
             patch.object(gateway.secrets, "token_hex", return_value="sample"), \
             patch.object(subprocess, "run", return_value=reply), self.assertRaises(SystemExit):
            gateway.verify("zendesk-models", gateway.MODEL)
