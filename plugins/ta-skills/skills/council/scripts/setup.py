#!/usr/bin/env python3
"""Install this council package for a supported assistant (Python 3.9+, stdlib)."""
import argparse
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import sys
import tempfile
from uuid import uuid4

FILES = (
    "SKILL.md", "START-HERE.md", "agents/openai.yaml",
    "references/setup.md", "references/hosts.md", "references/zendesk-gateway.md", "references/resume.md",
    "scripts/setup.py", "scripts/codex_member.py", "scripts/claude_member.py", "scripts/gateway_member.py",
)
ROOTS = {
    "codex": (".agents/skills", ".codex/skills"),
    "claude": (".claude/skills",),
    "copilot": (".copilot/skills", ".claude/skills"),
    "local": (".copilot/skills", ".agents/skills", ".claude/skills"),
    "cursor": (".cursor/skills", ".agents/skills", ".claude/skills", ".codex/skills"),
}
PROJECT_ROOTS = dict(ROOTS, copilot=(".github/skills", ".agents/skills", ".claude/skills"),
                     local=(".github/skills", ".agents/skills", ".claude/skills"))
INVOCATION = {
    "codex": "Use council to review ... (or select $council).",
    "claude": "/council",
    "copilot": "Select council from the / menu in the intended assistant.",
    "cursor": "Select council from the / menu.",
    "local": "Select council from the / menu in VS Code Local.",
}

class SetupError(Exception):
    pass

def emit(status, code=0, **values):
    print(json.dumps(dict(status=status, **values), ensure_ascii=True))
    return code

def name_surrogate(info):
    # Windows name-surrogate reparse tags include junctions; cloud placeholders do not.
    return bool(getattr(info, "st_reparse_tag", 0) & 0x20000000)

def no_links(path):
    for part in (path, *path.parents):
        if part.is_symlink():
            raise SetupError("symlink_path: use the verified real directory with --skills-dir.")
        try:
            if name_surrogate(part.lstat()):
                raise SetupError("junction_path: inspect the redirected directory and use a verified real root or native update.")
        except FileNotFoundError:
            pass

def no_extension_junctions(folder):
    pending = [folder]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                info = Path(entry.path).lstat()
                if stat.S_ISLNK(info.st_mode):
                    continue  # Ordinary extension symlinks are copied as links.
                if name_surrogate(info):
                    raise SetupError("junction_extension: inspect redirected extensions and use a verified native update.")
                if stat.S_ISDIR(info.st_mode):
                    pending.append(Path(entry.path))

def is_council(path):
    entry = path / "SKILL.md"
    if not entry.is_file():
        return False
    try:
        text = entry.read_text(encoding="utf-8")
    except UnicodeError:
        raise SetupError("invalid_package_encoding: SKILL.md must be valid UTF-8; obtain or restore a verified council package.")
    return bool(re.search(
        r"\A---\r?\n(?:(?!---\r?$).*\r?\n)*?name:\s*['\"]?council['\"]?\s*$",
        text, re.M))

def source_files(source):
    content = {}
    for name in FILES:
        file = source / name
        no_links(file)
        if not file.is_file() or not file.stat().st_size:
            raise SetupError("incomplete_package: missing or empty " + name)
        content[name] = file.read_bytes()
    if not is_council(source):
        raise SetupError("invalid_package: expected the council SKILL.md frontmatter.")
    return content

def package_fingerprint(content):
    digest = hashlib.sha256(b"council-package-v1\0")
    for name, data in sorted(content.items()):
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()

