# Interface readiness

Use the parts that apply to the operation in question. Record a missing detail
as an unknown with an owner. Never invent a value.

## Contract and data

- Name the operation, the owning team, the version, the environment, the base
  URL, the method and the path. A named application or a screenshot of a
  workflow is not an API contract.
- Find out how the right record is identified: account, order, product or
  another key. Check search, ambiguous matches, no match, and how identifiers
  map between systems.
- Read sanitized example requests and responses: required fields, types,
  pagination, error bodies, and what empty or null means.
- Name the system of record and how fresh the data must be. For writes, find
  out how success is confirmed, how duplicates are handled and how to recover.

## Identity and connectivity

- Name the caller, who owns the credential, its scope, the supported
  authentication method and where the secret is stored. Never ask for a secret
  in chat or put one in a file.
- Find out how the user's identity reaches the receiving system and how that
  system checks the user owns the record.
- Record network limits, and check reachability from the real caller. A
  request that works from a laptop does not prove a hosted action can reach the
  endpoint.
- For flows that depend on a signed-in user, cover signed out, signing in
  mid-conversation, an expired session, sign-out and switching accounts.

## Execution and policy

- Get current numbers for volume, bursts, rate limits, timeouts, retries and
  concurrency. Do not reuse numbers from another customer or an old project.
- Get the real business rules (refunds, eligibility, approvals) from their
  owner. What the endpoint allows is not the policy.
- Say what proves the business operation finished. An HTTP 200 alone may not.
- Name the test data, the failure cases, the clean-up and who runs acceptance
  testing.

## Readiness, per operation

- **Ready for a mock:** the interface and synthetic examples are defined well
  enough for a mock. Real connectivity is unverified.
- **Ready for integration testing:** a test interface, access, mapping and
  acceptance cases exist. Say whether a call has actually been made.
- **Ready for customer acceptance testing:** the tested integration, the
  customer's remaining checks, an environment and an owner are all known.
- **Production readiness open:** name the missing deployment, operations or
  acceptance item. A passing sandbox test is not production approval.

End with the exact artifact or observation that moves the operation forward.
