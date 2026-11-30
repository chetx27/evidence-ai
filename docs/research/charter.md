# Research charter

This charter records the assumptions, aims, and measurement boundary for EvidenceAI 0.1.0. It is not a results paper. No sentence here is an experimental finding.

## Assumptions locked for this repository

| Parameter | Locked value |
| --- | --- |
| Flagship | Synthetic clinical trial documents: registry, protocol, publication, press release, and regulatory summary for the same fictional trial |
| Team | One person |
| Compute | Local CPU. No paid model API. No model weights installed |
| Deployment | One process on loopback. No authentication |
| Pilots | None |
| Language in the fixture | English. Hindi and Kannada are named in the clinical pack and are not implemented |

Every generated document is labeled synthetic. Compounds run from `ZQ-17` upward. The corpus is not a set of real trials, patients, or publications.

## What this repository is

A claim is the atomic record: who asserted what, on which span, over which valid-time interval, with which hedging, and with uncertainty left null until a calibration run exists. Documents, entities, and passages are supporting structure.

The implemented path is a specification-fixed generator, a sentence-frame extractor, a numeric comparison rule, a surface-string baseline, a quotation check, and a read interface. It is not a chatbot over retrieved passages.

## Specific aims

These are hypotheses. This repository has not tested them. `eval/logs/gate1.json` records `research_hypotheses_h1_through_h6` as not measured.

| Aim | Hypothesis | Status |
| --- | --- | --- |
| Claim graph | H1. A claim-centric bitemporal graph with decomposed confidence supports contradiction, timeline, and attribution better than an entity-centric graph built from the same extractions. | Not tested. No entity-centric graph is built. Confidence components are null. |
| Contradiction typing | H2. A typed rule layer has a lower false-conflict rate at equal recall than an NLI-only or model-only judge. | Not tested as H2. The fixture compares `numeric_rule_v0` with `surface_string_baseline` only. That comparison is a census of EB-Synth v0. |
| Independence | H3. Modeling copying and extractor noise improves truth estimates over counting corroboration. | Not tested. No dependence model is implemented. |
| Link discovery | H4. Path evidence plus a null model reduces false leads versus co-occurrence. | Not tested. No link-discovery ranker is implemented. |
| Attribution | H5. Span verification plus abstention improves citation precision versus retrieval with citations. | Not tested as H5. Shipped factual sentences must be the cited span. That check is not an entailment model. |
| Human use | H6. Investigators using the system find more true issues per hour, with less over-reliance, than search plus a chat model. | Not tested. No participant session has been run. |

## Pre-registration already on disk

`eval/preregistration_ebsynth_v0.json` was written before the fixture diagnostic. It fixes the seed `20261126`, the numeric tolerances, and the headline metric for that fixture: false-conflict rate. Deviations from that file are not permitted by editing the log. The log is `eval/logs/gate1.json`.

A score on EB-Synth v0 is a census of that generator. It is not a generalization claim, a significance claim, or a comparison against a published system.

## What a run of this tree does

`python -m evidenceai slice` builds 50 synthetic English texts, an append-only event log, and a relational projection. `python -m evidenceai harness` scores that database. `python -m evidenceai retrieve` writes the BM25 census for the three registered questions. `python -m evidenceai serve` reads it on `127.0.0.1`.

The read interface can list claims, show expected-slot gaps, draw study-period intervals that were stored on claims, and open trial entities. A gap means the frame extractor recorded no claim. It does not mean the trial lacks the measurement. An unknown or ambiguous interval is listed and is not drawn.

## What has not been measured

Calibration (ECE, Brier), an LLM-only baseline, multilingual disparity, a user study, signed receipts, and hypotheses H1 through H6. Null confidence is not zero. Source reliability priors are not applied.

## Threats that apply to the current fixture

- The generator and the extractor share sentence frames. Extraction recall on declared frames is partly by construction. The spelled-out sample size in `SYNTH-008` is the registered case the frames miss.
- Latent values exist because the corpus is synthetic. The answer path does not read them. A latent-derived false-conflict rate cannot be computed the same way on documents that have no latent.
- One numeric tolerance is tight enough that a pre-registered near-match remains a false conflict. Changing the tolerance after seeing the log would be a deviation.
- There is no authentication. The server refuses a non-loopback bind unless `--allow-remote` is set.

## Ethics boundary for this version

No human subjects, no patient records, and no pilot deployment. A later user study needs a protocol and an ethics review before anyone is recruited. This document does not provide that protocol.
