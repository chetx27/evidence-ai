# ADR 0004: Numeric comparison against a surface-string baseline

## Status

Accepted for version 0.1.0. Methods: `numeric_rule_v0` and `surface_string_baseline`.

## Context

The same trial states a quantity in more than one document. Some differences are scale or rounding. Some are disagreements. A reader who compares the raw strings treats trailing zeros and unit scale as conflicts.

## Decision

Tolerances and scale rules live in `eval/preregistration_ebsynth_v0.json`, which was written before measurement. Counts match exactly after scale normalization. A token marked thousand is multiplied by 1000. A fraction is multiplied by 100 and compared as a percent. Ratio tolerance is 0.005 absolute. Percent tolerance is 0.05 absolute.

Pairs whose valid-time intervals are missing or disjoint are not called numeric conflicts. The rule does not invent an interval in order to compare them.

The surface-string baseline compares raw tokens. Both methods are stored. The harness scores both against latent equality because this corpus is synthetic. The answer path does not read latent values.

## Alternatives set aside for this version

- Tuning the tolerance after reading the harness log. Rejected. The near-match that the tolerance leaves as a conflict is part of the registered fixture.
- Calling non-overlap a supersession. Rejected. Missing or disjoint valid time is reported as a time relation, not as a newer fact replacing an older one.

## Consequences

The headline comparison in `eval/logs/gate1.json` is a census of this fixture. It is not a test of hypothesis H2 and not a claim about other corpora. Investigators see the numeric-rule conflicts in the triage view, with both spans quoted.
