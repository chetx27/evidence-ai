# ADR 0003: A closed sentence-frame extractor

## Status

Accepted for version 0.1.0. Identifier: `clinical_pattern_v0`.

## Context

Extraction has to be reproducible on a laptop with no model weights. The fixture sentences are generated from the same frames the extractor matches. One sample size is spelled out in words so that a miss is part of the fixture.

## Decision

The extractor matches registered line patterns for `sample_size`, `hazard_ratio`, and `hba1c_change`, plus one study-period pattern. Modality, polarity, and hedging come from the frame definition. The extractor records no probability. If a line matches more than one frame, materialization stops rather than picking a winner.

Distractor lines that mention sites, confidence intervals, or week numbers are not frames, so they do not become claims.

## Alternatives set aside for this version

- A learned clinical extractor. Set aside because it would need weights, a labeled training split, and a calibration report that this version does not have.
- An instruction-following model over the document text. Set aside for the same reason, and because the output would not be a stable function of the seed.

## Consequences

High recall on declared frames is expected and is not evidence that the extractor works on other wording. The known miss is the spelled-out sample size on `SYNTH-008` publication. Coverage reports that miss as a gap. The gap text says the measurement was not recorded by the extractor. It does not say the trial lacks a sample size.
