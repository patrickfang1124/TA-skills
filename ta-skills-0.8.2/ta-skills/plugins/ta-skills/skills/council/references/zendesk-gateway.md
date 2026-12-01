# AI Gateway setup

AI Gateway is Zendesk's approved shared access service for several model providers. Reuse existing approved native/CLI access first. When a provider is missing, the bundled gateway_member.py can call the official text APIs directly. It needs no Codex model catalog, private translator or extra AI CLI, and it does not change your current assistant's authentication or default provider.

## Discover an existing working route

1. Inspect the current approved model catalog and the protocols available for each intended model. The Gateway has separate OpenAI and Anthropic protocol catalogs; do not assume one endpoint supports every model. Verify the fixed model's provider family from the current company model configuration: vendor identifies the model family, while provider identifies a hosting route such as bedrock or fireworks.
When reading authenticated repository or catalog APIs, filter responses locally before showing them. Never print raw API envelopes, download_url fields, signed links or URLs with query strings. Select only the fixed model's id, vendor, hosting provider, protocols, reasoning options, aliases/upstream mapping and revision. For GitHub content reads, request only sha, content and encoding (for example gh api PATH --jq '{sha,content,encoding}'), decode the source internally and show the needed capability fields. The bundled --models command emits IDs and allowlisted owned_by metadata rather than raw envelopes. In the OpenAI-protocol catalog observed November 10, 2026, owned_by openai and zai matched those fixed-model families in company configuration; routing-service values or unknown labels do not establish a model family. Use that live metadata for a fixed model when it establishes the family, then verify its returned model. A requested-ID family label does not establish the mapping for a different returned ID. The tested Gateway routes also need the company fixed-model configuration, or an equivalent accessible approved source, to map returned IDs to their underlying provider families. Catalog metadata suffices only when it establishes both identifiers. The inspected Anthropic catalog omitted family metadata. For those tested Anthropic models, access to the current company fixed-model configuration (currently the GitHub source below) is required unless another accessible approved source independently establishes the same mapping. The assistant performs the lookup; the person need not learn gh or edit configuration. If repository access is unavailable, inspect an accessible approved company portal or catalog document for the same fixed-model family/protocol mapping. If no accessible source establishes it, mark that mapping unverified and explain the single access step needed, using the approved access guidance below. A successful reply or caller-supplied provider label alone cannot fill the gap; offer the manual route if appropriate.

2. Use the helper's offline check, then the authenticated catalog for the needed protocol:

```text
python3 /path/to/council/scripts/gateway_member.py --check
python3 /path/to/council/scripts/gateway_member.py --protocol openai --models
python3 /path/to/council/scripts/gateway_member.py --protocol anthropic --models
```

The fixed approved origin is https://ai-gateway.zende.sk. OpenAI protocol uses /openai/v1/models and /openai/v1/chat/completions. Anthropic protocol uses /anthropic/v1/models and /anthropic/v1/messages. The helper requests up to 1000 Anthropic catalog entries in one read, verified against the Gateway on November 10, 2026; it still reports catalog_incomplete if more remain. Both routes are text-only here: include relevant source/evidence in the review request. The model cannot inspect a local path or connected document itself.

The helper checks the documented CODEX_OPENAI_API_KEY environment variable, then an already installed aigw token command, capturing it internally. An explicit --token-env NAME or --token-file /absolute/approved/file selects another existing credential source. Never pass a token value as a command argument, print it, or paste it into chat. A credential source being present is not proof it is valid or entitled. Failure output includes its source name, never its value. A 401 from CODEX_OPENAI_API_KEY can mean a stale shell export: before asking for another sign-in, retry the helper with --token-source aigw, so the installed pinned token command can refresh its normal session without changing any environment variable. Preserve shell profiles and explicitly selected credential sources; never silently replace an explicit token file/environment choice. Record the nonsecret credential_selection policy in the setup checkpoint and restore or reconfirm an explicit interface before authentication on resume; follow resume.md.

Before trying aigw, save the setup checkpoint. Its token command may refresh its normal Gateway session or open browser sign-in when no saved session exists; the helper captures its output internally and bounds the attempt. A timeout does not complete sign-in or prove credentials invalid. If the interrupted attempt opened a browser page, that flow may no longer complete; close that page and use the explicit login command below. Missing aigw, command timeout and command failure have distinct reasons and next steps; do not turn every failure into another sign-in request. If needed, run the official pinned login command, let the person finish sign-in, then resume:

aigw --url https://ai-gateway.zende.sk login

The helper does not install aigw or export tokens into shell profiles. If no existing credential interface works and Gateway access is needed, inspect the current official aigw installation instructions for this execution platform and perform the supported setup. The documented Homebrew route requires the company tap; do not assume it applies to Windows/Linux or install a new runtime merely to use a Go example. Prefer an available approved credential interface. If the platform or policy blocks installation, report that exact limitation. Do not improvise an installer.

