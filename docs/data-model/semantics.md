# Claim graph semantics, schema `ceg-0.1.0`

This note defines the words the tables already use. It does not add objects that the code does not store.

## Three clocks

| Clock | Meaning in this version | If it is missing |
| --- | --- | --- |
| Valid time | The study-period interval copied from a temporal span on the same document | `valid_time_uncertainty` is `unknown` when no frame was found, or `ambiguous` when more than one frame was found. The interval is null. No date is filled in. |
| Assertion time | The document date | Stored with `assertion_time_uncertainty`. A filter `assertion_time_lte` keeps claims whose assertion time is present and on or before that date. |
| System time | When the pipeline wrote the event | Always set by the run. It is not a fact about the trial. |

Two claims with missing or disjoint valid times are not a numeric conflict and are not a supersession. Supersession is only a newer document version replacing an older version of the same document.

## Claim

A claim points at one entity, one predicate, one span, and one document version. The span's character offsets slice the original UTF-8 text. The sliced text is the span text. Highlighting uses those offsets. Plain text has no page and no bounding box.

Polarity, modality, and hedging are copied from the matched frame. They are not the output of a classifier.

`canonical_value` is the normalized quantity. `raw_token` is the characters that matched. Scale, when applied, is recorded on the claim. The pair assessment stores the absolute difference and the tolerance that were used.

## Entity

In this version an entity is a trial identifier. Resolution is an exact string match on that identifier. `resolution_confidence` is null. The note on the row says a calibrated probability is not yet measured. There is no merge or split operation.

## Confidence

`compose` multiplies calibrated components and skips nulls. A null is not treated as zero. If every component is null, the composed value is null and `calibration` is `not yet measured`. The components are extraction, resolution, source reliability, corroboration, temporal consistency, and verifier agreement. None of them are filled by the current pipeline.

Source reliability has no hand-set prior.

## Contradiction

A pair assessment joins two claims that share a trial and a predicate and come from different documents. `numeric_rule_v0` applies the pre-registered tolerances. `surface_string_baseline` compares raw tokens. The triage view lists only numeric-rule rows whose `predicted_incompatible` flag is set.

The subtype names the rule's reason, including `incompatible_values`, `rounding_resolved`, `scale_resolved`, `valid_time_unknown`, and `temporal_non_overlap`.

## Quotation

An answer state is `supported`, `contradicted`, or `insufficient`. A factual sentence in an answer is allowed when that sentence is exactly the cited span and the quotation check passes. The check is not a model entailment decision. `insufficient` is the state when the question's predicate has no extractor or no recorded claims to quote.

The answer builder does not read latent fixture values and does not use the word latent.

## Coverage and timeline

Expected slots come from `domain-packs/clinical/pack.json`. Coverage marks a slot missing when no claim with that predicate is stored on that document. The missing slot is an extractor gap.

A timeline bar exists only for an explicit valid-time start and end. Other claims are listed under intervals that are not drawn.

## Immutability

Objects arrive as events. Re-running the registered seed appends the same event ids and does not duplicate projection rows. Editing a projection row without an event is outside the model. The harness log is an output of `evaluate`, not an input the pipeline reads back.
