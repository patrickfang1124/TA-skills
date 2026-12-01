# AIAA / Ultimate Datadog logs — reference

Distilled from the internal Z2 article **"[Internal] Searching Datadog logs to troubleshoot AI agents
related issues"** (support.zendesk.com, article **8376862451994**; user-segment restricted / internal).
Related: article 9748424010266 (*AI Agent Logs: Agentic AI (Gen3)*) and 9744807452826 (*Understanding
the conversational flow for Advanced AI Agents using Agentic AI Gen 3* — defines Orchestrator / MAP /
Verbalizer / RAGA / TIA agents).

> Adapted historical reference, 2026-11-02, taken from `zendesk/ai-consultant-harness` as it stood on 2026-11-17. A Datadog connection, sign-in or generic account access does not prove AIAA index access. Discover the actual scoped read tools, verify the site/index, and use supplied exports or manual query handoff if inaccessible. Never expose hidden chain-of-thought; report observable events and a concise evidence-based diagnosis. Recheck current internal documentation for changed services or facets.

Operational search/latency guidance below was updated on 2026-11-17 from live connector behavior. This does not revalidate every historical documentation claim. Examples use placeholders only.

## Pick the right Datadog instance FIRST
Wrong site = zero results for every query, no matter the syntax. This is the #1 cause of "nothing matches".
- **US** bot (AI agents dashboard URL contains `us`, e.g. `dashboard.us.ultimate.ai`) →
  **https://zendesk.datadoghq.com/logs**
- **EU** bot → **https://app.datadoghq.eu/logs**

## Always begin the query with the index
```
index:ai-agents-product
```
AIAA logs live only in this index. Omit it and you're searching the wrong dataset.

## Services (the `service:` facet)

| `service:` | What it holds |
|---|---|
| **`ai-agents-gen3-engine`** | **Reasoning / decision trace.** Orchestrator Agent, Multi-agent Procedure execution (MAP), Verbalizer. This is where "why did it pick that procedure / branch / action" lives. |
| `ai-agents-gen3-engine-email-server` | Observed Gen3 synchronous email processing, procedure execution, escalation and final response generation. |
| **`ai-agents-raga`** | **Knowledge retrieval reasoning** — which articles were retrieved and why used/skipped. |
| `ai-agents-task-identification-service` | TIA — task/intent identification. |
| `ai-agents-api-integrations` | Customer API integration calls — input sent, full response, error body. |
| `ai-agents-chat-middleware` | Core conversation orchestrator (Messaging/Email/Voice); dialog flow processing. |
| `ai-agents-sunshine-automation` | Sunshine Conversations integration (Messaging) — escalations, pass-control. |
| `ai-agents-zendesk-support-automation` | Zendesk Support (ticketing) integration. |

There is **NO `ai-agents-ugpt` service** — that name came from a Slack description of "uGPT chain of
thought" but is not a real facet. Reasoning = `ai-agents-gen3-engine`.

## Conversation IDs — the critical gotcha
Two different ids, and **Gen3 matches only one of them**:

- **Platform Conversation ID (PCID)** — e.g. `<PLATFORM_ID>`. Facet: **`@conversationId`**.
  Found in Conversation logs → select conversation → **Details**. Also appears as `platformConversationId`
  and `conversation_id` in orchestration logs.
- **External / Ultimate Conversation ID** — e.g. `<EXTERNAL_ID>` (UUID). This is
  the id in the **AI agents dashboard conversation-log URL**, and appears as `externalConversationId` /
  `ultimate_conversation_id` in logs.
  **Gen3 facet: `@ai-agents.conversation_id`** — *the platform id does NOT return Gen3 results.*

Other useful facets: `@botId`, `@requestId` (UUID linking all logs across services for one request).

## Query recipes

Procedure reasoning (decision trace) for one conversation:
```
index:ai-agents-product service:ai-agents-gen3-engine @ai-agents.conversation_id:<EXTERNAL_ID>
```
Knowledge retrieval reasoning:
```
index:ai-agents-product service:ai-agents-raga *<EXTERNAL_ID>*
```
API call input/response/errors:
```
index:ai-agents-product service:ai-agents-api-integrations *<EXTERNAL_ID>*
```
Errors only (any service): append `status:error` as an additional check. HTTP 500s and semantic failures can also be logged at info level; zero matching error events does not prove a successful execution.

