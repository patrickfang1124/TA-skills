"""Verify the saved default and a real Persistent turn in a clean T3 project."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys

sys.dont_write_bytecode = True
from setup_t3 import INSTANCE_ID, MODEL, check_provider, check_workspace, route_id


def matches(selection, instance):
    return (selection.get("instanceId") == instance and selection.get("model") == MODEL
            and [v["value"] for v in selection.get("options", []) if v["id"] == "reasoningEffort"] == ["persistent"])


def check(base, instance, expected=None):
    if not INSTANCE_ID.fullmatch(instance) or os.environ.get("T3CODE_CODEX_LAUNCH_ARGS"):
        raise SystemExit("Check the T3 instance ID.")
    settings = json.loads((base / "userdata/settings.json").read_bytes())
    if not matches(settings["defaultModelSelection"], instance):
        raise SystemExit("T3's saved default is not the selected Astra 6.3 Persistent instance.")
    config = check_provider(settings, instance).get("config", {})
    args = shlex.split(config.get("launchArgs", ""))
    if (config.get("setupMode") != "existing" or not config.get("binaryPath") or not config.get("homePath")
            or len(args) < 2 or args[0] != "-c" or not re.fullmatch(r"model_provider=[A-Za-z0-9_-]+", args[1])
            or args[1] in {"model_provider=openai", "model_provider=openai_token_sharing"}
            or any(arg.startswith("model_provider=") for arg in args[2:])):
        raise SystemExit("The saved instance lacks the expected Codex Gateway launch settings.")
    if expected is not None and route_id(config) != expected:
        raise SystemExit("T3's saved launch settings differ from the tested route. Check the provider before a turn.")
    cache = json.loads((base / "caches" / (instance + ".json")).read_bytes())
    models = [m for m in cache["models"] if m["slug"] == MODEL]
    if (cache.get("status") != "ready" or cache.get("instanceId") != instance or cache.get("driver") != "codex"
            or not cache.get("enabled") or not cache.get("installed")
            or len(models) != 1 or models[0].get("isCustom") is not False):
        raise SystemExit("T3 hasn't reported a ready Codex instance with a single native Astra 6.3.")
    effort = [d for d in models[0]["capabilities"]["optionDescriptors"] if d["id"] == "reasoningEffort"]
    if len(effort) != 1 or [v["id"] for v in effort[0]["options"]].count("persistent") != 1:
        raise SystemExit("The cached Astra picker lacks a unique Persistent option.")
    print("Saved default and cached T3 picker match Astra 6.3 Persistent. Live access remains unverified.")


def verify(base, instance, cli, project):
    folder = Path(project)
    if (not folder.is_absolute() or folder.resolve() != folder or folder.exists()
            or folder.is_symlink() or folder.parent.stat().st_uid != os.getuid()
            or folder.parent.stat().st_mode & 0o022):
        raise SystemExit("Choose a new absolute folder under a private directory you own.")
    check_workspace(folder)
    folder.mkdir(mode=0o700)
    title = "TA Skills setup check"
    added = subprocess.run([cli, "project", "add", str(folder), "--title", title, "--base-dir", str(base)],
                           cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    match = re.fullmatch(r"Added project ([a-zA-Z0-9-]+) " + re.escape(f"({title}) at {folder}."),
                         added.stdout.strip())
    if added.returncode or not match or folder.resolve() != folder or any(folder.iterdir()):
        raise SystemExit("Could not confirm a new empty T3 project. No thread started.")

    def call(*args):
        result = subprocess.run([cli, "thread", *args, "--base-dir", str(base), "--json"],
                                cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
        if result.returncode:
            raise SystemExit("T3 thread check failed. Check the project, app, access and provider.")
        return json.loads(result.stdout)

    marker = "T3_" + secrets.token_hex(8)
    result = call("start", match[1], "Reply only with " + marker + ". Do not use tools.",
                  "--title", title, "--wait")
    if result.get("status") != "completed" or result.get("reply", "").strip() != marker:
        raise SystemExit("T3 did not complete the exact-reply test.")
    if not matches(call("configure", result["threadId"]), instance):
        raise SystemExit("T3 used a different instance, model or reasoning effort.")
    print("Verified a completed T3 turn on the selected Codex instance with Astra 6.3 and Persistent.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", default="codex")
    parser.add_argument("--t3", default="t3", help="Trusted T3 CLI")
    parser.add_argument("--expect-route", help="Launch settings fingerprint from the successful setup")
    parser.add_argument("--project", help="Create this new absolute folder and run a synthetic T3 turn")
    args = parser.parse_args()
    base = Path(os.environ.get("T3CODE_HOME") or Path.home() / ".t3").expanduser().absolute()
    try:
        if args.project and not args.expect_route:
            parser.error("--project requires --expect-route from setup_t3.py --apply")
        check(base, args.instance, args.expect_route)
        if args.project:
            verify(base, args.instance, args.t3, args.project)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Could not verify T3 ({type(error).__name__}). Check the CLI and wait for provider discovery.")
