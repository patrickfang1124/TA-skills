#!/usr/bin/env python3
"""Run a text-only council member through the approved Zendesk AI Gateway."""
import argparse
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
from urllib.parse import urlsplit
from urllib.request import getproxies_environment, proxy_bypass_environment

sys.dont_write_bytecode = True
from codex_member import SMOKE, RULES, report

HOST = "ai-gateway.zende.sk"
PATHS = {
    "openai": ("/openai/v1/chat/completions", "/openai/v1/models"),
    "anthropic": ("/anthropic/v1/messages", "/anthropic/v1/models?limit=1000"),
}
MAX_BYTES = 1024 * 1024
MAX_TOKEN_BYTES = 16384
DYNAMIC_MODELS = {"zendesk.smart", "zendesk.random"}

class MemberError(Exception):
    pass

class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Invalid arguments. Use --help; credentials require --token-source aigw, --token-file or --token-env, never a token value.\n")

def checked_token(value):
    if not isinstance(value, str):
        raise MemberError("credential_invalid")
    token = value.strip()
    if not token or len(token) > MAX_TOKEN_BYTES or any(ord(c) < 33 or ord(c) > 126 for c in token):
        raise MemberError("credential_invalid")
    return token

def credentials(args):
    if args.token_source == "aigw":
        return aigw_credentials()
    if args.token_file:
        try:
            with args.token_file.open("rb") as handle:
                raw = handle.read(MAX_TOKEN_BYTES + 1)
            if len(raw) > MAX_TOKEN_BYTES:
                raise MemberError("credential_invalid")
            return checked_token(raw.decode("utf-8")), "token_file"
        except (OSError, UnicodeError):
            raise MemberError("credential_file_unreadable")
    if args.token_env:
        value = os.environ.get(args.token_env)
        if not value:
            raise MemberError("credential_environment_missing")
        return checked_token(value), "token_environment"
    value = os.environ.get("CODEX_OPENAI_API_KEY")
    if value and value.strip():
        return checked_token(value), "CODEX_OPENAI_API_KEY"
    return aigw_credentials()

def aigw_credentials():
    cli = shutil.which("aigw")
    if not cli:
        raise MemberError("credential_source_unavailable")
    try:
        result = subprocess.run([cli, "--url", "https://" + HOST, "token"], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, encoding="utf-8", timeout=15)
    except subprocess.TimeoutExpired:
        raise MemberError("credential_command_timeout")
    except (OSError, UnicodeError):
        raise MemberError("credential_command_failed")
    if result.returncode:
        raise MemberError("credential_command_failed")
    return checked_token(result.stdout), "aigw"

def status_reason(status, inventory):
    if 300 <= status < 400:
        return "redirect_refused"
    if status == 401:
        return "authentication_required"
    if status == 403:
        return "permission_or_access_required"
    if inventory and status in (404, 405, 501):
        return "model_inventory_unavailable"
    if status == 404:
        return "model_or_endpoint_unavailable"
    if status == 429:
        return "rate_limited"
    if status in (408, 504):
        return "timeout"
    if status >= 500:
        return "gateway_or_provider_failed"
    return "request_rejected"

def encode_request(payload):
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    except (UnicodeError, TypeError, ValueError):
        raise MemberError("invalid_request")
    if len(body) > MAX_BYTES:
        raise MemberError("request_too_large")
    return body

def proxy_target():
    proxies = getproxies_environment()
    value = proxies.get("https") or proxies.get("all")
    if not value or proxy_bypass_environment(HOST, proxies):
        return None
    try:
        parsed = urlsplit(value if "://" in value else "http://" + value)
        port = 80 if parsed.port is None else parsed.port
        if (parsed.scheme != "http" or not parsed.hostname or
                not re.fullmatch(r"[A-Za-z0-9_.:-]{1,253}", parsed.hostname) or
                any(ord(char) < 33 or ord(char) > 126 for char in value) or parsed.username is not None or
                parsed.password is not None or parsed.path not in ("", "/") or parsed.query or
                parsed.fragment or not 1 <= port <= 65535):
            raise ValueError()
        return parsed.hostname, port
    except ValueError:
        raise MemberError("proxy_configuration_unsupported")

def exchange(protocol, token, timeout, payload=None, proxy=None):
    inventory = payload is None
    path = PATHS[protocol][1 if inventory else 0]
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    if protocol == "anthropic":
        headers["anthropic-version"] = "2023-06-01"
    body = None
    if payload is not None:
        body = encode_request(payload)
        headers["Content-Type"] = "application/json"
    connection = (http.client.HTTPSConnection(proxy[0], proxy[1], timeout=timeout) if proxy
                  else http.client.HTTPSConnection(HOST, timeout=timeout))
    try:
        if proxy:
            connection.set_tunnel(HOST, 443)
        connection.request("GET" if inventory else "POST", path, body=body, headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raise MemberError(status_reason(response.status, inventory))
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise MemberError("response_too_large")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError):
            raise MemberError("invalid_response")
        if not isinstance(data, dict) or "error" in data:
            raise MemberError("invalid_response")
        return data
    except (TimeoutError, socket.timeout):
        raise MemberError("timeout")
    except ssl.SSLCertVerificationError:
        raise MemberError("tls_verification_failed")
    except (UnicodeError, ValueError):
        raise MemberError("invalid_request")
    except (OSError, http.client.HTTPException):
        raise MemberError("network_or_provider_unreachable")
    finally:
        connection.close()