Message-text fallback — wildcard the raw IDs within a bounded time window:
```
index:ai-agents-product (*<EXTERNAL_ID>* OR *<PLATFORM_ID>*)
```
Wildcard syntax is two asterisks around the value: `*<ID>*`. A bare wildcard must not be assumed to search every structured attribute. Keep the confirmed attribute queries as well:

```
index:ai-agents-product (@ai-agents.conversation_id:<EXTERNAL_ID> OR @conversationId:<PLATFORM_ID> OR *<EXTERNAL_ID>*)
```

Once a request correlation ID has been confirmed, search its known attribute and, where the connector supports it, Datadog full-text search across attributes:

```
index:ai-agents-product (@ai-agents.conversation_id:<EXTERNAL_ID> OR @requestId:<REQUEST_ID> OR *:"<REQUEST_ID>")
```

Retain the original conversation as context, but do not require every linked event to contain it. Constrain numeric ticket/platform IDs with the confirmed bot/account and time window; unrelated ID collisions must not be merged. A dashboard access log can reveal the mapping between IDs through its URL, but its browsing timestamp does not represent customer-message processing.

**`requestId` chain:** run any query above, open a log, find `@requestId`, hover → ⋯ → **Filter by** →
now you see every successive call in that request across all services.

## Correlation-ID pivots and execution proof

After the first exact conversation match, collect only IDs visible in that result: platform/external conversation or ticket, bot/account, request/correlation, visitor/message/event, job/task/attempt, trace/span, procedure/execution, intent/use-case, shared procedure, action/API integration, LLM correlation/provider request, environment and block IDs. Keep an in-memory mapping with the event proving each link. A Kafka `correlationId` or LLM `consumer-trace-id` can connect services; a different provider request ID can represent another call within the same request, not necessarily a retry. Search useful IDs in the same narrow time window. These pivots can reveal earlier preprocessing failures, delivery events, the procedure snapshot and action sequence when logs do not carry the original conversation ID.

Read the tool's actual returned fields. A lightweight log query may expose only timestamp/service/status, while an available pattern-analysis view can return message samples. Such samples remain sampled: inspect event counts, sample limits and time coverage; narrow by service/time or paginate supported searches before making completeness claims. A rejected aggregation facet or empty APM trace lookup does not establish missing logs. Continue through supported log searches. Inspect operational events and concise outcomes without requesting or exposing hidden chain-of-thought.

An ID match does not prove execution. Procedure set/created/transformed events contain every configured action ID, including branches never reached. Require an execution/call event at the relevant timestamp; absence of that event means only that the action was configured or mentioned. Likewise, an action label ending in `Failure` is a semantic failure even when Datadog records the log as `status:info`.

Gen3 procedure snapshots may include iteration history and current outcome/session variables. Treat iteration history as historical corroboration, not the current response. A repeated cause is well supported only when all three align:

1. the same action/API integration failed in the current execution;
2. current outcome variables show the same invalid type or shape; and
3. history contains an exact validation error for that action and mismatch.

A common example is a native JSON array becoming serialized text. Validate the distinction without quoting customer payloads:

```json
{"items":[{"key":"value"}]}
```

versus:

```json
{"items":"[{\"key\":\"value\"}]"}
```

Recommend binding the earlier action's typed output directly to the later action's input and testing the emitted request body. Natural-language `SetValue` instructions or quoted `{{variable}}` interpolation may preserve the characters but lose the JSON type.

## Latency and recovery investigation

First identify the customer message/turn whose delay is being measured. Carry its linked message/event, platform/ticket and correlation IDs into a chronological, all-service search. Start before the first visible processing attempt and end after the observed reply/handoff; if either endpoint is missing, widen the bounded range once and describe any remaining coverage limit. Do not stop at a recent successful processing interval when an earlier attempt or ingress may exist.

Distinguish these observations:

