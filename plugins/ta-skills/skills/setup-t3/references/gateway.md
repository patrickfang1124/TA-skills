# Connect T3 to Zendesk AI Gateway

Run these steps from the setup skill. Use the real path to each script.
The T3 instance ID, the Codex provider ID and the model ID are separate.

## Choose a route for the person

- **Existing Gateway provider.** Inspect the selected Codex home's base
  `config.toml` locally. Confirm the provider's Responses URL, auth method
  and ownership. For a loopback adapter, confirm its service, upstream
  destination and live mapping for `gpt-6.3-astra` to
  `openai.gpt-6.3-astra`. A provider name or local port alone proves
  neither. Reuse an approved route. For example, if the verified provider
  ID is `zendesk-gateway`, preview with the command below.

  ```sh
  python3 scripts/setup_t3.py --provider zendesk-gateway
  ```

- **New direct route.** Use this when there's no compatible provider, or
  the provider exists only in a CLI profile. Confirm the new ID `ta-astra`
  is free in the Codex config. Use the approved `aigw` executable. When
  missing, check the current Zendesk AI Gateway CLI installation instructions
  using the person's company access. On an approved Mac with the company
  Homebrew tap, run `brew install zendesk/zendesk/zd_aigw` after approval.
  Verify `aigw --version`. For sign-in run
  `aigw --url https://ai-gateway.zende.sk login` and let the person complete
  SSO. Never run the token command interactively.

  ```sh
  python3 scripts/setup_t3.py --aigw "$(command -v aigw)"
  ```

  The alternative `--gateway-env` requires a confirmed Zendesk Gateway
  `CODEX_OPENAI_API_KEY` available to both Codex and the T3 app. Check
  presence without showing the value. A Terminal export alone doesn't prove
  desktop access. Prefer the helper when starting fresh.

The direct route uses the OpenAI Responses endpoint under the approved
Gateway origin. It needs no OpenCodex adapter. On this Codex build,
`app-server` rejects `--profile`. The helper scopes provider arguments to
T3's existing-CLI mode. It leaves the base config and other Codex apps alone.
Never install a global wrapper or run a bulk Gateway installer.

## Check the model before applying

Check the chosen executable with `debug models --bundled` and `debug models`.
Filter output to the Astra slug, visibility, API support and effort names.
Pass `--codex PATH` to the setup script when using a different trusted
binary. Use the native `gpt-6.3-astra` entry. A custom model with the same
display name can lack the reasoning options.

If the bundled model lacks `persistent`, check for an approved Codex update.
If a user-owned Gateway picker lists Astra but stops at Max, confirm the
file is the active `model_catalog_json`. Add `--catalog PATH` to preview
and apply. This makes a private T3 copy with only the native Persistent
entry added to Astra. The original picker stays intact. The copy is a
snapshot. If the original now has Persistent, pass `--catalog PATH`
again. The preview identifies the old override. The `--apply` step tests
the source before dropping that override and keeps the copy. If the source
still lacks Persistent but has other changes, inspect both files and
back up the previous T3 copy before an approved refresh. Never override
a managed restriction, hidden model, unknown catalog or missing
entitlement. Don't edit T3 caches.

If the confirmed adapter also serves Opus 5.5, add `--opus` to put it
second in the picker. This flag only orders models. A direct Astra connection
doesn't supply Opus. Complete the other provider checks independently.

Append `--apply` to the approved preview command. It sends a random marker
from an empty directory in read-only mode. Failures must leave the previous
route usable. A 401 calls for checking the approved sign-in. Check access
for a 403 and model routing for a 404. Respect rate limits. Keep transport
failures separate from authentication errors.
