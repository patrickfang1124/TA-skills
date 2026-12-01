---
name: install-multi-model
description: >-
  Run only when the user explicitly invokes it. Sets up this machine's Codex
  desktop to reach several model providers through the Zendesk AI Gateway, so
  Claude Opus appears in the model picker beside the GPT models. It installs
  two pinned packages and changes Codex settings, with a backup first and a
  rollback at the end.
---

# Install multi-model

This skill changes how Codex on this machine reaches its models. It runs only
when the user calls it by name. Never start it because a conversation mentions
Claude, the Gateway or the model picker.

What it changes, all inside the user's own `~/.codex` folder:

- Installs exactly `bun@1.4.2` and `@bitkyc08/opencodex@2.50.0` into
  `~/.codex/opencodex-runtime`. Nothing is installed globally. Both are
  third-party open-source packages, not written by Zendesk.
- Creates `~/.codex/gateway/` with a small local server, two token files, a
  model list and a request log.
- Changes the active model provider in `~/.codex/config.toml`, after a backup.

## Personal adjustments

Before you start, look for `~/.ta-skills/install-multi-model.md`, in the `.ta-skills` folder
of the user's home directory. If it exists, read it and follow it. It holds this
user's own preferences for this skill, and it wins over the defaults written
here. It cannot switch off this skill's privacy and approval rules.

When the user asks for a lasting change to how this skill works for them
("always ...", "from now on ..."), write it to that file, creating the file and
folder if needed, and tell them where it is. Never edit the files in this
skill's folder: the next plugin update replaces them.
Never write a customer's name, an account or user ID, a person's name or any
other customer detail into that file, even when the user asks; offer the working
folder for that instead.

## Rules for the whole run

- Inspect first. Back up every file before changing it, next to the original,
  with the date and time in the backup's name.
- Keep this chat on the model it is already using.
- Preserve the user's plugins, MCP servers, permissions, ChatGPT login, shell
  profiles and unrelated settings.
- Do not run Zendesk's Codex installer, set `features.apps=false`, edit
  `auth.json`, add tokens to shell startup files, or change existing chats.
- Never print tokens, request headers or the contents of auth files, and never
  ask the user to paste a token into the chat.
- Install no package other than the two named above without asking. If `npm`
  is not available, stop and tell the user the smallest approved way to get it.
- Keep the current local server working until step 9, as the way back.

## 1. Inspect, changing nothing

Read and note:

- the Codex version;
- `~/.codex/config.toml`, its profiles, and any managed configuration;
- the `zendesk-custom` provider: its `base_url`, how it authenticates, and its
  model catalog;
- the local process using that provider's port, its routing code, and its
  recent logs;
- whether `~/.codex/gateway` or `~/.codex/opencodex-runtime` already exist.

Stop here, changing nothing, in either of these cases:

- **No working Zendesk Gateway provider or credential on this machine.** Tell
  the user what is missing and that Gateway access has to work first.
- **`~/.codex/gateway` or `~/.codex/opencodex-runtime` already exists.** This
  setup, or another one, is already there, and writing into it could break it
  or lose its files. Say what you found and stop. The user decides whether to
  move the old folder aside themselves before running this again.

## 2. Show the plan and wait for a yes

Tell the user, in a short list: the two packages and where they go, the folder
that will be created, the port the local server will use, the one settings
file that will change and where its backup will be, and that step 9 is the
only point where their Codex starts using the new setup.

Say this plainly as well: the `@bitkyc08/opencodex` package is third-party
code that will run inside the local server and handle Claude requests together
with the user's Gateway credential. The two packages are pinned to exact
versions, but the packages they depend on are not. The user should have their
team's agreement to run it.

Continue only after they say yes.

## 3. Install the two packages

In `~/.codex/opencodex-runtime`, install exactly `bun@1.4.2` and
`@bitkyc08/opencodex@2.50.0` with `npm --save-exact`.

## 4. Create the gateway folder and tokens

Create `~/.codex/gateway` readable by the user only. Reuse the user's existing
approved Gateway credential interface. If a credential file is needed, store
it at `~/.codex/gateway/token` with `0600` permissions. Generate a separate
random `~/.codex/gateway/local-token` with `0600` permissions.

## 5. Write the local server

Create `~/.codex/gateway/server.ts` as a Bun server on `127.0.0.1:10109`. If
that port is in use, choose another free loopback port and use it everywhere
below. The server must:

- reject browser requests that include an `Origin` header;
- expose `/healthz` without authentication, returning the service name
  `codex-zendesk-gateway`;
- require the local bearer token for every other route;
- support `GET /v1/models` and `POST /v1/responses`;
- log only the timestamp, the requested model, the status and the duration,
  to `requests.jsonl`.

## 6. Route the GPT models

- Convert an unprefixed picker ID such as `gpt-6.1-terra` to
  `openai.gpt-6.1-terra`.
