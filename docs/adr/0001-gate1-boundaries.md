# ADR 0001: Gate 1 stops at one synthetic English slice

## Status

Accepted for version 0.1.0.

## Context

The research program names PDF parsing, OCR, learned extractors, entity-resolution models, Hindi, Kannada, authentication, pilots, and a user study. The locked constraints are one person, local CPU, no model spend, and no weights on disk.

## Decision

Version 0.1.0 implements one flagship slice: 50 synthetic English trial texts, frame extraction for three predicates, one numeric contradiction rule, one surface-string baseline, quotation-checked answers, a loopback read API, and a browser interface over that API.

The clinical pack names Hindi and Kannada as planned languages. They are not implemented. `all_cause_mortality` is an ontology slot with no extractor.

## Alternatives set aside for this version

- A multi-domain corpus. Set aside because the slice had to be inspectable by hand.
- Installing or calling a model to widen extraction. Set aside because no weights are installed and no API budget is available.
- Treating the interface as a chat product. Set aside because a claim with a span is the unit the rest of the system stores.

## Consequences

The repository can be run and scored without network access to a model. It cannot claim coverage of real trials, scanned documents, or any language other than English. Those limits are written in the charter and shown in the interface copy.