def checkpoint_context(target, dest, content, project=None, source=None):
    home = Path.home().resolve()
    if sys.platform == "darwin":
        default_root, variable, app = home / "Library/Application Support", None, "Council"
    elif sys.platform == "win32":
        default_root, variable, app = home / "AppData/Local", "LOCALAPPDATA", "Council"
    else:
        default_root, variable, app = home / ".local/state", "XDG_STATE_HOME", "council"
    workspace = (project if project is not None else Path.cwd()).expanduser().resolve()
    candidate = Path(os.environ.get(variable, "")) if variable else default_root
    state_root = candidate.resolve() if candidate.is_absolute() else default_root
    def safe_state(root):
        folder = (root / app / "setup").resolve()
        if (workspace == home and root.resolve() == default_root.resolve() and
                folder != default_root / app / "setup"):
            return False
        protected = [path.expanduser().resolve() for path in (dest, source) if path is not None]
        in_protected = any(folder == path or path in folder.parents for path in protected)
        in_workspace = folder == workspace or workspace in folder.parents
        home_state = workspace == home and folder == default_root / app / "setup"
        return not in_protected and (not in_workspace or home_state)
    if not safe_state(state_root):
        state_root = default_root
    if not safe_state(state_root):
        raise SetupError("checkpoint_outside_workspace_unavailable: open the specific project folder as the workspace, then retry.")
    host_id = hashlib.sha256(socket.gethostname().encode("utf-8")).hexdigest()
    workspace_id = hashlib.sha256(str(workspace).encode("utf-8")).hexdigest()
    identity = json.dumps([target, host_id, workspace_id, str(dest.resolve())], separators=(",", ":"))
    key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    return dict(setup_checkpoint=str(state_root / app / "setup" / (key + ".json")),
                package_fingerprint=package_fingerprint(content), execution_host_id=host_id,
                execution_workspace_id=workspace_id)

def destination(args, target):
    home = Path.home().resolve()
    if args.scope == "project":
        if not args.project or not args.project.is_dir():
            raise SetupError("project_required: pass the actual existing project with --project.")
        base, roots = args.project.resolve(), PROJECT_ROOTS[target]
        if args.target == "vscode" and target == "codex":
            roots = roots + (".github/skills",)
    else:
        base, roots = home, ROOTS[target]
    candidates = [base / root / "council" for root in roots]
    # A config root is not proof of discovery. Notice a legacy copy without
    # automatically installing there; the acting assistant must verify the path.
    if target == "codex" and args.scope == "user" and os.environ.get("CODEX_HOME"):
        legacy = Path(os.environ["CODEX_HOME"]).expanduser().absolute() / "skills/council"
        if legacy.exists() and legacy not in candidates:
            candidates.append(legacy)
    if args.skills_dir:
        root = args.skills_dir.expanduser()
        if not root.is_absolute():
            raise SetupError("absolute_path_required: --skills-dir is a verified skills root.")
        return root.resolve() / "council"
    if target == "claude" and args.scope == "user" and os.environ.get("CLAUDE_CONFIG_DIR"):
        raise SetupError("custom_root_needs_verification: inspect Claude discovery and pass --skills-dir.")
    existing = [p for p in candidates if p.exists() or p.is_symlink()]
    if len(existing) > 1:
        raise SetupError("multiple_installations: inspect active discovery and pass --skills-dir.")
    if existing:
        if existing[0] not in candidates[:len(roots)]:
            raise SetupError("custom_root_needs_verification: inspect discovery and pass --skills-dir.")
        return existing[0]
    return candidates[0]

def verify(folder, content):
    return all((folder / name).is_file() and (folder / name).read_bytes() == data
               for name, data in content.items())