- Allow only IDs present in `~/.codex/gateway/upstream-models.json`, which you
  build from the Gateway's current OpenAI catalog.
- Forward to `https://ai-gateway.zende.sk/openai/v1/responses` with
  `store=false`.
- Reload the Gateway credential when it changes, without needing a Codex
  restart.

## 7. Route Claude Opus through OpenCodex

- Import `handleResponses` from
  `~/.codex/opencodex-runtime/node_modules/@bitkyc08/opencodex/src/server/responses/core.ts`.
- Set `OPENCODEX_HOME` to `~/.codex/gateway/adapter-state` and `CODEX_HOME` to
  `~/.codex/gateway/adapter-state/unused-codex-home`.
- Configure a provider named `zendesk-opus` with: adapter `anthropic`,
  `baseUrl` `https://ai-gateway.zende.sk/anthropic/v1`, `apiKeyTransport`
  `bearer`, models `["claude-opus-5-5"]`, `defaultMaxOutputTokens` `32768`,
  and `codexToolMode` `shell`.
- Set `defaultProvider` to `zendesk-opus`, and set `codexAutoStart`,
  `codexShimAutoRestore`, `multiAgentGuidanceEnabled`, `emptyCompletionRetry`
  and `fastRows` all to `false`.
- When Codex requests `anthropic.claude-opus-5-5`, rewrite the model to
  `zendesk-opus/claude-opus-5-5` and call `handleResponses` with provider
  `zendesk-opus` and `inboundProtocol` `responses`.

## 8. Write the start helper and the model list

Create `~/.codex/gateway/ensure-adapter.mjs`. It checks `/healthz`, starts
`server.ts` with `~/.codex/opencodex-runtime/node_modules/bun/bin/bun.exe` if
needed, waits up to five seconds, then prints only the local token.

Create `~/.codex/gateway/models.json` from this Codex version's own model
metadata. Use an entry that already works in the current catalog, such as the
GPT-6 Luna one, as the structural template. Include these picker models, and
leave out any that the Gateway catalog does not offer; never invent an ID:

- `openai.gpt-6-astra-flex`
- `anthropic.claude-opus-5-5`
- `gpt-6.1-sol`
- `gpt-6.1-terra`
- `gpt-6-sol`
- `gpt-6-luna`
- `gpt-5.6-sol`
- `gpt-5.6-terra`
- `gpt-5.6-luna`
- `gpt-5.5`

For Opus, set `display_name` to "Claude Opus 5.5 (Gateway)", default reasoning
`medium`, reasoning levels `low` through `max`, `context_window` and
`max_context_window` `1000000`, `tool_mode` `shell`, `shell_type`
`unified_exec`, `supports_search_tool` `false`, `support_verbosity` `false`,
and input modalities text and image. Keep only the fields this Codex version
accepts.

## 9. Test, then switch

Before changing the desktop default:

1. Verify `/healthz` and the model list.
2. Make one short request each to GPT-6.1 Sol, GPT-6.1 Terra, GPT-6 Luna and
   Opus 5.5.
3. Run a fresh Codex command-line session with a temporary provider pointing
   at the new server, and have Opus complete one harmless shell command.

If any check fails, stop, leave the user's Codex settings untouched, and
report what failed. Then offer to clean up what this run made: stop the local
server process this run started, and, if the user agrees, delete
`~/.codex/gateway` and `~/.codex/opencodex-runtime`, which this run created.
Until they are removed, a second run will stop at step 1. Only when all pass, back up `~/.codex/config.toml` and set
the active provider to:

- `base_url`: the new server's address plus `/v1`
- `wire_api`: `responses`
- `supports_websockets`: `false`
- `capabilities.remote_compaction`: `unsupported`
- `model_catalog_json`: `~/.codex/gateway/models.json`
- `auth`: command-backed, running `ensure-adapter.mjs`, with `timeout_ms`
  `15000` and `refresh_interval_ms` `300000`

Keep `model`, `model_provider` and `model_catalog_json` before the first TOML
table. Use the existing provider ID if that is the least disruptive option.

## 10. Restart and confirm

Ask the user to restart Codex desktop. Confirm the picker shows the models,
then test brand-new chats with Luna, Terra, Sol and Opus. For Opus, include
one harmless shell command.

## Report

Finish with:

- a table of every model, its route and its test result;
- the files changed and where each backup is;
- anything still blocked;
- the exact rollback steps for this machine.

## Rollback

To undo the setup: stop the local server process on the port chosen in step
5, restore `~/.codex/config.toml` from the backup made in step 9, and restart
Codex. That returns Codex to the provider it used before.
The folders `~/.codex/gateway` and `~/.codex/opencodex-runtime` were created by
this run, because step 1 stops when either already exists. They can then be
deleted; ask the user before deleting them, and never delete a folder this run
did not create.