If credential discovery fails, inspect the actual existing approved integration's credential interface. Use an explicit source only after verifying it belongs to this Gateway. Do not read unrelated auth files or guess token-file paths from unrelated local installations.

## Test each provider

Select a current fixed model whose approved company configuration supports the selected protocol and maps it to a provider family. Do not use dynamic routed aliases such as zendesk.smart or zendesk.random to prove provider diversity.

For a named member, the returned ID must identify that requested fixed model through its approved id, aliases or upstream_model. A different or unmapped ID leaves that member unverified, even within the same family. For an unnamed member, a different fixed model counts only with its own current approved mapping and clear reporting of the actual model.

```text
python3 /path/to/council/scripts/gateway_member.py --protocol openai --model EXACT_MODEL --provider PROVIDER_FAMILY --smoke-test
python3 /path/to/council/scripts/gateway_member.py --protocol anthropic --model EXACT_MODEL --provider PROVIDER_FAMILY --smoke-test
```

Request --reasoning-effort high only when that model's approved protocol supports it. Review output defaults to 32768 tokens, while the fictional test defaults to 2048; set --max-completion-tokens explicitly if the model limit or user budget is lower. Observed November 10, 2026: the selected GPT/Opus/GLM routes completed non-streaming reviews with a 32768 cap. If catalog_incomplete is true and the intended model is absent, use its current approved company configuration to verify the fixed family and protocol, then run the helper smoke test directly. A completed reply with the verified returned-model mapping establishes availability; absence from a partial listing does not. This avoids improvised authenticated pagination calls. Omitted effort uses the provider default. The returned effort field records the request, not execution attestation.

The helper caps the JSON-encoded request and each response at 1 MiB. Keep the prompt comfortably below that cap because encoding adds overhead; select a smaller common evidence excerpt if needed, keeping the revised packet identical across members. Local prompt and encoded-request validation occur before credential retrieval. The helper honors HTTPS_PROXY/https_proxy and ALL_PROXY/all_proxy through an unauthenticated HTTP CONNECT proxy, with NO_PROXY/no_proxy bypass rules. TLS verification still targets the fixed Gateway origin, and the Gateway Authorization header is sent only through that TLS connection, never as a CONNECT header. HTTPS proxy URLs, embedded proxy credentials, SOCKS and malformed configurations return proxy_configuration_unsupported before credential retrieval; use an approved supported integration without changing proxy or sandbox restrictions. Proxy configuration has unit coverage, not live-proxy certification.

A tls_verification_failed result calls for an approved runtime with the system/company trust store; never disable certificate verification or interpret it as missing entitlement.

For a real review replace --smoke-test with --prompt-file /absolute/request.txt. Every member receives the same self-contained question and evidence in a separate request. Check a successful complete response, the returned model and its approved family mapping, and the semantic acceptance criteria from [setup.md](setup.md). Truncated, tool-call, refused and empty results do not count. For output_budget_exhausted, inspect the current model's maximum output and increase --max-completion-tokens within that limit and the user's review budget, then retry once. Reasoning can consume the output budget; do not interpret truncation as missing access or accept partial text. A catalog listing, provider label or successful HTTP request alone is insufficient.

## If sign-in or access is needed

Open https://ai-gateway.zende.sk/setup/codex and use Sign in with Okta if requested. Inspect the live approved instructions for the actual client and credential interface. This Codex setup page does not establish support for every other assistant.

Perform the smallest supported local setup action. At a required human sign-in, credential-entry or entitlement step, save the checkpoint, open the exact approved destination and explain one next action. Resume afterward. Never request a token in chat or reset/revoke an existing credential to test setup.

For access guidance the portal links #ask-productivity-ai:
https://app.slack.com/client/E030MJJ0BQF/C0AG97S0UKG

Prepare the access question if needed; do not send it without authorization. If access is still blocked after checking approved routes, offer the manual council fallback.

## Preserve existing settings

The Codex installer script retrieved November 10, 2026 changes the default provider, sets features.apps=false, touches auth.json, writes model catalogs/profiles and adds a token export to shell startup files. It was inspected, not executed. Do not run it automatically as council installation or imply it is a universal installer.

Prefer the direct helper or working invocation-only routes. For an actually needed persistent edit, follow setup.md's backup, documented isolation, comparison and rollback procedure. Do not invent profile formats, new adapters or unofficial routing software during setup.

## Primary company sources

- Current Gateway aliases, authentication and protocol-specific catalogs:
  https://github.com/zendesk/ai-gateway/blob/main/docs/MODEL_ALIASES.md
- Current fixed-model configurations and provider/protocol mapping:
  https://github.com/zendesk/ai-gateway/tree/main/internal/config/models
- Company setup page and linked script, inspected November 10, 2026:
  https://ai-gateway.zende.sk/setup/codex

- Official Gateway CLI installation, login and token interface:
  https://github.com/zendesk/ai-gateway-cli/blob/main/README.md
