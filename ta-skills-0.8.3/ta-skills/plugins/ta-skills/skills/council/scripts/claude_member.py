#!/usr/bin/env python3
"""Run one council member through an existing Claude Code CLI (Python 3.9+)."""
import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from codex_member import SMOKE, RULES, report, has_flag, error_kind

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Offline capability check; no model call.")
    parser.add_argument("--model")
    parser.add_argument("--provider", help="Caller-verified provider family, not a routing service.")
    parser.add_argument("--cwd", type=Path, default=Path.cwd(), help="Existing trusted working directory.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--prompt-file", type=Path)
    source.add_argument("--smoke-test", action="store_true")
    parser.add_argument("--reasoning-effort", choices=("high", "inherit"), default="high",
                        help="Use inherit when high effort is unsupported or unverified for this model.")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args(argv)
    if args.timeout <= 0 or not args.cwd.is_dir():
        parser.error("--timeout must be positive and --cwd must be an existing trusted directory.")
    if not args.check and (not args.model or not args.provider or not (args.prompt_file or args.smoke_test)):
        parser.error("A run needs --model, --provider and --prompt-file or --smoke-test.")
    cli = shutil.which("claude")
    if not cli:
        return report("blocked", reason="claude_cli_not_found", next_step="Use native agents or an existing approved review route.")
    try:
        probe = subprocess.run([cli, "--help"], capture_output=True, text=True, encoding="utf-8", timeout=15)
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return report("blocked", reason="cannot_inspect_cli", next_step="Check execution permissions or use native agents.")
    required = ("--print", "--output-format", "--model", "--tools", "--disallowedTools", "--permission-mode")
    missing = [flag for flag in required if not has_flag(probe.stdout, flag)]
    if probe.returncode or missing:
        return report("blocked", reason="unsupported_cli", missing_flags=missing,
                      next_step="Use a supported approved client or native agents.")
    if args.check:
        return report("preflight_passed", cli=cli, nested_session=bool(os.environ.get("CLAUDECODE")),
                      scope="CLI flags only; authentication, providers and execution untested.")
    if os.environ.get("CLAUDECODE"):
        return report("blocked", reason="nested_claude_session",
                      next_step="Use this Claude session's native agents; do not remove its session marker.")
    try:
        prompt = SMOKE if args.smoke_test else args.prompt_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return report("blocked", reason="prompt_file_unreadable", next_step="Provide a readable UTF-8 request file.")
    if not prompt.strip():
        return report("blocked", reason="empty_request", next_step="Provide the request and supporting evidence.")
    command = [cli, "--print", "--output-format", "json", "--model", args.model,
               "--permission-mode", "plan", "--tools", "" if args.smoke_test else "Read,Glob,Grep",
               "--disallowedTools", "mcp__*"]
    if has_flag(probe.stdout, "--no-session-persistence"):
        command.append("--no-session-persistence")
    reasoning = "inherited"
    if args.reasoning_effort == "high" and has_flag(probe.stdout, "--effort"):
        command += ["--effort", "high"]
        reasoning = "high_requested"
    try:
        with (tempfile.TemporaryDirectory(prefix="council-smoke-") if args.smoke_test
              else nullcontext(str(args.cwd.resolve()))) as folder:
            execution = Path(folder).resolve()
            if args.smoke_test and (execution == args.cwd.resolve() or args.cwd.resolve() in execution.parents):
                return report("blocked", reason="smoke_context_not_neutral", next_step="Use a neutral temporary location or the text-only Gateway route.")
            result = subprocess.run(command, input=RULES + prompt, text=True, encoding="utf-8",
                                    capture_output=True, timeout=args.timeout, cwd=str(execution))
    except subprocess.TimeoutExpired:
        return report("failed", model=args.model, reason="timeout",
                      next_step="Check provider health, current login and limits before retrying.")
    except UnicodeError:
        return report("failed", model=args.model, reason="cli_encoding_failed",
                      next_step="The CLI text interface must use UTF-8. Inspect the approved client or use a text-only route; raw diagnostics withheld.")
    except OSError:
        return report("failed", model=args.model, reason="cannot_start_cli",
                      next_step="Check execution permissions on this host.")
    try:
        data = json.loads(result.stdout)
    except (ValueError, TypeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    review = data.get("result")
    ok = (result.returncode == 0 and data.get("type") == "result" and
          data.get("subtype") == "success" and data.get("is_error") is False and
          isinstance(review, str) and bool(review.strip()))
    if not ok:
        return report("failed", model=args.model,
                      reason=error_kind(result.stderr + result.stdout),
                      next_step="Resolve the access/client condition, then repeat a fictional test. Raw diagnostics withheld.")
    usage = data.get("modelUsage")
    denials = data.get("permission_denials")
    return report("completed", model=args.model, provider_label=args.provider,
                  provider_identity="caller_verified_not_attested",
                  runtime_models=list(usage) if isinstance(usage, dict) else [],
                  mode="smoke_test" if args.smoke_test else "review", review=review,
                  reasoning_effort=reasoning,
                  permission_denials=len(denials) if isinstance(denials, list) else 0,
                  scope="Existing auth, settings and hooks apply. Builtins restricted; MCP tools denied.")

if __name__ == "__main__":
    sys.exit(main())
