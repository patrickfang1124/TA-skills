# Design checklist

Work through this before calling the document's content finished. Each line is
a question the page must answer, or mark as open with an owner.

## Evidence

- Is every claim labeled Confirmed, Assumed or Unknown, using the same labels
  as the discovery record?
- Is each source cited next to the claim it supports? Use primary sources: the
  product's official documentation, the customer's API contract, the saved
  configuration. A summary of a source is not the source.
- Does each claim name where it was observed: a mock, the sandbox, or
  production? A sandbox pass is not production approval.

## Requirements and checks

- Does every requirement ID from discovery appear, with the behavior that
  meets it and the acceptance check that proves it, or an explicit "open"?
- Is each check marked proposed, run or accepted, accurately?

## Responsibilities

- Are the owners separate: customer build, Zendesk configuration, TA guidance,
  customer acceptance testing and sign-off? Unagreed owners are marked
  "proposed".

## Flow and data

- Is it clear where identity comes from, and how each system checks it?
- Are identifiers, field mappings and the system of record defined once?
- For anything that writes data: what happens on retry, on a duplicate, on
  partial failure, and how is it recovered or rolled back?
- Does the diagram agree with the written criteria?

## Before it goes out

- Nothing in the page authorizes changing the customer's system.
- The internal notes hold everything the customer must not see.
- The customer-safe check has run and the TA has reviewed the pictures.
