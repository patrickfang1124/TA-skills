"""Print the setup details a problem report needs.

Reads only version numbers, tool availability and where the plugin came from.
It never prints credentials, file contents or the user's name.

Run: python3 environment.py
"""
import json
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
MAC_APP = Path("/Applications/ChatGPT.app/Contents")
MAC_CODEX = MAC_APP / "Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"


def tidy(path):
    """Show a path without the user's home folder name."""
    try:
        inside = Path(path).relative_to(HOME).as_posix()
    except ValueError:
        return str(path)
    return "~" if inside == "." else "~/" + inside


def without_credentials(url):
    """Drop a user name or token before the host, and anything after ? or #."""
    return re.sub(r"[?#].*$", "", re.sub(r"(?<=://)[^/@]+@", "", url.strip()))


def shown_source(source):
    """How the install source appears in a report: a Git address, or no detail for a local folder."""
    source = without_credentials(source)
    if source.lower().startswith("file:"):
        return "a local folder"
    if "://" in source or re.fullmatch(r"[^/@:\s]+@[^:/\s]+:\S+", source) or re.fullmatch(r"[\w.-]+/[\w.-]+", source):
        return source
    return "a local folder"


def web_address(source):
    """Turn a Git source into the repository's web address, when it has one."""
    source = re.sub(r"[?#].*$", "", source.strip())
    if re.fullmatch(r"[\w.-]+/[\w.-]+", source):
        return "https://github.com/" + source
    found = (re.fullmatch(r"https?://(?:[^/@]+@)?([^/]+)/(.+?)(?:\.git)?/?", source)
             or re.fullmatch(r"ssh://(?:[^/@]+@)?([^/:]+)(?::\d+)?/(.+?)(?:\.git)?/?", source)
             or re.fullmatch(r"[^/@:]+@([^:/]+):(.+?)(?:\.git)?/?", source))
    if found and "/" in found.group(2):
        return f"https://{found.group(1)}/{found.group(2)}"
    return None


def read_config(text):
    """Return ({top-level key: value}, {table name: {key: value}}) for simple string values."""
    top, tables, current = {}, {}, None
    for line in text.splitlines():
        line = line.strip()
        header = re.fullmatch(r"\[([^\]]+)\]\s*(?:#.*)?", line)
        if header:
            current = tables.setdefault(header.group(1).replace('"', "").replace("'", ""), {})
            continue
        pair = re.fullmatch(r"""([\w.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')\s*(?:#.*)?""", line)
        if pair:
            (top if current is None else current)[pair.group(1)] = pair.group(2) if pair.group(2) is not None else pair.group(3)
    return top, tables


def codex_version():
    program = shutil.which("codex") or (str(MAC_CODEX) if MAC_CODEX.exists() else None)
    if not program:
        return "not found"
    try:
        done = subprocess.run([program, "--version"], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=15)
        return done.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def revision(codex_home, marketplace, recorded):
    """The commit of the marketplace copy Codex keeps, with its date."""
    checkout = codex_home / ".tmp/marketplaces" / marketplace
    if shutil.which("git") and (checkout / ".git").exists():
        try:
            done = subprocess.run(["git", "-C", str(checkout), "log", "-1", "--format=%h (%cs)"],
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=15)
            if done.stdout.strip():
                return done.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return recorded or "unknown"


def app_version():
    try:
        with open(MAC_APP / "Info.plist", "rb") as handle:
            return plistlib.load(handle).get("CFBundleShortVersionString")
    except (OSError, plistlib.InvalidFileException):
        return None


def collect():
    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    codex_home = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
    config_file = codex_home / "config.toml"
    top, tables = read_config(config_file.read_text(encoding="utf-8")) if config_file.exists() else ({}, {})

    # An installed copy lives at <codex home>/plugins/cache/<marketplace>/<plugin>/<version>.
    cache = PLUGIN_ROOT.parent.parent
    source = tables.get(f"marketplaces.{cache.name}", {}) if cache.parent.name == "cache" else {}
    repository = manifest.get("repository") or (web_address(source["source"]) if source.get("source") else None)

    system = platform.system()
    release = platform.mac_ver()[0] if system == "Darwin" else platform.release()
    # Only this plugin's skills: any other file in that folder could be named after a customer.
    bundled = sorted(path.name for path in (PLUGIN_ROOT / "skills").iterdir() if (path / "SKILL.md").exists())
    preferences = [name + ".md" for name in bundled if (HOME / ".ta-skills" / (name + ".md")).exists()]

    details = [
        ("Plugin", f"{manifest['name']} {manifest['version']}"),
        ("Installed at", "the Codex plugin cache ({}/{}/{})".format(cache.name, PLUGIN_ROOT.parent.name, PLUGIN_ROOT.name)
         if cache.parent.name == "cache" else "a local folder"),
        ("Installed from", shown_source(source["source"]) if source.get("source") else "unknown (not a Git install on this machine)"),
        ("Branch followed", source.get("ref", "the default branch" if source else "unknown")),
        ("Revision", revision(codex_home, cache.name, source.get("last_revision")) if source else "unknown"),
        ("Operating system", f"{'macOS' if system == 'Darwin' else system} {release} ({platform.machine()})"),
        ("Codex", codex_version()),
        ("ChatGPT app", app_version() or "unknown"),
        ("Default model in Codex settings", top.get("model", "unknown")),
        ("Python", platform.python_version()),
        ("git", "found" if shutil.which("git") else "not found"),
        ("GitHub CLI (gh)", "found" if shutil.which("gh") else "not found"),
        ("Personal preference files", ", ".join(preferences) or "none"),
    ]
    return details, repository


def main():
    details, repository = collect()
    for name, value in details:
        print(f"- **{name}:** {value}")
    print()
    print("Send the report to (not part of the report): " + (repository or "unknown"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
