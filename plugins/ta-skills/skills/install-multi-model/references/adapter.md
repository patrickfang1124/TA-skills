# New shared adapter for Astra and Opus

Use only for an approved fresh setup with Opus. A working adapter needs no
reinstall. Use the actual Codex home, resolved runtime paths and one free
loopback port (prefer 10109). Do not copy anyone's personal paths, credentials,
logs, or launch jobs. Keep the existing provider usable until the pilot passes.

## Local files

1. Create a private `gateway` directory under the Codex home. Generate 32
   random bytes for `local-token` as hex, mode 0600. This authenticates Codex
   to the local server. Never store the upstream credential in this file.
2. With the verified Gateway interface, capture the authorized OpenAI model
   IDs in memory. Write just that array of ID strings to
   `gateway/upstream-models.json`. Check the Anthropic list independently.
   Only build a picker for confirmed models. Run the package helper twice,
   first previewing, then appending `--apply` after inspecting the preview.

   ```text
   python3 scripts/catalog.py PATH_TO_GATEWAY/models.json --new --adapter --models both
   ```

   Use `opus` for Opus only. The helper also keeps supported GPT choices
   common to Codex and the live OpenAI list. Verify the current default still
   has a working route before offering a desktop switch.
3. Create `gateway/server.ts` and `gateway/ensure-adapter.mjs` locally.
   Both run with the pinned Bun binary. Resolve paths from their directory.
   Resolve the import below from the absolute runtime installation directory.
   Verify the file exists there before starting the process.
   Obtain the upstream credential in the server using the approved absolute
   `aigw` path and arguments `--url https://ai-gateway.zende.sk token`,
   capturing output privately. Reuse it for at most five minutes. Alternatively
   read the already approved `CODEX_OPENAI_API_KEY` from the process.
   Do not assume the desktop inherits shell variables. Fail closed on missing
   access and report only a status. Do not mix the local and upstream tokens.

## Adapter contract

- Bind only to `127.0.0.1`. Reject any Origin header. Expose `GET /healthz`
  with service `codex-zendesk-gateway` and ready true. Require the exact
  local bearer token for all other requests. No cross-origin access. Reject
  unknown endpoints, methods and models. Keep any diagnostics to timestamp,
  model ID, status and duration. No request or response bodies.
- For `GET /v1/models` return the configured picker IDs. For
  `POST /v1/responses` preserve streaming, cancellation, status and content
  type. Disable idle timeout for a long response. Read the allowlist on each
  request so catalog updates don't require a process restart.
- For GPT, prefix the picker ID once with `openai.`. Only forward IDs in
  the OpenAI allowlist to `https://ai-gateway.zende.sk/openai/v1/responses`.
  Send fresh JSON and bearer headers, override the model and set
  `store: false`. Never forward local authorization or follow a redirect.
- For `anthropic.claude-opus-5-5`, use the pinned OpenCodex translation below.
  Never send a GPT prompt to Claude or substitute a dynamic alias on failure.
- The auth helper checks the expected service and readiness. Start the server
  as a detached Bun child with closed standard streams only if no listener
  exists. Wait up to five seconds for readiness. Refuse an unexpected service.
  Write only the local token to the auth command's stdout. Never run this
  helper interactively or let shell tracing record it. Codex launches it.

## Pinned OpenCodex translation

Before dynamically importing `handleResponses` from
`opencodex-runtime/node_modules/@bitkyc08/opencodex/src/server/responses/core.ts`,
set `OPENCODEX_HOME` to a private `gateway/adapter-state` folder and
`CODEX_HOME` to an isolated child folder **inside the adapter process only**.

Use provider `zendesk-opus`, adapter `anthropic`, baseUrl
`https://ai-gateway.zende.sk/anthropic/v1`, apiKey from the approved
interface, apiKeyTransport `bearer`, models `["claude-opus-5-5"]`,
defaultMaxOutputTokens 32768 and codexToolMode `shell`. Use the selected
port and loopback hostname. Set defaultProvider to `zendesk-opus` and
codexAutoStart, codexShimAutoRestore, multiAgentGuidanceEnabled,
emptyCompletionRetry and fastRows to false.

Build a new JSON request with the original signal, no local authorization,
and model `zendesk-opus/claude-opus-5-5`. Call
`handleResponses(request, config, context, options)` in that order. Context
has the original picker ID as model, provider `zendesk-opus` and
inboundProtocol `responses`. Options has the request signal as abortSignal.

## Pilot before desktop

Create a new `zendesk-models.config.toml` in the Codex home. Replace bracketed
values with local absolute paths and the chosen port, escaping paths for TOML.
Use an available default model. Never overwrite an existing profile.

```toml
model = "gpt-6.3-astra"
model_provider = "zendesk-models"
model_catalog_json = "<gateway>/models.json"
web_search = "disabled"

[model_providers.zendesk-models]
name = "Zendesk AI Gateway"
base_url = "http://127.0.0.1:<port>/v1"
wire_api = "responses"
supports_websockets = false

[model_providers.zendesk-models.capabilities]
remote_compaction = "unsupported"

[model_providers.zendesk-models.auth]
command = "<absolute Bun executable>"
args = ["<gateway>/ensure-adapter.mjs"]
timeout_ms = 15000
refresh_interval_ms = 300000
```

Use `anthropic.claude-opus-5-5` as the profile model for Opus only.
Verify readiness, authenticated model IDs and the requested live tests from
the main skill. For CLI-only setup give the user `codex --profile zendesk-models`.
For desktop, use the activation and rollback instructions in the main skill.
