# Existing Gateway installations

Confirm the actual routing and file ownership. Never assume a provider name
or a loopback port identifies a service. Leave an unknown, managed or partial
installation intact. Don't start a second listener or point a new provider at
a local token from another setup.

1. For the direct Zendesk OpenAI endpoint, check the installed build supports
   `gpt-6.3-astra`. If no custom catalog is configured, first verify Astra
   directly. Use no adapter for Astra alone. A direct OpenAI provider cannot
   supply the fixed Opus model by itself. For both, keep it working during
   the new shared pilot described in the main skill.
2. For a local adapter, confirm its own health, that it maps GPT IDs to
   the approved OpenAI endpoint, and that it actually translates the exact
   Opus ID before adding Opus. Check its runtime model list. The legacy
   adapter loads `upstream-models.json` in memory at startup. A new entry
   in `models.json` alone may be visible but unusable.
3. For an existing **user-owned** catalog, confirm missing routes in the
   corresponding live Zendesk lists first. If absent or hidden, stop and
   report the affected model. Use the actual absolute picker file below.
   Select `astra`, `opus` or `both`. Use `--adapter` only for a verified
   compatible adapter with a sibling `upstream-models.json` containing an
   array of OpenAI IDs. Omit it for direct Astra.

   ```text
   python3 scripts/catalog.py /path/to/models.json --adapter --models both
   ```

   Review the preview. Append `--apply` only for approved changes. The
   helper backs up changed files and leaves existing picker entries intact.
   Never apply it to a managed allowlist, remote catalog or the Codex cache.
4. If the running list still lacks a new route, wait for the adapter to be
   idle. Verify its exact executable and owner before restarting only that
   adapter via its normal lifecycle. If busy, defer the restart. Do not kill
   processes by port or restart the desktop during active work. Verify the
   runtime list and return to the main skill's live tests. Restore changed
   files on failure and reload only if required.
