# Match the rest of the T3 picker

For a full setup, check the person's approved Gateway access for Codex,
Claude and Pi. Include available providers, any needed local installs and
test usage in the same plan. Do the work yourself. Never ask the person to
edit JSON or copy a coworker's login. Missing access for one provider
doesn't block another. Report skipped providers and the reason.

## Work from the person's catalog

Before approval, inspect local metadata only. Perform the remaining
steps after approval. Keep the primary Astra setup independent.

Check the installed tools and the approved Gateway catalogs for this
account. Use the fixed Gateway origin in the [route guide](gateway.md).
Read only model IDs and capabilities from the OpenAI and Anthropic model
lists, including later pages. Capture credentials in memory through the
approved interface. Never print them, follow redirects or disable TLS
verification. Use a tested, account-specific model list. Don't import
someone else's allowlist, hidden models, stored approvals or hooks.

Test candidate routes with a random reply marker and no customer context.
For new installations, put the candidate settings in a private T3 test
home. Start a test server there on an unused loopback port. Suppress
pairing output. Create a new empty directory outside any existing project
and register it with that server. Use the same test home for every command.
Replace the placeholders with actual values. Stop only the server you
started.

```sh
t3 serve --base-dir PATH --mode desktop --host 127.0.0.1 --port PORT --no-browser
t3 project add EMPTY_DIRECTORY --base-dir PATH --title "TA Skills setup check"
t3 thread start PROJECT_ID "Reply only with MARKER. Do not use tools." --base-dir PATH --provider INSTANCE --model SLUG --wait --json
```

Run the server in a separate process. Use the new project ID returned by
`project add`. Check for a completed run, the exact reply and the requested
instance and model in `t3 thread configure THREAD --base-dir PATH --json`. Keep raw
diagnostics private. Add only successful choices. Don't substitute a
different model when a check fails.

## Configure each approved provider

Use the person's working CLI wherever possible. If one is missing, use the
company-approved installation for that tool. Check its version and supported
configuration before proceeding. The pilot used Claude Code 2.1.349 and Pi
1.10.0. Keep dedicated tools under the person's T3 home. Don't replace
global tools, change startup files or copy tokens into environment entries.

- **Codex (Zendesk Gateway)** uses the existing Codex CLI and home. Preserve
  the native catalog. Put Astra first and the verified Opus 5.5 adapter
  route second when available. For additional confirmed Gateway GPT models
  missing from the native picker, use `config.customModels` entries with
  `slug` and `name`. Never duplicate Astra as a custom entry.
- **Claude (Zendesk Gateway)** uses the `claudeAgent` driver and the person's
  approved Claude Code sign-in. Verify their Bedrock Gateway configuration
  and `ANTHROPIC_BEDROCK_BASE_URL` against their company setup. Keep
  `CLAUDE_CODE_USE_BEDROCK=1` scoped to that provider. Set
  `DISABLE_TELEMETRY=1`, `DISABLE_ERROR_REPORTING=1` and
  `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`. Put verified aliases in
  `config.customModels` with `slug` and `name`. Prefer the verified Gateway
  IDs for Opus, Sonnet and Haiku, followed by any verified Kimi and GLM
  routes. Use only the effort choices supported by each model.
- **Zendesk Gateway (Pi)** uses the `pi` driver. For a new approved Pi
  install, use a private version folder under `tools/pi` and install
  `@earendil-works/pi-coding-agent@1.10.0` locally with npm and
  `--save-exact`. Verify `node_modules/.bin/pi --version` and that the
  desktop app can run it with the approved Node runtime. Point
  `PI_CODING_AGENT_DIR` at a private `tools/pi/gateway` folder under the
  T3 home. Set `PI_OFFLINE=1` and `PI_SKIP_VERSION_CHECK=1`. In that
  folder configure Pi's `models.json` with provider `zendesk`, API
  `openai-completions`, and the Gateway origin plus `/openai/v1`. Use a
  leading `!` and the shell-quoted absolute `aigw` path with
  `--url https://ai-gateway.zende.sk token` for Pi's command-backed
  `apiKey`. For an approved environment source, the literal JSON value
  is `"$CODEX_OPENAI_API_KEY"`. Never write the credential itself.
  Leave an existing Pi login intact. Check for higher-priority credentials
  before using any existing agent directory.
  Set `supportsStore`, `supportsDeveloperRole`
  and `supportsReasoningEffort` to false under `compat`. Use confirmed
  model metadata for GPT, Gemini and any permitted Gateway aliases. T3
  prefixes Pi model IDs with `zendesk/`. When available, set Pi's
  `settings.json` to `defaultProvider: zendesk` and
  `defaultModel: google.gemini-3.8-flash`. Set `enableInstallTelemetry`
  to false and `quietStartup` to true. Keep Astra as the T3 default.

## Merge and verify

For each approved addition, build the settings in the test home first.
Use `providerInstances[INSTANCE]` with the matching `driver`, `displayName`,
`enabled: true`, `config.binaryPath` and `environment` array. Use
`{"name":"DO_NOT_TRACK","value":"1","sensitive":false}` and
`{"name":"OTEL_SDK_DISABLED","value":"true","sensitive":false}` plus the
nonsecret provider entries above. Order verified IDs in
`providerModelPreferences[INSTANCE].modelOrder`. Preserve existing hidden
models and unrelated choices. Leave conflicting instances untouched.

While the target T3 app is idle and closed, merge only verified fields
into its `userdata/settings.json`. Use the setup script's `read`, `encode`
and `save` functions with a change map of path to (original bytes, new
bytes). Skip unchanged content. Keep a private backup for each changed
file, check for concurrent edits and preserve an undo record. Reopen T3,
repeat the checks for added routes and then verify the Astra default.
Roll back a failing addition independently.
