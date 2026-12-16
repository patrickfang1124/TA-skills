#!/usr/bin/env python3
"""Read-only, bounded search of the user's local Codex chats.

Prints JSON: matching excerpts with their chat, line and time, plus a coverage
report. It never changes the chat files. When Codex's chat files cannot be
read, it says "not searched" instead of reporting zero matches.

A test keeps every copy of this file identical, so change all of them together.
Python 3.9 or newer, standard library only.
"""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from urllib.parse import quote

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python 3.9 always has zoneinfo
    ZoneInfo = None


def redact(text):
    text = re.sub(r"\b(?:sk-[A-Za-z0-9_-]{12,}|(?:ghp_|github_pat_|xox[baprs]-)[A-Za-z0-9_-]+)\b", "[REDACTED_SECRET]", text)
    text = re.sub(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b", "[REDACTED_SECRET]", text)
    text = re.sub(r"(?i)\bBearer\s+\S+", "Bearer [REDACTED_SECRET]", text)
    text = re.sub(r"""(?i)((?:api[_ -]?key|access[_ -]?token|client[_ -]?secret|password)["']?\s*[:=]\s*["']?)[^\s,;"']+""",
                  r"\1[REDACTED_SECRET]", text)
    text = re.sub(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", "[REDACTED_SECRET]", text, flags=re.S)
    text = re.sub(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "[REDACTED_SECRET]", text)
    text = re.sub(r"(?i)(\b(?:authorization\s*:\s*basic|(?:set-)?cookie\s*:)\s*)\S+", r"\1[REDACTED_SECRET]", text)
    text = re.sub(r"https?://[^/\s:@]+:[^/\s@]+@", "https://[REDACTED_SECRET]@", text)
    text = re.sub(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{40,}(?![A-Za-z0-9_-])", "[REDACTED_OPAQUE_VALUE]", text)
    return text


def subagent(source):
    return "subagent" in str(source).lower()


def parse_timestamp(value):
    """Return an aware datetime, or None. Safe on Python 3.9."""
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / (1000 if value > 1e11 else 1), timezone.utc)
        text = str(value).strip().replace("Z", "+00:00").replace("z", "+00:00")
        # Python 3.9 accepts only 3 or 6 fraction digits; pad or trim to 6.
        text = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], text, count=1)
        stamp = datetime.fromisoformat(text)
        return stamp if stamp.tzinfo is not None else None
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def text_content(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return text_content(value.get("content", value.get("text", "")))
    if isinstance(value, list):
        return "\n".join(text_content(x.get("text", "")) for x in value if isinstance(x, dict))
    return ""


def clean_text(text):
    if text.lstrip().startswith(("# AGENTS.md instructions", "<environment_context>", "<permissions instructions>")):
        return ""
    query = re.search(r"<user_query>(.*?)</user_query>", text, re.S)
    return query.group(1).strip() if query else text.strip()


def discover(codex_home, warnings):
    sources, seen = [], set()
    if not codex_home.is_dir():
        return None
    def number(path):
        found = re.search(r"(\d+)\.sqlite$", path.name)
        return int(found.group(1)) if found else 0

    databases = sorted(codex_home.glob("state_*.sqlite"), key=number, reverse=True)
    if databases:
        try:
            uri = "file:" + quote(str(databases[0].resolve()), safe="/") + "?mode=ro"
            with sqlite3.connect(uri, uri=True) as connection:
                for tid, path, source, title, first in connection.execute(
                        "SELECT id,rollout_path,source,title,first_user_message FROM threads"):
                    p = Path(path)
                    seen.add(p)
                    if not subagent(source):
                        sources.append((p, tid, title or "", first or ""))
        except (sqlite3.Error, OSError, TypeError) as error:
            warnings.append("Codex chat list unavailable, so chat files were read directly: " + type(error).__name__)
    for folder in (codex_home / "sessions", codex_home / "archived_sessions"):
        try:
            paths = list(folder.rglob("*.jsonl"))
        except OSError as error:
            warnings.append("Could not read " + folder.name + ": " + type(error).__name__)
            continue
        for path in paths:
            if path in seen:
                continue
            try:
                with path.open() as stream:
                    record = json.loads(next(stream))
                meta = record.get("payload") if isinstance(record, dict) else None
                if not isinstance(meta, dict) or record.get("type") != "session_meta":
                    warnings.append("Unsupported chat file: " + path.name)
                elif not subagent(meta.get("source")):
                    sources.append((path, meta.get("id", meta.get("session_id", path.stem)), "", ""))
            except (OSError, ValueError, StopIteration) as error:
                warnings.append("Unreadable chat file: " + path.name + " (" + type(error).__name__ + ")")
    return sources


def messages(path, stats, include_assistant):
    roles = {"user", "assistant"} if include_assistant else {"user"}
    with path.open("rb") as stream:
        for line_number, raw in enumerate(stream, 1):
            if b'"role"' not in raw and b'"user_message"' not in raw:
                continue
            try:
                record = json.loads(raw)
            except (ValueError, UnicodeError):
                stats["malformed_message_records"] += 1
                continue
            payload = record.get("payload", record) if isinstance(record, dict) else None
            if not isinstance(payload, dict):
                stats["unsupported_message_records"] += 1
                continue
            role = payload.get("role")
            if payload.get("type") == "user_message":
                role = "user"
                content = payload.get("message", "")
            else:
                content = payload.get("content", payload.get("message", ""))
            if role not in roles:
                continue
            text = text_content(content)
            if not text:
                stats["unsupported_message_records"] += 1
                continue
            yield line_number, role, record.get("timestamp", payload.get("timestamp")), text


def local_zone(name):
    if name:
        if ZoneInfo is None:
            raise ValueError("this Python cannot read time zone names; leave --timezone out")
        return ZoneInfo(name)
    return datetime.now().astimezone().tzinfo


def search(args):
    zone = local_zone(args.timezone)
    queries = [q.strip() for q in args.query if q.strip()]
    matcher = re.compile("|".join(r"(?<!\w)" + re.escape(q) + r"(?!\w)" for q in queries), re.I) if queries else None
    since = date.fromisoformat(args.since) if args.since else None
    through = date.fromisoformat(args.through) if args.through else None
    if since and through and since > through:
        raise ValueError("since must not be after through")
    if not matcher and not (since and through):
        raise ValueError("provide a query or both since and through")
    period = {"since": args.since, "through": args.through, "timezone": str(zone)}
    warnings = []
    sources = discover(Path(args.codex_home), warnings)
    if not sources:
        reason = "no Codex chat folder at " + args.codex_home if sources is None else "no readable Codex chats found"
        return {"searched": False, "not_searched_reason": reason, "queries": queries, "period": period,
                "warnings": warnings, "total_matches": 0, "matches": [], "total_undated_matches": 0,
                "undated_matches": []}
    stats = {"chats_found": len(sources), "chats_scanned": 0, "chats_skipped_by_scope": 0, "unreadable_chats": 0,
             "malformed_message_records": 0, "unsupported_message_records": 0, "duplicates_removed": 0}
    matches, undated, seen = [], [], set()
    for path, tid, title, first in sources:
        if args.scope == "titles" and (not matcher or not matcher.search(title + "\n" + first)):
            stats["chats_skipped_by_scope"] += 1
            continue
        try:
            for line, role, stamp, content in messages(path, stats, args.include_assistant):
                text = clean_text(content)
                if not text:
                    continue
                if matcher and not matcher.search(text):
                    continue
                dt = parse_timestamp(stamp)
                # With no explicit zone, use the machine's offset on the work date.
                local_date = dt.astimezone(zone if args.timezone else None).date() if dt else None
                if local_date and ((since and local_date < since) or (through and local_date > through)):
                    continue
                fingerprint = hashlib.sha256((role + "\n" + str(stamp or "") + "\n" + " ".join(text.split())).encode()).digest()
                if fingerprint in seen:
                    stats["duplicates_removed"] += 1
                    continue
                seen.add(fingerprint)
                # Redact the whole message before clipping, so clipping cannot expose part of a secret.
                safe = redact(text)
                safe_match = matcher.search(safe) if matcher else None
                start = max(0, (safe_match.start() if safe_match else 0) - 100)
                result = {"thread_id": tid, "path": str(path), "line": line, "role": role,
                          "timestamp": dt.isoformat() if dt else None,
                          "local_date": str(local_date) if local_date else None,
                          "excerpt": " ".join(safe[start:start + 650].split())}
                (undated if (since or through) and dt is None else matches).append(result)
            stats["chats_scanned"] += 1
        except OSError as error:
            stats["unreadable_chats"] += 1
            warnings.append("Unreadable chat: " + path.name + " (" + type(error).__name__ + ")")
    if stats["malformed_message_records"] or stats["unsupported_message_records"]:
        warnings.append("Some message records could not be read; see the coverage counts.")
    if args.scope == "titles":
        warnings.append("Title search is incomplete: it skips chats whose title and first message do not match.")
    if undated:
        warnings.append("Undated matches have no known work date. Do not assign them to the period from file dates.")
    if not stats["chats_scanned"] and stats["unreadable_chats"]:
        return {"searched": False, "not_searched_reason": "No selected chat files could be read.",
                "queries": queries, "period": period, "coverage": stats, "warnings": warnings,
                "total_matches": 0, "matches": [], "total_undated_matches": 0, "undated_matches": []}
    earliest = datetime.min.replace(tzinfo=timezone.utc)
    matches.sort(key=lambda x: parse_timestamp(x["timestamp"]) or earliest, reverse=True)
    if len(matches) > args.limit or len(undated) > args.limit:
        warnings.append("Only the {} newest matches are shown out of {}. This is a partial result: "
                        "narrow the search with --query, or raise --limit.".format(args.limit, len(matches)))
    return {"searched": True, "queries": queries, "scope": args.scope, "period": period, "coverage": stats,
            "warnings": warnings, "total_matches": len(matches), "matches": matches[:args.limit],
            "truncated": len(matches) > args.limit or len(undated) > args.limit,
            "total_undated_matches": len(undated), "undated_matches": undated[:args.limit]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--query", action="append", default=[], help="a name or alias; repeat for each one")
    parser.add_argument("--since", help="first local date, YYYY-MM-DD")
    parser.add_argument("--through", help="last local date, YYYY-MM-DD")
    parser.add_argument("--timezone", help="time zone name such as Europe/Dublin; defaults to this computer's")
    parser.add_argument("--scope", choices=("all", "titles"), default="all")
    parser.add_argument("--include-assistant", action="store_true")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--codex-home", default=os.environ.get("CODEX_HOME") or str(Path.home() / ".codex"),
                        help="defaults to CODEX_HOME when it is set, so the search stays in the profile in use")
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("limit must be positive")
    try:
        result = search(args)
    except (ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
