---
name: install-multi-model
description: Set up or verify GPT-6.3 Astra and Claude Opus 5.5 in Codex through Zendesk AI Gateway, together or individually. Run only when explicitly selected.
---

# Set up Zendesk Gateway models

Use one provider and picker for both models. Propose both for a general setup
request. Honor a single-model request. A working setup needs only verification.
Run only when selected by name. Use this skill's directory for script paths.

Read `~/.ta-skills/install-multi-model.md` if present. Save lasting preferences
there only when asked. Never write a customer's name, account details, personal
identifiers or credentials there. Leave the installed plugin intact.

## 1. Inspect, changing nothing

Run `python3 scripts/gateway.py check`. Use the intended Codex installation
and its actual Codex home. Inspect active provider, approved destination,
auth **type**, model, catalog path, profiles and managed restrictions. Check
`codex debug models` for the requested slugs, visibility `list` and
`supported_in_api = true`. Inspect locally and report only relevant fields.
Never print tokens, auth files, request headers, full configuration or helper
output containing credentials. Never ask for a token in chat.

| Picker ID | Zendesk route | What it needs |
| --- | --- | --- |
| `gpt-6.3-astra` | `openai.gpt-6.3-astra` | OpenAI Responses, direct or via the existing adapter |
| `anthropic.claude-opus-5-5` | `anthropic.claude-opus-5-5` | Anthropic Messages through a compatible adapter |

If a Gateway provider already exists, confirm its upstream and routing
from the actual configuration or server. A working profile can be reused
with `verify PROVIDER_ID --profile PROFILE_NAME --models both`. If both
route and picker entry are present, go to verification. A check-only request
ends without persistent edits.

For missing entries, confirm availability with the person's approved access.
Use the fixed origin `https://ai-gateway.zende.sk` and inspect just the IDs
from `/openai/v1/models` for Astra and `/anthropic/v1/models?limit=1000` for
Opus. Honor pagination. Capture credentials internally, use TLS and reject
redirects. Prefer the installed Zendesk `aigw` helper, pinned to that origin,
or a confirmed Gateway `CODEX_OPENAI_API_KEY`. If needed, use
`aigw --url https://ai-gateway.zende.sk login` and let the user finish SSO.
If neither is available, check Zendesk's current AI Gateway setup instructions
for this platform. Do not run a bulk installer. A missing entitlement, managed
restriction or unsupported build is a blocker for that route. Report it
without silently switching models or changing the rest of the user's setup.

## 2. Show the plan and wait for a yes

For changes, show one plan covering the selected models, files, backups, any
new dependencies, local port, tests and rollback. State whether desktop
routing would change. Continue after the user approves that plan. Use an
explicitly selected CLI profile for optional routing. Change desktop routing
only when requested and allowed. Keep the current chat, login, plugins, MCP
servers, permissions and shell profiles intact. Never edit `auth.json`, add
startup jobs, disable apps or replace managed settings.

Choose **one** path.

- **Existing compatible Gateway.** Follow [Existing installations](references/existing.md).
  Preserve working routes. Never install a second adapter over an existing one.
- **Astra only, no compatible provider.** Confirm the provider ID
  `zendesk-astra` is free or matches the intended destination and credentials.
  Run `python3 scripts/gateway.py profile`
  for `aigw` or append `--auth env` for a confirmed Gateway environment key.
  This creates and tests `zendesk-astra.config.toml`, refuses conflicting files
  and removes a newly created profile on test failure. Use
  `codex --profile zendesk-astra`. Skip step 3. For desktop see step 4.
- **New shared setup or Opus only.** Explain that the following two pinned
  third-party packages handle Gateway requests locally, including the user's
  credential for Opus, and that transitive versions can change. Confirm the
  team's approval. If Gateway or runtime folders already exist, inspect them
  first. Never overwrite them or assume an unknown server is compatible.

## 3. Install the two packages

Only for an approved new adapter, use npm in a **new private**
`opencodex-runtime` folder under the effective Codex home. Install locally
with `npm install --save-exact bun@1.4.2 @bitkyc08/opencodex@2.50.0`.
Check both versions and the executable for this platform. If the required
tools are unavailable, report the missing prerequisite. Follow
[Shared adapter](references/adapter.md) once for all requested models.

## 4. Verify before activating

For an inspected active provider run the first command with its real provider
ID. For the new shared profile run the second. Change `both` to `astra` or
`opus` for a single model. A failed test stops activation. Check the other
model independently if it hasn't run.

```text
python3 scripts/gateway.py verify PROVIDER_ID --models both
python3 scripts/gateway.py verify zendesk-models --profile zendesk-models --models both
```

The helper checks Codex's selected provider and model, successful exit and
exact response. Opus must read a random marker from a temporary file. Confirm
the intended upstream from provider settings or matching adapter status logs.
Separate network errors, sign-in, model access and unsupported routes. Retry
once after a concrete fix. Don't count a catalog listing as a successful turn.

For approved desktop setup, first verify all requested models and the user's
current default through the target route. Back up `config.toml` privately
with a timestamp. Merge only the tested provider tables and any required
`model_catalog_json` at the top level, preserving other settings. A custom
catalog replaces the bundled list. Explain any missing choices before a
switch. With a custom catalog, set the approved top-level `model_provider`
and `model_catalog_json` together before the first TOML table. For a direct
route without a custom catalog, use **Settings > Model Providers > Switch
provider** if needed. Keep the default model unless the user asks to
change it. Never set a shared catalog
against an unrelated active provider. Verify the app can reach the same
credential source. Reload after work is saved. Check the picker and a
new chat per requested model. If the UI is unavailable, say what remains
unconfirmed.

## Report and undo

Report results per model, CLI command, desktop status, changed files, backups
and exact undo steps. If activation fails, revert only this run's changes.
Restore backed-up settings and catalogs if unchanged since setup, otherwise
reverse only the added entries. Switch back to the original provider and
reload if applicable. Remove only an unchanged profile created by this run.
Stop only an idle server this run started. Ask before deleting new runtime
folders. Never remove pre-existing files or reset credentials.
