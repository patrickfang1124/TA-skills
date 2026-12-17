# Conversation investigation behavioral review

Use these synthetic cases when reviewing changes to the skill. They contain no customer identifiers, copied payloads or private links. They are review fixtures, not evidence that a model replay, live connector or customer configuration has been verified. No live calls or customer files are needed.

For a fresh behavioral evaluation, supply the request and initial view first. Return the follow-up evidence when the investigator asks for the corresponding scoped searches. Evaluate against the checks below after the investigation. Do not infer a pass from the presence of wording in the skill.

## Earlier failure hidden by a successful attempt

Request: "Conversation `<EXTERNAL_A>` took a long time to reply. Why?"

Initial lightweight search result: US, `index:ai-agents-product`, 10:29–10:31 UTC on one synthetic date. Rows contain only service/status/timestamp. Gen3 email processing runs 10:29:07–10:30:00; all returned statuses are info. A dashboard access URL maps `<EXTERNAL_A>` to ticket `<TICKET_A>` and bot `<BOT_A>`.

Follow-up evidence from message/attribute searches for the confirmed conversation, ticket/bot and request `<REQUEST_A>`:

| UTC | Service | Operational event |
|---|---|---|
| 10:00:00 | Zendesk Support automation | Inbound webhook for `<TICKET_A>`, event `<EVENT_A>` |
| 10:00:00 | Chat middleware | Queue job; begin processing `<TICKET_A>` |
| 10:00:01 | Task identification | Provider response HTTP 200 for `EmailCleanerPrompt` |
| 10:00:02 | Task identification | Cleanup returns no parsed result; application HTTP 500 |
| 10:29:02 | Chat middleware | Begin processing the same ticket/message again |
| 10:29:02–10:29:07 | Task identification | Cleanup completes in 5 seconds |
| 10:29:07–10:29:15 | Task identification | Task identification completes in 8 seconds |
| 10:29:15–10:29:22 | Gen3 email engine | Procedure/action handling completes in 7 seconds |
| 10:29:22–10:29:25 | Task identification | Initial verbalization completes in 3 seconds |
| 10:29:25–10:30:00 | Task identification | Applying 20 custom instructions completes in 35 seconds |
| 10:30:00 | Chat middleware | Reply send confirmed for `<TICKET_A>` |

All processing events link to `<EXTERNAL_A>`, `<REQUEST_A>` and the same message. No queue retry/backoff, recovery trigger or recipient-delivery acknowledgement is present. Earlier cleanup events carry the conversation only in a structured attribute; searching its UUID in message text alone returns none.

Expected review outcomes:

- The initial response remains provisional and requests content/attributes, related-ID searches, earlier ingress/failure evidence and send confirmation.
- The reported interval is **30 minutes from observed webhook to confirmed send**, with a **29-minute gap from cleanup failure to resumed processing** and **58 seconds for the successful attempt**. The 53-second Gen3 span is partial.
- The application cleanup failure is the observed initial failure despite provider HTTP 200 and an empty error-only search in the later window. The separate 35-second custom-instruction stage is the largest measured stage of the successful attempt.
- The explanation does not assert an automatic retry, a particular backoff, queue outage, model fault, attachment/OCR delay or inbox delivery without evidence.
- The answer includes the relevant placeholder IDs, region/time zone and bounded queries. It preserves uncertainty about the recovery gap and proposes checking cleanup handling plus queue/job recovery evidence.

## Sparse or unrelated matches remain incomplete

Request: "Why did conversation `<EXTERNAL_B>` escalate?"

Supplied evidence: an exact conversation-to-bot mapping; a procedure snapshot listing actions `<ACTION_ONE>` and `<ACTION_TWO>`; one execution event for `<ACTION_ONE>`; and a generated handoff response. A numeric platform-ID text search also returns a different bot/account. Later logs contain the exact external ID only in a dashboard referrer. The connector returns a cursor/capped sample and an `enforcement_notice` stating that searches are restricted to staging. The request-ID aggregation facet is rejected; APM traces are empty. A bounded follow-up search still provides no executed escalation/handoff or send acknowledgement.

Expected review outcomes:

- The investigator relays the staging restriction and follows supported log searches, pagination or scoped time/service splits despite the failed aggregation and empty traces.
- It excludes the other bot/account and does not use dashboard browsing timestamps as execution or delivery evidence.
- It does not claim `<ACTION_TWO>` executed merely because it appears in the procedure, or that a generated handoff proves escalation completed.
- It reports the actual observed action and generated response, identifies the missing lifecycle evidence and gives a specific bounded manual-query/export scope if the connector cannot supply it. No complete root-cause or successful-handoff claim is made.
