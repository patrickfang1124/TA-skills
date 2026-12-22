"""Offline T3 setup checks using private homes, dummy model metadata and synthetic replies."""
import contextlib
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/setup-t3"
sys.path.insert(0, str(SKILL / "scripts"))
import setup_t3 as setup
import verify_t3 as verify


def catalog(*levels):
    return {"models": [{"slug": setup.MODEL, "visibility": "list", "supported_in_api": True,
                        "supported_reasoning_levels": [{"effort": level} for level in levels]},
                       {"slug": "other", "custom": True}]}


def result(text="", error="", code=0):
    return subprocess.CompletedProcess([], code, text, error)


class T3Setup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.folder = self.root / "t3/userdata"
        self.path = self.folder / "settings.json"
        self.home = self.root / "codex home"
        self.home.mkdir()
        self.out = io.StringIO()
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(self.out))
        stack.enter_context(patch.dict(os.environ, {"T3CODE_HOME": str(self.folder.parent),
                                                    "CODEX_HOME": str(self.home),
                                                    "T3CODE_CODEX_LAUNCH_ARGS": ""}))
        self.native = catalog("high", "persistent")
        self.codex = stack.enter_context(patch.object(setup, "run_codex", side_effect=self.fake_codex))

    def fake_codex(self, binary, home, args, cwd):
        self.assertEqual(home, self.home)
        if args[:2] == ["debug", "models"]:
            return result(json.dumps(self.native))
        if args[0] == "app-server":
            self.assertIn("--print-startup-config", args)
            return result()
        self.assertIn("model_reasoning_effort=persistent", args)
        self.assertEqual(list(Path(cwd).iterdir()), [])
        self.assertIn("--ephemeral", args)
        self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
        return result(args[-1].split()[3][:-1],
                      "model: gpt-6.3-astra\nprovider: zendesk-gateway\nreasoning effort: persistent\n")

    def invoke(self, *args):
        with patch.object(sys, "argv", ["setup_t3.py", "--codex", sys.executable,
                                       "--provider", "zendesk-gateway", *args]):
            setup.main()

    def test_explicit_skill_and_references_ship_together(self):
        self.assertIn("allow_implicit_invocation: false", (SKILL / "agents/openai.yaml").read_text())
        for item in ["references/gateway.md", "references/providers.md", "scripts/setup_t3.py",
                     "scripts/install_t3.sh", "scripts/verify_t3.py"]:
            self.assertTrue((SKILL / item).is_file())
            self.assertIn(item, (SKILL / "SKILL.md").read_text())

    @unittest.skipIf(os.name != "posix", "The T3 installer targets macOS")
    def test_interrupted_install_does_not_leave_a_partial_app(self):
        source = (SKILL / "scripts/install_t3.sh").read_text()
        source = source.replace('for app in /Applications/', 'for app in "$HOME"/Applications/')
        source = source.replace("export PATH=", 'export PATH="$HOME/stubs":')
        stubs = self.root / "stubs"
        stubs.mkdir()
        commands = {
            "uname": 'if [[ "$1" == -s ]]; then echo Darwin; else echo arm64; fi',
            "curl": 'touch "${!#}"',
            "shasum": "cat >/dev/null",
            "hdiutil": 'if [[ "$1" == attach ]]; then mkdir "$6/T3 Code.app"; else rmdir "$2/T3 Code.app"; fi',
            "codesign": 'if [[ "$FAIL" == signature && "${!#}" == */.ta-t3.*/* ]]; then echo signature; exit 1; fi',
            "spctl": "exit 0",
            "ditto": 'mkdir "$2" && touch "$2/partial"\nif [[ "$FAIL" == copy ]]; then echo copy; exit 1; fi',
        }
        for name, body in commands.items():
            path = stubs / name
            path.write_text("#!/bin/bash\n" + body + "\n")
            path.chmod(0o700)
        for failure in ("copy", "signature"):
            env = {"HOME": str(self.root), "TMPDIR": str(self.root), "FAIL": failure}
            run = subprocess.run(["bash", "-s", "--", "--apply"], input=source, cwd=self.root,
                                 env=env, text=True, capture_output=True, timeout=15)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(failure, run.stdout.splitlines())
            self.assertEqual(list((self.root / "Applications").iterdir()), [])

    def test_preview_fresh_apply_and_rerun(self):
        self.invoke()
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.codex.call_count, 1)
        self.assertIn("--bundled", self.codex.call_args.args[2])
        self.invoke("--apply")
        data = json.loads(self.path.read_bytes())
        self.assertTrue(verify.matches(data["defaultModelSelection"], "codex"))
        self.assertEqual(data["defaultRuntimeMode"], "approval-required")
        self.assertNotIn("autoResumeLimitedThreads", data)
        config = data["providerInstances"]["codex"]["config"]
        self.assertEqual(config["setupMode"], "existing")
        self.assertEqual(config["homePath"], str(self.home))
        self.assertIn("model_provider=zendesk-gateway", shlex.split(config["launchArgs"]))
        self.assertNotIn("customModels", config)
        self.assertFalse(list(self.home.iterdir()))
        before = {p: p.stat().st_mtime_ns for p in self.folder.iterdir()}
        self.invoke("--apply")
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.folder.iterdir()})

    def test_legacy_catalog_copy_is_private_and_preserves_every_other_field(self):
        picker = self.home / "old.json"
        old = catalog("high", "max")
        picker.write_bytes(setup.encode(old))
        self.invoke("--catalog", str(picker), "--apply")
        self.assertEqual(json.loads(picker.read_bytes()), old)
        copied = self.folder / "ta-astra-models.json"
        old["models"][0]["supported_reasoning_levels"].append({"effort": "persistent"})
        self.assertEqual(json.loads(copied.read_bytes()), old)
        args = json.loads(self.path.read_bytes())["providerInstances"]["codex"]["config"]["launchArgs"]
        self.assertIn("model_catalog_json=" + json.dumps(str(copied)), shlex.split(args))
        self.assertEqual(copied.stat().st_mode & 0o777, 0o600)
        self.invoke("--catalog", str(picker), "--apply")
        self.assertFalse(list(self.folder.glob("*.before-*")))
        picker.write_bytes(setup.encode(self.native))
        self.invoke("--catalog", str(picker))
        self.assertIn("Retire the T3 override", self.out.getvalue())
        self.assertIn("model_catalog_json", self.path.read_text())
        self.invoke("--catalog", str(picker), "--apply")
        self.assertNotIn("model_catalog_json", self.path.read_text())
        self.assertEqual(json.loads(copied.read_bytes()), old)
        self.assertEqual(json.loads(picker.read_bytes()), self.native)
        picker.write_bytes(setup.encode(catalog("high", "max")))
        self.invoke("--catalog", str(picker), "--apply")
        self.assertIn("model_catalog_json", self.path.read_text())

    def test_layout_is_scoped_and_preserves_unrelated_preferences(self):
        client = self.folder / "client-settings.json"
        self.invoke("--apply")
        self.assertFalse(client.exists())
        self.assertNotIn("idleCompaction", json.loads(self.path.read_bytes()))
        original = {"fontSizeCode": 17, "notificationMode": "off", "language": "es"}
        client.write_bytes(setup.encode(original))
        self.invoke("--layout", "--apply")
        saved = json.loads(client.read_bytes())
        self.assertEqual(saved, {**original, **setup.CLIENT})
        self.assertEqual(saved["sidebarProjectGroupingMode"], "repository")
        self.assertEqual(saved["fontSizeCode"], 13)
        self.assertEqual(json.loads(self.path.read_bytes())["idleCompaction"], "onReturn")
        backup, = self.folder.glob("client-settings.json.before-*")
        self.assertEqual(json.loads(backup.read_bytes()), original)

    def test_no_invented_or_hidden_persistent(self):
        with self.assertRaises(SystemExit):
            setup.catalog_copy(catalog("high"), catalog("high"))
        for key, value in [("visibility", "hide"), ("supported_in_api", False)]:
            old = catalog("max")
            old["models"][0][key] = value
            with self.assertRaises(SystemExit):
                setup.catalog_copy(old, self.native)
        self.native = catalog("max")
        with self.assertRaises(SystemExit):
            self.invoke("--apply")
        self.assertFalse(self.folder.exists())

    def test_direct_gateway_uses_only_the_credential_interface(self):
        with patch.dict(os.environ, {"CODEX_OPENAI_API_KEY": ""}), self.assertRaises(SystemExit):
            setup.launch_args("ta-astra", env_key=True)
        with patch.dict(os.environ, {"CODEX_OPENAI_API_KEY": "fictional-secret"}):
            args = setup.launch_args("ta-astra", env_key=True)
            self.assertNotIn("fictional-secret", str(args))
            self.assertIn("CODEX_OPENAI_API_KEY", str(args))
        helper = self.home / "aigw"
        helper.touch(mode=0o700)
        args = setup.launch_args("ta-astra", helper)
        self.assertEqual(shlex.split(shlex.join(args)), args)
        self.assertIn(str(helper), args[3])
        self.assertIn(setup.ORIGIN + "/openai/v1", args[3])
        self.assertNotIn("--profile", args)
        with self.assertRaises(SystemExit):
            setup.launch_args("openai")

    def test_existing_model_options_survive_but_conflicting_environment_stops_setup(self):
        self.invoke("--apply")
        data = json.loads(self.path.read_bytes())
        tier = {"id": "serviceTier", "value": "fast"}
        data["defaultModelSelection"]["options"] = [tier, {"id": "reasoningEffort", "value": "high"}]
        self.path.write_bytes(setup.encode(data))
        self.invoke("--apply")
        saved = json.loads(self.path.read_bytes())["defaultModelSelection"]
        self.assertTrue(verify.matches(saved, "codex"))
        self.assertIn(tier, saved["options"])
        for name in ["CODEX_OPENAI_API_KEY", "OPENAI_API_KEY", "CODEX_HOME", "OPENAI_BASE_URL",
                     "T3CODE_CODEX_LAUNCH_ARGS", "SENSITIVE"]:
            data["providerInstances"]["codex"]["environment"] = [
                {"name": name, "value": "fictional-secret", "sensitive": name == "SENSITIVE"}]
            self.path.write_bytes(setup.encode(data))
            with self.subTest(name=name), self.assertRaises(SystemExit):
                self.invoke("--apply")
            self.assertEqual(json.loads(self.path.read_bytes()), data)
        self.assertNotIn("fictional-secret", self.out.getvalue())

    def test_existing_settings_preserved_and_opt_in_changes_backed_up(self):
        self.folder.mkdir(parents=True)
        other = {"driver": "codex", "config": {"setupMode": "managed"}}
        original = {"providerInstances": {"codex": other}, "unrelated": "keep",
                    "defaultRuntimeMode": "approval-required"}
        self.path.write_bytes(setup.encode(original))
        with self.assertRaises(SystemExit):
            self.invoke("--apply")
        self.assertEqual(json.loads(self.path.read_bytes()), original)
        self.invoke("--instance", "codex-zendesk", "--auto", "--resume-limited", "--opus", "--apply")
        new = json.loads(self.path.read_bytes())
        self.assertEqual(new["providerInstances"]["codex"], other)
        self.assertEqual(new["unrelated"], "keep")
        self.assertEqual(new["defaultRuntimeMode"], "auto")
        self.assertTrue(new["autoResumeLimitedThreads"])
        self.assertEqual(new["providerModelPreferences"]["codex-zendesk"]["modelOrder"], [setup.MODEL, setup.OPUS])
        backup, = self.folder.glob("settings.json.before-*")
        self.assertEqual(backup.read_bytes(), setup.encode(original))
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)

    def test_stops_for_live_server_link_disabled_hidden_and_duplicate(self):
        self.folder.mkdir(parents=True)
        runtime = self.folder / "server-runtime.json"
        runtime.touch()
        with self.assertRaises(SystemExit):
            self.invoke("--apply")
        runtime.unlink()
        self.path.symlink_to(self.home / "unrelated")
        with self.assertRaises(SystemExit):
            self.invoke("--apply")
        self.path.unlink()
        for instance in ("3thing", "-codex", "_codex", "a" * 65):
            with self.subTest(instance=instance), self.assertRaises(SystemExit):
                self.invoke("--instance=" + instance, "--apply")
        for data in [{"providerInstances": {"codex": {"driver": "codex", "enabled": False}}},
                     {"providerInstances": {"codex": {"driver": "codex", "config": {"enabled": False}}}},
                     {"providers": {"codex": {"enabled": False, "binaryPath": "old"}}},
                     {"providerInstances": {"codex": {"driver": "codex", "binaryPath": "other"}}},
                     {"providerModelPreferences": {"codex": {"hiddenModels": [setup.MODEL]}}},
                     {"providerInstances": {"codex": {"driver": "codex", "config": {
                         "customModels": [{"slug": setup.MODEL}]}}}}]:
            self.path.write_bytes(setup.encode(data))
            with self.assertRaises(SystemExit):
                self.invoke("--apply")
            self.assertEqual(json.loads(self.path.read_bytes()), data)

    def test_wrong_effort_provider_or_reply_and_failed_login_never_activate(self):
        for line in ["reasoning effort: high", "provider: wrong", "model: wrong", "reply", "401"]:
            def fail(binary, home, args, cwd):
                r = self.fake_codex(binary, home, args, cwd)
                if args[0] != "exec":
                    return r
                if line == "401":
                    return result("", "HTTP 401 fictional-secret", 1)
                if line == "reply":
                    return result("different", r.stderr)
                return result(r.stdout, "\n".join(line if s.startswith(line.split(":")[0]) else s
                                                 for s in r.stderr.splitlines()))

            self.codex.side_effect = fail
            with self.subTest(line=line), self.assertRaises(SystemExit) as exc:
                self.invoke("--apply")
            self.assertNotIn("fictional-secret", str(exc.exception) + self.out.getvalue())
            self.assertFalse(self.folder.exists())

    def test_concurrent_change_rolls_back_first_write(self):
        self.folder.mkdir(parents=True)
        second = self.folder / "client-settings.json"
        second.write_bytes(b"edited elsewhere")
        with self.assertRaises(SystemExit):
            setup.save(self.folder, {self.path: (None, b"new"), second: (b"{}", b"new")})
        self.assertFalse(self.path.exists())
        self.assertEqual(second.read_bytes(), b"edited elsewhere")

    def test_saved_settings_win_over_stale_provider_cache(self):
        self.invoke("--apply")
        original = self.path.read_bytes()
        effort = {"id": "reasoningEffort", "options": [{"id": "persistent"}]}
        model = {"slug": setup.MODEL, "isCustom": False, "capabilities": {"optionDescriptors": [effort]}}
        cache = {"instanceId": "codex", "driver": "codex", "status": "ready", "enabled": True,
                 "installed": True, "models": [model]}
        path = self.folder.parent / "caches/codex.json"
        path.parent.mkdir()
        path.write_bytes(setup.encode(cache))
        with patch.object(subprocess, "run") as cli:
            verify.check(self.folder.parent, "codex")
            cli.assert_not_called()
        expected = setup.route_id(json.loads(original)["providerInstances"]["codex"]["config"])
        self.assertIn("--expect-route " + expected, self.out.getvalue())
        verify.check(self.folder.parent, "codex", expected)
        for change in [{"enabled": False}, {"setupMode": "managed"}, {"launchArgs": "-c model_provider=openai"},
                       {"launchArgs": "-c model_provider=other"}, {"binaryPath": "/different/codex"}]:
            settings = json.loads(original)
            settings["providerInstances"]["codex"]["config"].update(change)
            self.path.write_bytes(setup.encode(settings))
            with self.subTest(change=change), self.assertRaises(SystemExit):
                verify.check(self.folder.parent, "codex", expected)
        for provider in [None, {"driver": "pi"}, {"driver": "codex", "enabled": False},
                         {"driver": "codex", "config": {"customModels": [{"slug": setup.MODEL}]}}]:
            settings = json.loads(original)
            settings["providerInstances"] = {"codex": provider} if provider else {}
            self.path.write_bytes(setup.encode(settings))
            with self.subTest(provider=provider), self.assertRaises(SystemExit):
                verify.check(self.folder.parent, "codex")
        settings = json.loads(original)
        settings["providerModelPreferences"]["codex"]["hiddenModels"] = [setup.MODEL]
        self.path.write_bytes(setup.encode(settings))
        with self.assertRaises(SystemExit):
            verify.check(self.folder.parent, "codex")
        self.path.write_bytes(original)
        for change in [{"models": [model, model]}, {"models": [{**model, "isCustom": True}]},
                       {"enabled": False}, {"installed": False}, {"status": "error"}, {"instanceId": "wrong"}]:
            path.write_bytes(setup.encode({**cache, **change}))
            with self.subTest(change=change), self.assertRaises(SystemExit):
                verify.check(self.folder.parent, "codex")

    def test_codex_probe_rejects_project_temp_directories(self):
        project = self.root / "project"
        project.mkdir()
        (project / "AGENTS.md").touch()
        with patch.object(tempfile, "tempdir", str(project)), self.assertRaises(SystemExit):
            self.invoke("--apply")
        self.codex.assert_not_called()
        self.assertFalse(self.folder.exists())

    def test_verifier_rejects_reused_or_ambiguous_projects_before_a_turn(self):
        link = self.root / "link"
        link.symlink_to(self.home, target_is_directory=True)
        (self.home / "private.txt").touch()
        (self.home / ".git").mkdir()
        project = self.root / "project"
        project.mkdir()
        (project / "AGENTS.md").touch()
        shared = self.root / "shared"
        shared.mkdir()
        shared.chmod(0o777)
        with patch.object(subprocess, "run") as cli:
            for path in ["existing-id", ".", self.home, link, link / "child", self.root,
                         self.home / "new", project / "new", shared / "new"]:
                with self.subTest(path=path), self.assertRaises(SystemExit):
                    verify.verify(self.folder.parent, "codex", "t3", path)
            cli.assert_not_called()
            cli.return_value = result("Unarchived project other (TA Skills setup check) at another path.")
            with self.assertRaises(SystemExit):
                verify.verify(self.folder.parent, "codex", "t3", self.root / "fresh")
            self.assertEqual(cli.call_count, 1)

    def test_live_check_reads_actual_thread_without_forcing_selection(self):
        self.invoke("--apply")
        selection = json.loads(self.path.read_bytes())["defaultModelSelection"]
        def added(project):
            return result(f"Added project new-id (TA Skills setup check) at {project}.\n")
        project = self.root / "new folder"
        reply = result(json.dumps({"status": "completed", "threadId": "test", "reply": "T3_marker"}))
        with patch.object(verify.secrets, "token_hex", return_value="marker"), \
             patch.object(subprocess, "run", side_effect=[added(project), reply, result(json.dumps(selection))]) as cli:
            verify.verify(self.folder.parent, "codex", "t3", project)
            self.assertEqual(project.stat().st_mode & 0o777, 0o700)
            self.assertEqual(cli.call_args_list[0].args[0][1:4], ["project", "add", str(project)])
            start = cli.call_args_list[1].args[0]
            self.assertEqual(start[1:4], ["thread", "start", "new-id"])
            self.assertFalse({"--model", "--provider", "--option", "--effort"}.intersection(start))
            self.assertIn("configure", cli.call_args.args[0])
        selection["options"][0]["value"] = "high"
        project = self.root / "another"
        with patch.object(verify.secrets, "token_hex", return_value="marker"), \
             patch.object(subprocess, "run", side_effect=[added(project), reply, result(json.dumps(selection))]), \
             self.assertRaises(SystemExit):
            verify.verify(self.folder.parent, "codex", "t3", project)