def inventory_models(data):
    entries = data.get("data")
    if not isinstance(entries, list):
        raise MemberError("invalid_model_inventory")
    models = []
    for entry in entries:
        model = entry.get("id") if isinstance(entry, dict) else None
        if not isinstance(model, str) or not model.strip():
            raise MemberError("invalid_model_inventory")
        if model not in models:
            models.append(model)
    return models

def completion(data, protocol):
    model = data.get("model")
    if not isinstance(model, str) or not model.strip():
        raise MemberError("invalid_response")
    if protocol == "openai":
        choices = data.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise MemberError("invalid_response")
        choice = choices[0]
        message = choice.get("message")
        if choice.get("finish_reason") == "length":
            raise MemberError("output_budget_exhausted")
        if choice.get("finish_reason") != "stop":
            raise MemberError("incomplete_or_unsupported_completion")
        if not isinstance(message, dict) or message.get("role") != "assistant":
            raise MemberError("invalid_response")
        if message.get("tool_calls") or message.get("function_call") or message.get("refusal"):
            raise MemberError("non_text_or_refused_completion")
        text = message.get("content")
    else:
        if data.get("type") != "message" or data.get("role") != "assistant":
            raise MemberError("invalid_response")
        if data.get("stop_reason") == "max_tokens":
            raise MemberError("output_budget_exhausted")
        if data.get("stop_reason") != "end_turn":
            raise MemberError("incomplete_or_unsupported_completion")
        blocks = data.get("content")
        if not isinstance(blocks, list) or not blocks:
            raise MemberError("invalid_response")
        texts = []
        for block in blocks:
            if not isinstance(block, dict):
                raise MemberError("non_text_or_refused_completion")
            kind = block.get("type")
            if kind in ("thinking", "redacted_thinking"):
                continue
            if kind != "text" or not isinstance(block.get("text"), str):
                raise MemberError("non_text_or_refused_completion")
            texts.append(block["text"])
        text = "\n\n".join(texts)
    if not isinstance(text, str) or not text.strip():
        raise MemberError("empty_completion")
    return model, text

