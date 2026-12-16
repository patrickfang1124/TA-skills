"""Count how often each TA skill was used, from Codex's own local chat records.

Codex keeps a record of each chat on this machine. This script looks only for
the moments a TA skill's instructions file was opened, and counts chats per
skill. It never prints chat text, file paths, customer names or anything else
from a chat.

Run: python3 usage.py [--days 30]
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

HOME = Path.home()
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PLUGIN_ROOT / "skills/report-problem/scripts"))
try:
    import environment  # noqa: E402  (the sibling skill knows where reports go)
except ImportError:     # counting still works when that skill's folder cannot be read
    environment = None


def file_day(path):
    """The day a chat record was made: from its sessions/YYYY/MM/DD folder, else its file date."""
    try:
        year, month, day = (int(part) for part in path.parts[-4:-1])
        return datetime.date(year, month, day)
    except ValueError:
        return datetime.date.fromtimestamp(path.stat().st_mtime)


def record_day(entry, fallback):
    """The local day of one chat record, from its timestamp; the chat's start day when it has none."""
    stamp = entry.get("timestamp")
    if isinstance(stamp, str):
        try:
            text = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], stamp.replace("Z", "+00:00"), count=1)
            return datetime.datetime.fromisoformat(text).astimezone().date()
        except ValueError:
            pass
    return fallback


def bundled_skills():
    return sorted(path.name for path in (PLUGIN_ROOT / "skills").iterdir() if (path / "SKILL.md").exists())


def count(days=30, today=None):
    """Return (first day, last day, {skill: number of chats}, number of chats using any skill)."""
    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    plugin = manifest["name"]
    bundled = set(bundled_skills())
    # An installed skill is opened from .../<plugin>/<version>/skills/<skill>/SKILL.md
    where = re.escape(plugin) + r"[/\\]+[\w.\-]+[/\\]+skills[/\\]+([a-z0-9-]+)[/\\]+SKILL\.md"
    opened = re.compile(where)
    called = re.compile(r"<skill>(?:\\n|\s)*<name>[^<]*</name>(?:\\n|\s)*<path>[^<]*?" + where + r"</path>")
    today = today or datetime.date.today()
    first = today - datetime.timedelta(days=days - 1)
    sessions = Path(os.environ.get("CODEX_HOME") or HOME / ".codex") / "sessions"
    per_skill, chats = {}, 0
    for record in sessions.rglob("rollout-*.jsonl") if sessions.exists() else []:
        started = file_day(record)
        if started > today:
            continue
        used = set()
        with open(record, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if "SKILL.md" not in line or plugin not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                payload = entry.get("payload") if isinstance(entry.get("payload"), dict) else {}
                if entry.get("type") != "response_item":
                    continue
                # A chat can be resumed weeks later, so each use is dated by its own record.
                if not first <= record_day(entry, started) <= today:
                    continue
                if payload.get("type") in ("custom_tool_call", "function_call", "local_shell_call"):
                    found = opened.findall(line)              # the model opened the skill's file
                elif payload.get("role") == "user":
                    # Codex records a skill called by name as a block that starts with <skill> and
                    # gives its <path>. A path the user merely types or pastes is not a use.
                    found = called.findall(json.dumps(payload.get("content")))
                else:
                    continue
                # Only this plugin's skill names are ever reported, never other text from a chat.
                used.update(name for name in found if name in bundled)
        chats += bool(used)
        for skill in used:
            per_skill[skill] = per_skill.get(skill, 0) + 1
    return first, today, per_skill, chats


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=30)
    days = max(1, parser.parse_args().days)
    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    first, last, per_skill, chats = count(days)
    bundled = bundled_skills()
    preferences = [name for name in bundled if (HOME / ".ta-skills" / (name + ".md")).exists()]

    print(f"## TA Skills usage, {first} to {last} ({days} days)")
    print()
    print(f"- **Plugin:** {manifest['name']} {manifest['version']}")
    print(f"- **Recorded chats with a TA skill:** {chats}")
    print()
    print("| Skill | Chats |")
    print("| --- | --- |")
    for skill, number in sorted(per_skill.items(), key=lambda item: (-item[1], item[0])):
        print(f"| {skill} | {number} |")
    unused = [skill for skill in bundled if skill not in per_skill]
    print()
    print("- **No recorded use in this period:** " + (", ".join(unused) or "none"))
    print("- **Skills with a personal preference file:** " + (", ".join(preferences) or "none"))
    print()
    repository = environment.collect()[1] if environment else None
    print("Send the summary to (not part of the summary): " + (repository or "unknown"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
