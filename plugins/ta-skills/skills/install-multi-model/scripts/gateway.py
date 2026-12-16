"""Check Codex, test Gateway models, or set up a direct Astra CLI profile."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

MODEL = "gpt-6.3-astra"
OPUS = "anthropic.claude-opus-5-5"
PROFILE = "zendesk-astra"
ORIGIN = "https://ai-gateway.zende.sk"
BASE = ORIGIN + "/openai/v1"
KEY = "CODEX_OPENAI_API_KEY"


def codex():
    cli = shutil.which("codex")
    if cli:
        return cli
    mac = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex")
    if mac.is_file():
        return str(mac)
    raise SystemExit("Cannot find Codex. Check the installed app or CLI path.")


def bundled():
    result = subprocess.run([codex(), "debug", "models", "--bundled"], capture_output=True, timeout=20)
    if result.returncode:
        raise SystemExit("Cannot read the bundled Codex catalog. Check the CLI version and configuration.")
    return {m["slug"]: m for m in json.loads(result.stdout)["models"]
            if m.get("visibility") == "list" and m.get("supported_in_api")}


def profile(auth):
    if auth == "env":
        if not os.environ.get(KEY, "").strip():
            raise SystemExit(f"{KEY} is unavailable to this process.")
        credential = f'env_key = "{KEY}"'
    else:
        helper = shutil.which("aigw")
        if not helper:
            raise SystemExit("No aigw command found. Check Zendesk Gateway access or use an approved environment key.")
        credential = f"""
[model_providers.{PROFILE}.auth]
command = {json.dumps(str(Path(helper).absolute()), ensure_ascii=False)}
args = ["--url", "{ORIGIN}", "token"]
timeout_ms = 30000
refresh_interval_ms = 300000"""
    return f'''model = "{MODEL}"
model_provider = "{PROFILE}"
web_search = "disabled"

[model_providers.{PROFILE}]
name = "Zendesk AI Gateway (Astra)"
base_url = "{BASE}"
wire_api = "responses"
supports_websockets = false
{credential}

[model_providers.{PROFILE}.capabilities]
remote_compaction = "unsupported"
'''


def verify(provider, model, selected_profile=None, *, use_default=False):
    args = [codex(), "exec", "--ephemeral", "--skip-git-repo-check", "--color", "never",
            "--sandbox", "read-only"]
    if selected_profile:
        args += ["--profile", selected_profile]
    if not use_default:
        args += ["--model", model]
    marker = "GATEWAY_" + secrets.token_hex(6)
    with tempfile.TemporaryDirectory() as folder:
        prompt = "Reply only with " + marker + ". Do not use tools."
        if model == OPUS:
            (Path(folder) / "check.txt").write_text(marker, encoding="utf-8")
            prompt = ("Use the shell to read check.txt in the current folder. "
                      "Reply only with its exact contents. Do nothing else.")
        result = subprocess.run(args + [prompt],
                                cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, timeout=90)
    if result.returncode:
        status = re.search(r"(?:status|HTTP)[ :]+(401|403|404|429|5\d\d)\b", result.stderr)
        reason = "HTTP " + status[1] if status else "check sign-in, network and Codex configuration"
        raise SystemExit(model + " request failed. " + reason + ".")
    lines = {line.strip() for line in result.stderr.splitlines()}
    if f"model: {model}" not in lines or f"provider: {provider}" not in lines:
        raise SystemExit("Could not verify the selected model and provider in Codex output.")
    if result.stdout.strip() != marker:
        raise SystemExit("Codex did not return the expected test response.")
    print(f"Verified {model} via {provider} in Codex CLI. Exact reply received.", flush=True)


def install(home, content):
    path = home / (PROFILE + ".config.toml")
    if path.is_symlink() or (path.exists() and path.read_bytes() != content.encode()):
        raise SystemExit(f"Existing {path.name} differs or is a link. Left it untouched.")
    if path.exists():
        verify(PROFILE, MODEL, PROFILE, use_default=True)
        print("Existing profile verified without changes.")
        return
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(content.encode())
    try:
        verify(PROFILE, MODEL, PROFILE, use_default=True)
    except BaseException:
        if not path.is_symlink() and path.is_file() and path.read_bytes() == content.encode():
            path.unlink()
            print("Removed the new unverified profile.", file=sys.stderr)
        raise
    print(f"Created {path}. Start with codex --profile {PROFILE}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_subparsers(dest="action", required=True)
    mode.add_parser("check", help="Inspect local capabilities without a model request")
    test = mode.add_parser("verify", help="Test the inspected Gateway provider")
    test.add_argument("provider", help="Expected provider ID")
    test.add_argument("--profile", help="Optional Codex profile name")
    test.add_argument("--models", choices=("astra", "opus", "both"), required=True)
    mode.add_parser("profile", help="Create and verify the optional CLI profile").add_argument(
        "--auth", choices=("aigw", "env"), default="aigw")
    args = parser.parse_args()
    if args.action == "verify":
        for model in {"astra": [MODEL], "opus": [OPUS], "both": [MODEL, OPUS]}[args.models]:
            verify(args.provider, model, args.profile)
        return
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    if args.action == "check":
        print("Codex executable:", codex())
        subprocess.run([codex(), "--version"], check=True, timeout=10)
        print("aigw installed:", bool(shutil.which("aigw")))
        print(KEY, "present:", bool(os.environ.get(KEY, "").strip()))
        print("Profile already exists:", (home / (PROFILE + ".config.toml")).exists())
        print("Bundled Astra:", MODEL in bundled())
    else:
        if MODEL not in bundled():
            raise SystemExit("Check for an approved Codex build with GPT-6.3 Astra.")
        install(home, profile(args.auth))


if __name__ == "__main__":
    try:
        main()
    except subprocess.TimeoutExpired:
        sys.exit("Timed out. Check Gateway connectivity and complete sign-in before retrying.")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Codex check failed ({type(error).__name__}). Check permissions and the installed build.")