def install(dest, content):
    root = dest.parent
    root.mkdir(parents=True, exist_ok=True)
    stage_root = Path(tempfile.mkdtemp(prefix=".council-install-", dir=str(root.parent)))
    staged = stage_root / "council"
    backup = None
    moved = False
    warnings = []
    try:
        if dest.exists():
            # Keep local extensions; never dereference linked private resources.
            shutil.copytree(str(dest), str(staged), symlinks=True)
        else:
            staged.mkdir()
        for name, data in content.items():
            file = staged / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        if not verify(staged, content):
            raise SetupError("staging_verification_failed: the existing copy is unchanged.")
        if dest.exists():
            backup_root = root.parent / ".council-backups"
            no_links(backup_root)
            backup_root.mkdir(exist_ok=True)
            try:
                with (backup_root / ".gitignore").open("x", encoding="utf-8") as handle:
                    handle.write("*\n")
            except FileExistsError:
                pass
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = backup_root / (stamp + "-" + uuid4().hex[:8])
            os.replace(str(dest), str(backup))
        try:
            os.replace(str(staged), str(dest))
            moved = True
            if not verify(dest, content):
                raise SetupError("installed_files_failed_verification")
        except (OSError, SetupError):
            try:
                if moved:
                    shutil.rmtree(str(dest))
                if backup:
                    os.replace(str(backup), str(dest))
            except OSError:
                recovery = "previous copy kept at " + str(backup) if backup else "incomplete new installation at " + str(dest)
                raise SetupError("rollback_needs_recovery: inspect permissions; " + recovery)
            if backup:
                raise SetupError("installation_failed_restored: previous copy restored.")
            raise SetupError("fresh_installation_failed: no new installation remains at " + str(dest))
    except (OSError, SetupError) as error:
        error.council_warnings = warnings
        raise
    finally:
        try:
            shutil.rmtree(str(stage_root))
        except OSError:
            warnings.append("staging_cleanup_failed: inspect temporary directory " + str(stage_root))
    return backup, warnings

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, choices=tuple(ROOTS) + ("vscode",))
    parser.add_argument("--assistant", choices=("codex", "claude", "copilot", "local"),
                        help="Required for VS Code; identifies its actual assistant.")
    parser.add_argument("--scope", choices=("user", "project"), default="user")
    parser.add_argument("--project", type=Path, help="Actual workspace context, including personal installs; required for project scope.")
    parser.add_argument("--skills-dir", type=Path, help="Verified absolute skills root, without /council.")
    parser.add_argument("--source", type=Path, default=Path(__file__).absolute().parents[1])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Plan only; no files or model calls.")
    mode.add_argument("--check", action="store_true", help="Verify files only; no writes or model calls.")
    args = parser.parse_args(argv)
    try:
        if args.target == "vscode" and not args.assistant:
            raise SetupError("assistant_required: identify Codex, Claude, Copilot or Local inside VS Code.")
        if args.target != "vscode" and args.assistant:
            raise SetupError("assistant_only_for_vscode: use the actual --target.")
        target = args.assistant if args.target == "vscode" else args.target
        if args.project is not None and not args.project.is_dir():
            raise SetupError("project_required: pass the actual existing project with --project.")
        content = source_files(args.source.expanduser().resolve())
        dest = destination(args, target)
        no_links(dest)
        if dest.exists():
            try:
                for name in FILES:
                    no_links(dest / name)
            except SetupError:
                raise SetupError("linked_installation: inspect package-owned links or junctions before updating with native tools.")
            if not dest.is_dir() or not is_council(dest):
                raise SetupError("unrelated_destination: refusing to replace a different folder.")
            no_extension_junctions(dest)
        changed = [name for name, data in content.items()
                   if not (dest / name).is_file() or (dest / name).read_bytes() != data]
        result = dict(target=args.target, assistant=target, scope=args.scope, location=str(dest),
                      installation_exists=dest.exists(),
                      files=len(content), runtime_verified=False,
                      next_step="Verify discovery in the actual assistant, then run fictional provider tests.",
                      invocation=INVOCATION[target],
                      **checkpoint_context(target, dest, content, args.project, args.source))
        if args.dry_run:
            return emit("planned", changed_files=changed, **result)
        if args.check:
            return emit("files_verified" if not changed else "installation_needed",
                        code=0 if not changed else 1, changed_files=changed,
                        files_verified=not changed, **result)
        if not changed:
            return emit("unchanged", files_verified=True, **result)
        backup, warnings = install(dest, content)
        result["installation_exists"] = True
        return emit("installed", files_verified=True, changed_files=changed,
                    backup=str(backup) if backup else None, warnings=warnings, **result)
    except (SetupError, OSError, UnicodeError) as error:
        reason = str(error) if isinstance(error, SetupError) else "filesystem_access_failed: check permissions and readable paths."
        return emit("blocked", code=1, reason=reason, warnings=getattr(error, "council_warnings", []), runtime_verified=False)

if __name__ == "__main__":
    sys.exit(main())
