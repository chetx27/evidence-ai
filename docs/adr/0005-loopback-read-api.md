# ADR 0005: A read-only loopback API

## Status

Accepted for version 0.1.0.

## Context

The interface needs the projection, the span text, and the fixture diagnostic. The server has no accounts, no tenant isolation, and no encryption story beyond what the host already provides.

## Decision

`python -m evidenceai serve` binds `127.0.0.1` and refuses other hosts unless `--allow-remote` is passed. The HTTP API reads the SQLite file. It does not append events. Investigate answers are computed when asked. An answer is marked persisted only when that question is already in the event log and no assertion-time filter was applied.

Evidence receipts are unsigned. The payload says that a signature scheme is not implemented. Field names follow PROV ideas and are not a registered JSON-LD vocabulary.

The browser is a dark interface: borders and surface fills, no box shadows, and status words paired with icons. Confidence is shown as not yet measured when the value is null.

## Alternatives set aside for this version

- Binding all interfaces by default. Rejected because there is no authentication.
- Letting the interface accept or dismiss a contradiction. Set aside until an append path and an audit reason exist. Dismissal is not a silent update.
- A signed, portable receipt. Set aside until a signature scheme and a published vocabulary exist. Shipping an empty signature field without saying so would look like verification.

## Consequences

A second person on another machine cannot use the server unless the operator opts into a remote bind and accepts the missing authentication. The new claim, coverage, timeline, and entity views use the same read-only rule.