def main(argv=None):
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Offline preflight; no token command, network or model call.")
    mode.add_argument("--models", action="store_true", help="Read the authenticated protocol-specific model inventory.")
    parser.add_argument("--protocol", choices=tuple(PATHS), default="openai")
    parser.add_argument("--model", help="A fixed approved catalog model, never a dynamic router.")
    parser.add_argument("--provider", help="Caller-verified model provider family, not a routing service.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--prompt-file", type=Path, help="UTF-8 self-contained review text; model has no file access.")
    source.add_argument("--smoke-test", action="store_true")
    auth = parser.add_mutually_exclusive_group()
    auth.add_argument("--token-file", type=Path, help="Local token file; never put a token value in the command.")
    auth.add_argument("--token-env", help="Name of the environment variable containing the token.")
    auth.add_argument("--token-source", choices=("aigw",), help="Use the installed approved aigw token interface instead of environment credentials.")
    parser.add_argument("--reasoning-effort", choices=("high",), help="Request only when approved model documentation confirms support.")
    parser.add_argument("--max-completion-tokens", type=int,
                        help="Positive output budget; default 2048 for smoke tests, 32768 for reviews.")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args(argv)
    if args.timeout <= 0 or (args.max_completion_tokens is not None and args.max_completion_tokens <= 0):
        parser.exit(2, "--timeout and --max-completion-tokens must be positive.\n")
    if args.token_env is not None and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", args.token_env):
        parser.exit(2, "--token-env requires an environment variable name, not a token value.\n")
    if not args.check and not args.models and (not args.model or not args.model.strip() or
            not args.provider or not args.provider.strip() or not (args.prompt_file or args.smoke_test)):
        parser.exit(2, "A run needs --model, --provider and --prompt-file or --smoke-test.\n")
    if args.models and (args.smoke_test or any(value is not None for value in
            (args.model, args.provider, args.prompt_file, args.reasoning_effort, args.max_completion_tokens))):
        parser.exit(2, "--models cannot be combined with review or smoke-test arguments.\n")
    if args.check:
        return report("preflight_passed", protocol=args.protocol, origin="https://" + HOST,
                      scope="Offline only; authentication, inventory and model execution untested.")
    if not args.models and args.model.strip() in DYNAMIC_MODELS:
        return report("blocked", reason="model_provider_not_fixed",
                      next_step="Choose a fixed approved catalog model and verify its model provider family.")
    token = ""
    credential_source = ("aigw" if args.token_source == "aigw" else
                         "token_file" if args.token_file is not None else
                         "token_environment" if args.token_env else
                         "CODEX_OPENAI_API_KEY" if os.environ.get("CODEX_OPENAI_API_KEY", "").strip() else "aigw")
    try:
        if not args.models:
            if args.smoke_test:
                prompt = SMOKE
            else:
                try:
                    with args.prompt_file.open("rb") as handle:
                        raw = handle.read(MAX_BYTES + 1)
                    if len(raw) > MAX_BYTES:
                        raise MemberError("request_too_large")
                    prompt = raw.decode("utf-8")
                except (OSError, UnicodeError):
                    raise MemberError("prompt_file_unreadable")
            if not prompt.strip():
                raise MemberError("empty_request")
            payload = dict(model=args.model, messages=[dict(role="user", content=RULES + prompt)], stream=False)
            budget = args.max_completion_tokens or (2048 if args.smoke_test else 32768)
            payload["max_completion_tokens" if args.protocol == "openai" else "max_tokens"] = budget
            if args.reasoning_effort:
                if args.protocol == "openai":
                    payload["reasoning_effort"] = args.reasoning_effort
                else:
                    payload["output_config"] = {"effort": args.reasoning_effort}
            encode_request(payload)
        proxy = proxy_target()
        token, credential_source = credentials(args)
        if args.models:
            catalog = exchange(args.protocol, token, args.timeout, proxy=proxy)
            models = inventory_models(catalog)
            values = dict(mode="models", protocol=args.protocol, models=models,
                          model_metadata=[dict(id=entry["id"], owned_by=entry["owned_by"])
                                          for entry in catalog["data"]
                                          if isinstance(entry.get("owned_by"), str) and
                                          re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", entry["owned_by"])],
                          credential_source=credential_source,
                          scope="Catalog entries require caller verification; no model review was run.")
            if catalog.get("has_more") is True:
                values["catalog_incomplete"] = True
                values["next_step"] = "Use the current approved fixed-model configuration and smoke-test the intended model; an incomplete listing cannot establish absence."
        else:
            if token in prompt:
                raise MemberError("credential_in_request")
            returned_model, review = completion(exchange(args.protocol, token, args.timeout, payload, proxy=proxy), args.protocol)
            values = dict(requested_model=args.model, returned_model=returned_model,
                          provider_label=args.provider, provider_identity="caller_verified_not_attested",
                          protocol=args.protocol, mode="smoke_test" if args.smoke_test else "review",
                          review=review, credential_source=credential_source,
                          reasoning_effort="high_requested" if args.reasoning_effort else "provider_default",
                          scope="Text-only request; no tools or file access. Provider family requires caller verification.")
        try:
            serialized = json.dumps(values, ensure_ascii=False)
            serialized.encode("utf-8")
        except (UnicodeError, TypeError, ValueError):
            raise MemberError("invalid_response")
        if token in serialized or json.dumps(token)[1:-1] in serialized:
            raise MemberError("credential_in_response")
        return report("completed", **values)
    except MemberError as error:
        next_step = {
            "proxy_configuration_unsupported": "Use an approved HTTP CONNECT proxy without embedded credentials, or an existing approved native/integration route. HTTPS, authenticated and SOCKS proxies need a supported company integration. Preserve proxy and sandbox settings; this is not a sign-in failure.",
            "network_or_provider_unreachable": "Check the approved network/proxy and Gateway/provider connection before retrying. A connection failure alone does not establish a sign-in or entitlement problem.",
            "request_too_large": "Reduce the shared evidence packet so the JSON-encoded request fits the 1 MiB helper cap, then rerun intended members with the same revised packet.",
            "tls_verification_failed": "Use an approved Python runtime configured for the system/company certificate trust store, then retry; never disable TLS verification.",
            "output_budget_exhausted": "Increase --max-completion-tokens within the current model limit and review budget, then retry once; partial text is not a completed review.",
            "credential_source_unavailable": "Use an existing approved native/CLI route, or follow the current official platform-supported aigw installation instructions; then complete pinned Gateway login. Do not change the parent provider.",
            "credential_command_timeout": "The pinned token command did not finish within 15 seconds. Save progress; if sign-in is needed, run aigw --url https://ai-gateway.zende.sk login, complete it, then resume. A timeout alone does not prove invalid credentials. If this interrupted attempt opened a browser page, that flow may no longer complete; close that page and use the explicit login command.",
            "credential_command_failed": "The installed aigw token command failed. Check that approved CLI and its Gateway connection; use pinned login if sign-in is required, then resume. Do not reset authentication or expose raw diagnostics."
        }.get(str(error), "Resolve this access or response condition, then repeat the fictional test. Raw diagnostics withheld.")
        return report("failed", reason=str(error), credential_source=credential_source, next_step=next_step)

if __name__ == "__main__":
    sys.exit(main())
