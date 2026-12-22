"""Preview or add selected picker entries to a verified user-owned Gateway catalog."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

from gateway import MODEL, OPUS, bundled

ROUTE = "openai." + MODEL


def add(entries, model, adapter):
    slug = model["slug"]
    matches = [item for item in entries if item["slug"] == slug]
    if matches:
        if len(matches) != 1 or matches[0].get("visibility") != "list" or not matches[0].get("supported_in_api"):
            raise SystemExit(f"{slug} is hidden, disabled or duplicated. Leave this catalog unchanged.")
        return
    entry = dict(model, upgrade=None)
    if slug == MODEL:
        entry.update(display_name="GPT-6.3 Astra (Gateway)")
    if adapter:
        entry.update(additional_speed_tiers=[], service_tiers=[], use_responses_lite=False,
                     experimental_supported_tools=[], input_modalities=["text", "image"])
        entry["supported_reasoning_levels"] = [
            level for level in model["supported_reasoning_levels"]
            if level["effort"] in {"low", "medium", "high", "xhigh", "max"}
            or (slug == MODEL and level["effort"] == "persistent")
        ]
    entries.append(entry)


def build(catalog, routes, models, fresh):
    entries = catalog["models"]
    if not isinstance(entries, list):
        raise SystemExit("Invalid catalog. Expected a list of models.")
    native = bundled()
    if models != "opus":
        if MODEL not in native:
            raise SystemExit("The installed Codex build does not list Astra 6.3.")
        add(entries, native[MODEL], routes is not None)
    if models != "astra":
        if routes is None:
            raise SystemExit("Opus requires the verified Anthropic adapter.")
        template = next((native[k] for k in ("gpt-6.2-sol", MODEL, "gpt-6-luna") if k in native), None)
        if not template:
            raise SystemExit("No supported Codex template for the Opus picker entry.")
        opus = dict(template, slug=OPUS, display_name="Claude Opus 5.5 (Gateway)",
                    description="Zendesk AI Gateway via the local Anthropic adapter",
                    default_reasoning_level="medium", context_window=1000000, max_context_window=1000000,
                    tool_mode="shell", shell_type="unified_exec", supports_search_tool=False,
                    support_verbosity=False, model_messages=None,
                    base_instructions="You are a coding assistant in Codex. Follow the user's instructions and verify changes.")
        add(entries, opus, True)
    if fresh:
        for slug, model in native.items():
            if slug != MODEL and slug.startswith("gpt-") and "openai." + slug in routes:
                add(entries, model, True)


def replace(path, original, new):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        staged.write(new)
    try:
        if path.is_symlink() or path.read_bytes() != original:
            raise SystemExit(f"{path.name} changed during setup. Inspect it again.")
        os.replace(staged.name, path)
    finally:
        Path(staged.name).unlink(missing_ok=True)


def patch(path, adapter, apply, models, fresh=False):
    if fresh and (not adapter or path.exists() or path.is_symlink()):
        raise SystemExit("Fresh mode requires a new adapter catalog path.")
    routes_file = path.with_name("upstream-models.json")
    files = [] if fresh else [path]
    if adapter:
        files.append(routes_file)
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise SystemExit("Expected existing regular files. Check the catalog and adapter paths.")
    original = {p: p.read_bytes() for p in files}
    changes = {}
    catalog = {"models": []} if fresh else json.loads(original[path])
    routes = None
    if adapter:
        routes = json.loads(original[routes_file])
        if not isinstance(routes, list) or not all(isinstance(item, str) for item in routes):
            raise SystemExit("Unexpected adapter allowlist. No changes.")
        if models != "opus" and ROUTE not in routes:
            if fresh:
                raise SystemExit("Gateway list lacks Astra 6.3. No files written.")
            changes[routes_file] = routes + [ROUTE]
    count = len(catalog["models"])
    build(catalog, routes, models, fresh)
    if fresh or len(catalog["models"]) > count:
        changes[path] = catalog
    if not changes:
        print("Already present. No files changed.")
        return
    print("Update", ", ".join(p.name for p in changes))
    for item in catalog["models"][count:]:
        print("Add picker model:", item["slug"])
    if routes_file in changes:
        print("Add adapter route:", ROUTE)
    if not apply:
        print("Preview only. No files changed.")
        return
    if fresh:
        with path.open("x", encoding="utf-8") as stream:
            json.dump(catalog, stream, indent=2, ensure_ascii=False)
        print("Created", path)
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for p in changes:
        backup = p.with_name(p.name + ".before-models-" + stamp)
        with backup.open("xb") as stream:
            os.chmod(backup, 0o600)
            stream.write(original[p])
        print("Backup:", backup)
    written = {}
    try:
        for p, obj in changes.items():
            data = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()
            replace(p, original[p], data)
            written[p] = data
    except BaseException:
        for p, data in written.items():
            replace(p, data, original[p])
        raise
    print("Files updated. Verify the running provider and restart the picker if needed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--models", choices=("astra", "opus", "both"), required=True)
    parser.add_argument("--new", action="store_true", help="Build a new catalog from verified adapter routes")
    parser.add_argument("--adapter", action="store_true", help="Also update the verified local adapter allowlist")
    parser.add_argument("--apply", action="store_true", help="Back up and apply changes. Default is preview.")
    args = parser.parse_args()
    try:
        patch(args.catalog, args.adapter, args.apply, args.models, args.new)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f"Catalog update failed ({type(error).__name__}). Check the files and backups.")
