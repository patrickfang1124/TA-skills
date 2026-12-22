"""Preview the TA configuration, then test Astra before applying it to an idle T3."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile

MODEL = "gpt-6.3-astra"
OPUS = "anthropic.claude-opus-5-5"
ORIGIN = "https://ai-gateway.zende.sk"
MAC_CODEX = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex")
PRIVACY = {"OTEL_SDK_DISABLED": "true", "DO_NOT_TRACK": "1"}
CLIENT = {
    "effortDisplay": "label", "followUpBehavior": "steer", "showSkillsInSlashMenu": True,
    "toolCallVisibility": "showAll", "wordWrap": True, "diffLayout": "stacked", "diffFilesCollapsed": True,
    "chatWidth": "comfortable", "sideThreadOpenTarget": "panel", "panelAnimationDurationMs": 0,
    "sidebarProjectGroupingMode": "repository", "sidebarProjectSortOrder": "updated_at",
    "sidebarThreadSortOrder": "updated_at", "sidebarWorkingShelfEnabled": True,
    "fontSizeInterface": 16, "fontSizePrompt": 14, "fontSizeCode": 13, "fontSizeTerminal": 12,
}
INSTANCE_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


def launch_args(provider, aigw=None, env_key=False):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", provider) or provider in {"openai", "openai_token_sharing"}:
        raise SystemExit("Expected a verified provider ID.")
    args = ["-c", "model_provider=" + provider]
    if aigw or env_key:
        if aigw:
            if not aigw.is_absolute() or not aigw.is_file() or not os.access(aigw, os.X_OK):
                raise SystemExit("Use the approved absolute path to aigw.")
            auth = ('auth={command=' + json.dumps(str(aigw), ensure_ascii=False) +
                    ',args=["--url","' + ORIGIN + '","token"],timeout_ms=30000,refresh_interval_ms=300000}')
        else:
            if not os.environ.get("CODEX_OPENAI_API_KEY", "").strip():
                raise SystemExit("Check the approved Gateway environment key before setup.")
            auth = 'env_key="CODEX_OPENAI_API_KEY"'
        args += ["-c", "model_providers." + provider + '={name="Zendesk AI Gateway",base_url="' +
                 ORIGIN + '/openai/v1",wire_api="responses",supports_websockets=false,' +
                 'capabilities={remote_compaction="unsupported"},' + auth + '}']
    for setting in ("analytics.enabled=false", "feedback.enabled=false", "otel.exporter=none", "otel.trace_exporter=none"):
        args += ["-c", setting]
    return args


def astra(data):
    entries = [m for m in data["models"] if m["slug"] == MODEL]
    if len(entries) != 1 or entries[0].get("visibility") != "list" or entries[0].get("supported_in_api") is not True:
        raise SystemExit("Astra 6.3 is missing, hidden, disabled or duplicated. Check the build and approved catalog.")
    return entries[0]


def persistent(model):
    levels = [v for v in model["supported_reasoning_levels"] if v["effort"] == "persistent"]
    if len(levels) != 1:
        raise SystemExit("This Codex build or catalog does not offer a unique Persistent option for Astra 6.3.")
    return levels[0]


def catalog_copy(catalog, native):
    """Only add a native option to a T3-specific copy of a verified older picker."""
    entry = astra(catalog)
    level = persistent(astra(native))
    if any(v["effort"] == "persistent" for v in entry["supported_reasoning_levels"]):
        persistent(entry)
        return None
    entry["supported_reasoning_levels"].append(level)
    return encode(catalog)


def check_provider(settings, instance):
    provider = settings.get("providerInstances", {}).get(instance, {})
    config = provider.get("config", {})
    if instance in settings.get("providers", {}) and not config:
        raise SystemExit("Legacy T3 provider. Inspect it and let T3 migrate it before setup.")
    if (provider.get("driver") != "codex" or provider.get("enabled") is False
            or config.get("enabled") is False or config.get("shadowHomePath")
            or any(m["slug"] == MODEL for m in config.get("customModels", []))
            or MODEL in settings.get("providerModelPreferences", {}).get(instance, {}).get("hiddenModels", [])):
        raise SystemExit("Check the selected Codex provider, its visibility and custom models.")
    for item in provider.get("environment", []):
        if (item.get("sensitive") or item.get("valueRedacted")
                or item["name"] in {"CODEX_HOME", "T3CODE_CODEX_LAUNCH_ARGS", "OPENAI_BASE_URL"}
                or item["name"].endswith(("_API_KEY", "_TOKEN"))):
            raise SystemExit("Check conflicting provider credentials or launch overrides before setup.")
    return provider


def route_id(config):
    fields = [config[k] for k in ("setupMode", "binaryPath", "homePath", "launchArgs")]
    return hashlib.sha256(encode(fields)).hexdigest()


def configure(settings, client, binary, home, args, instance, *, auto=False, opus=False, resume=False, layout=False):
    settings.setdefault("providerInstances", {}).setdefault(instance, {"driver": "codex"})
    provider = check_provider(settings, instance)
    config = provider.setdefault("config", {})
    wanted = {"setupMode": "existing", "binaryPath": str(binary), "homePath": str(home),
              "launchArgs": shlex.join(args)}
    if (provider.get("displayName") not in (None, "Codex", "Codex (Zendesk Gateway)")
            or provider.get("binaryPath") not in (None, "", str(binary))
            or any(config.get(k) and config[k] != v for k, v in wanted.items())):
        raise SystemExit("Conflicting T3 provider. Leave it intact and preview a separate allowed instance.")
    env = provider.setdefault("environment", [])
    for name, value in PRIVACY.items():
        matches = [v for v in env if v["name"] == name]
        if not matches:
            env.append({"name": name, "value": value, "sensitive": False})
        elif len(matches) != 1 or matches[0].get("value") != value:
            raise SystemExit("Conflicting provider environment. Leave the existing instance intact.")
    provider.update(enabled=True, displayName="Codex (Zendesk Gateway)")
    config.update(wanted)
    prefs = settings.setdefault("providerModelPreferences", {}).setdefault(instance, {})
    order = [MODEL]
    if opus and OPUS not in prefs.get("hiddenModels", []):
        order.append(OPUS)
    prefs["modelOrder"] = order + [m for m in prefs.get("modelOrder", []) if m not in order]
    selected = settings.get("defaultModelSelection") or {}
    if selected.get("instanceId") != instance or selected.get("model") != MODEL:
        selected = {"instanceId": instance, "model": MODEL}
    other = [v for v in selected.get("options", []) if v["id"] != "reasoningEffort"]
    selected["options"] = [{"id": "reasoningEffort", "value": "persistent"}, *other]
    settings["defaultModelSelection"] = selected
    if layout:
        settings["idleCompaction"] = "onReturn"
        client.update(CLIENT)
    if auto:
        settings["defaultRuntimeMode"] = "auto"
    else:
        settings.setdefault("defaultRuntimeMode", "approval-required")
    if resume:
        settings.update(snoozeLimitedThreads=True, autoResumeLimitedThreads=True)


def check_workspace(folder):
    if any((parent / marker).exists() for parent in folder.resolve().parents
           for marker in (".git", "AGENTS.md", "AGENTS.override.md")):
        raise SystemExit("Use a private working folder and TMPDIR outside repositories and project instructions.")


def run_codex(binary, home, args, cwd):
    return subprocess.run([str(binary), *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=120, env={**os.environ, **PRIVACY, "CODEX_HOME": str(home)})


def probe(binary, home, args, provider, cwd):
    result = run_codex(binary, home, ["app-server", "--print-startup-config", *args], cwd)
    if result.returncode:
        raise SystemExit("The selected Codex app server rejected these settings.")
    result = run_codex(binary, home, ["debug", "models", *args], cwd)
    if result.returncode:
        raise SystemExit("Cannot read the effective Codex picker.")
    persistent(astra(json.loads(result.stdout)))
    marker = "T3_" + secrets.token_hex(8)
    result = run_codex(binary, home, ["exec", "--ephemeral", "--skip-git-repo-check", "--color", "never",
                                     "--sandbox", "read-only", "--model", MODEL, *args,
                                     "-c", "model_reasoning_effort=persistent",
                                     "Reply only with " + marker + ". Do not use tools."], cwd)
    expected = {"model: " + MODEL, "provider: " + provider, "reasoning effort: persistent"}
    if result.returncode or result.stdout.strip() != marker or not expected.issubset(result.stderr.splitlines()):
        status = re.search(r"(?:status|HTTP)[ :]+(401|403|404|429|5\d\d)\b", result.stderr)
        reason = "HTTP " + status[1] if status else "check sign-in, route, model, effort and reply"
        raise SystemExit("Astra Persistent test failed. " + reason + ".")
    print("Codex verified the requested Gateway provider, Astra 6.3, Persistent and the exact reply.")


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def read(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise SystemExit("Expected a regular file. Check " + path.name)
    return path.read_bytes() if path.exists() else None


def replace(path, before, after):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        staged.write(after)
    try:
        if read(path) != before:
            raise SystemExit(path.name + " changed. Inspect it again.")
        os.replace(staged.name, path)
    finally:
        Path(staged.name).unlink(missing_ok=True)


def save(folder, changes):
    if (folder / "server-runtime.json").exists():
        raise SystemExit("T3 is running or has a runtime record. Stop it normally before applying changes.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for path, (before, _) in changes.items():
        if before is not None:
            backup = path.with_name(path.name + ".before-ta-" + stamp)
            with backup.open("xb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(before)
            print("Backup:", backup.name)
    written = []
    try:
        for path, (before, after) in changes.items():
            replace(path, before, after)
            written.append(path)
    except BaseException:
        for path in reversed(written):
            before, after = changes[path]
            if read(path) == after:
                if before is None:
                    path.unlink()
                else:
                    replace(path, after, before)
        raise
    print("Saved the T3 settings. Start T3 and verify a new thread.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    routes = parser.add_mutually_exclusive_group(required=True)
    routes.add_argument("--provider", help="Existing verified Gateway provider in the base Codex config")
    routes.add_argument("--aigw", type=Path, help="Absolute path to the approved Gateway helper")
    routes.add_argument("--gateway-env", action="store_true", help="Use an approved Gateway environment key by name")
    parser.add_argument("--codex", type=Path, help="Existing trusted Codex executable")
    parser.add_argument("--instance", default="codex", help="T3 instance ID")
    parser.add_argument("--catalog", type=Path, help="Verified user-owned older Gateway picker to copy for T3")
    parser.add_argument("--auto", action="store_true", help="Also select Auto permissions if specifically approved")
    parser.add_argument("--resume-limited", action="store_true", help="Snooze and resume rate-limited threads if approved")
    parser.add_argument("--layout", action="store_true", help="Match Patrick's interface and compaction preferences")
    parser.add_argument("--opus", action="store_true", help="Order a verified Opus 5.5 route after Astra")
    parser.add_argument("--apply", action="store_true", help="Test the route, back up and apply the preview")
    options = parser.parse_args()
    if not INSTANCE_ID.fullmatch(options.instance) or os.environ.get("T3CODE_CODEX_LAUNCH_ARGS"):
        raise SystemExit("Check the T3 instance ID and launch argument overrides.")
    binary = options.codex or (MAC_CODEX if MAC_CODEX.is_file() else Path(shutil.which("codex") or ""))
    if not binary.is_absolute() or not binary.is_file() or not os.access(binary, os.X_OK):
        raise SystemExit("Cannot find Codex. Specify the trusted executable with --codex.")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser().absolute()
    base = Path(os.environ.get("T3CODE_HOME") or Path.home() / ".t3").expanduser().absolute()
    folder = base / "userdata"
    if not home.is_dir() or base.is_symlink() or folder.is_symlink():
        raise SystemExit("Check the Codex home and use the real T3 data directory.")
    provider = options.provider or "ta-astra"
    args = launch_args(provider, options.aigw, options.gateway_env)
    changes = {}
    files = [folder / "settings.json", folder / "client-settings.json"]
    original = [read(path) for path in files]
    data = [json.loads(value) if value is not None else {} for value in original]
    with tempfile.TemporaryDirectory() as work:
        empty = Path(work) / "probe"
        check_workspace(empty)
        empty.mkdir(mode=0o700)
        result = run_codex(binary, home, ["debug", "models", "--bundled"], work)
        if result.returncode:
            raise SystemExit("Cannot check the selected Codex build.")
        native = json.loads(result.stdout)
        persistent(astra(native))
        trial = args.copy()
        if options.catalog:
            copy = catalog_copy(json.loads(read(options.catalog)), native)
            target = folder / "ta-astra-models.json"
            override = ["-c", "model_catalog_json=" + json.dumps(str(target), ensure_ascii=False)]
            previous = data[0].get("providerInstances", {}).get(options.instance, {}).get("config", {})
            if copy:
                existing = read(target)
                if existing is None:
                    changes[target] = (None, copy)
                elif existing != copy:
                    raise SystemExit("The T3 catalog copy differs. Inspect it before refreshing.")
                if previous.get("launchArgs") == shlex.join(args):
                    previous["launchArgs"] = shlex.join(args + override)
                args += override
                temp = Path(work) / "models.json"
                temp.write_bytes(copy)
                trial += ["-c", "model_catalog_json=" + json.dumps(str(temp), ensure_ascii=False)]
            elif previous.get("launchArgs") == shlex.join(args + override):
                print("The approved picker now includes Persistent. Retire the T3 override and keep its file.")
                previous["launchArgs"] = shlex.join(args)
        configure(*data, binary, home, args, options.instance, auto=options.auto, opus=options.opus,
                  resume=options.resume_limited, layout=options.layout)
        for path, before, value in zip(files, original, data):
            if (json.loads(before) if before is not None else {}) != value:
                changes[path] = (before, encode(value))
        print("T3 instance:", options.instance, "Gateway provider:", provider, "Astra 6.3 default: persistent")
        print("T3 permissions:", data[0]["defaultRuntimeMode"])
        print("Automatic resume:", "requested" if options.resume_limited else "unchanged")
        if options.layout:
            print("Interface preferences:", json.dumps(CLIENT), "compaction on return")
        print("Files to change:", ", ".join(p.name for p in changes) or "none")
        if not options.apply:
            print("Preview only. No settings changed or model request sent.")
            return
        if changes and (folder / "server-runtime.json").exists():
            raise SystemExit("Save work and quit T3 normally before applying changes.")
        probe(binary, home, trial, provider, empty)
    if changes:
        save(folder, changes)
    print("Pass to the verifier: --expect-route", route_id(data[0]["providerInstances"][options.instance]["config"]))


if __name__ == "__main__":
    try:
        main()
    except subprocess.TimeoutExpired:
        sys.exit("Codex timed out. Check network access and local sign-in.")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        sys.exit(f"T3 setup failed ({type(error).__name__}). Check the selected files and backups.")