- Inbound webhook/message received and job queued: establishes arrival at the observed integration; it need not be the time the customer composed or sent the message.
- Cleanup, task identification, retrieval and procedure/action execution: measure each evidenced stage. A procedure definition only lists possible actions; it does not establish executed work.
- Initial email verbalization and custom-instruction processing: these can be separate LLM calls. Where observed, `EmailCleanerPrompt`, `EmailTaskIdentificationPrompt`, `EmailVerbalizerPrompt` and `CustomInstructionPrompt` start/completion events or `latency_ms` values support attribution. Do not infer a model from a feature-flag name or use a configured timeout/token ceiling as elapsed time or actual token usage.
- Response generated versus reply sent/delivery acknowledged or handoff completed: report the actual endpoint supported by the logs. A service's "sent" confirmation does not establish inbox receipt/read or a human agent's response time.
- Failed attempt, silent interval and resumed processing: measure the interval; require explicit job/attempt/retry, backoff, lock or recovery events to explain it. A ticket's `updated_at` alone is not a message-arrival timestamp.

A provider HTTP 200 can precede an empty parsed result and an application HTTP 500. Likewise, a health line with `error_type=None` describes that measurement, not the whole conversation. Read adjacent outcome/application events on the same linked execution before concluding success.

Present total observed elapsed time, per-attempt/stage durations and unexplained intervals separately; overlapping stages must not be summed as if sequential. Include region/environment, explicit timestamp offsets/time zone, query windows and the key correlation IDs for reproduction. If an endpoint is unavailable, label the measured span as partial rather than end-to-end. Proposed fixes should target the observed failure; an unexplained delay warrants a specific queue/recovery investigation rather than a guessed retry policy.

## Saved views & dashboards (built by the AIAA team)
- Saved view: **"US – AI agents conversations (all services)"** (zendesk.datadoghq.com) and an **EU**
  equivalent — query all services for a conversation id at once.
- Dashboard: **Chat Middleware Stats** (messages per bot, reply types, failed escalations, error stream).
- Dashboard: **Race Conditions** (locking-mechanism conflicts — `"processing conflict for conversation …"`).

## Reading an exported log — what the lines mean

Sort ascending by timestamp, then look for:
- `source.type` on a message: `ultimate` = bot; `subtypes:["AI"]` = generative reply;
  `zd:agentWorkspace` = human agent; **`zd:agentCopilot`** = Copilot auto-assist suggestion (has
  `copilot.approved_by_user.id`).
- **`"No active reply found … triggering Gen 3 converse flow"`** (chat-middleware) = nothing scripted
  matched; the generative/agentic engine took over. The reasoning for what happened next is in
  `ai-agents-gen3-engine`, NOT in this line.
- **`switchboard:passControl` / "Escalating conversation…" / "Passing control…"** = handover to human.
- **`TicketResolutionDetectionEvent`** = the diagnostic summary. Key flags:
  - `escalation_detected: true|false`
  - `knowledge_retrieval_applied: false` → RAGA used **no** article in the reported event; confirm retrieval evidence before concluding a content gap
  - `agentic_actions_applied: false` → **no** procedure/action ran
  - `ai_agent_handled`, `resolution_tier` (`assisted` = escalated, not self-served)

### Two failure archetypes
1. **Config-correct escalation** — `knowledge_retrieval_applied:false` + `agentic_actions_applied:false`
   + `escalation_detected:true`. This event reports no retrieval/action and a handoff. It does not prove the cause or that the handoff was correct. Check retrieval, configuration, policy and error evidence before recommending a fix.
2. **Defect** — internal step text leaked to the customer (e.g. a tag-setting step that emitted
   *"say internal_tag"* as a visible message), a wrong branch, an API `status:error`, or a loop.
   Fix = the specific procedure/dialogue step.

## Product boundary
This all applies to **AIAA / the customer-facing AI Agent**. **Agent Copilot / auto-assist has no
reasoning logs and no decision trace view** — its troubleshooting is manual (restrict to a test group,
create tagged tickets, iterate on procedure content). Logs with `source.type: zd:agentCopilot` are
Copilot suggestions; "why did Copilot suggest that" has no Datadog answer.
