"""Read-only views over claims that are already in the projection.

Coverage compares the domain pack's expected slots with recorded claims.
A missing slot is an extractor gap. It is not a statement that the trial
lacks the measurement. Timeline bars copy valid-time fields. Unknown and
ambiguous intervals are listed and are not drawn.
"""

from __future__ import annotations

from typing import Any

COVERAGE_NOTE = (
    "A missing slot means the frame extractor recorded no claim for that predicate "
    "on that document. It does not mean the measurement is absent from the trial."
)
TIMELINE_NOTE = (
    "Study-period bars are copied from claim valid times. "
    "Unknown or ambiguous intervals are listed and are not drawn. "
    "No date is invented to fill a gap."
)
CLAIM_NOTE = (
    "Claims on the latest document version. "
    "A null confidence has not been calibrated. It is not zero."
)
ENTITY_NOTE = (
    "Trial identifiers are matched exactly. Resolution confidence is not yet measured."
)


def slot_coverage(
    versions: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    pack: dict[str, Any],
) -> dict[str, Any]:
    expected_map = pack["expected_slots_by_doc_type"]
    found: dict[tuple[str, str], int] = {}
    for claim in claims:
        key = (claim["document_id"], claim["predicate"])
        found[key] = found.get(key, 0) + 1
    documents = []
    gaps = []
    missing_slots = 0
    for version in versions:
        doc_type = version.get("doc_type") or ""
        expected = list(expected_map.get(doc_type, []))
        present = []
        missing = []
        for predicate in expected:
            if found.get((version["document_id"], predicate), 0) > 0:
                present.append(predicate)
            else:
                missing.append(predicate)
        row = {
            "document_id": version["document_id"],
            "external_key": version["external_key"],
            "doc_type": version.get("doc_type"),
            "trial_id": version.get("trial_id"),
            "expected": expected,
            "present": present,
            "missing": missing,
        }
        documents.append(row)
        if missing:
            gaps.append(row)
            missing_slots += len(missing)
    return {
        "note": COVERAGE_NOTE,
        "pack_id": pack["pack_id"],
        "pack_version": pack["version"],
        "documents": documents,
        "gaps": gaps,
        "missing_slots": missing_slots,
        "documents_with_gaps": len(gaps),
    }


def study_timeline(
    versions: list[dict[str, Any]],
    claims: list[dict[str, Any]],
) -> dict[str, Any]:
    by_trial: dict[str, dict[str, Any]] = {}
    for version in versions:
        trial_id = version.get("trial_id")
        if not trial_id:
            continue
        bucket = by_trial.setdefault(
            trial_id,
            {"intervals": {}, "unselected": [], "assertions": []},
        )
        bucket["assertions"].append(
            {
                "document_id": version["document_id"],
                "external_key": version["external_key"],
                "doc_type": version.get("doc_type"),
                "document_date": version.get("document_date"),
                "document_date_uncertainty": version.get("document_date_uncertainty"),
            }
        )
    for claim in claims:
        trial_id = claim.get("trial_id")
        if not trial_id:
            continue
        bucket = by_trial.setdefault(
            trial_id,
            {"intervals": {}, "unselected": [], "assertions": []},
        )
        start = claim.get("valid_time_start")
        end = claim.get("valid_time_end")
        uncertainty = claim.get("valid_time_uncertainty")
        if uncertainty != "explicit" or not start or not end:
            bucket["unselected"].append(
                {
                    "claim_id": claim["claim_id"],
                    "predicate": claim["predicate"],
                    "external_key": claim.get("external_key"),
                    "valid_time_uncertainty": uncertainty,
                }
            )
            continue
        key = (start, end, uncertainty)
        slot = bucket["intervals"].setdefault(
            key,
            {
                "valid_time_start": start,
                "valid_time_end": end,
                "valid_time_uncertainty": uncertainty,
                "claim_count": 0,
                "predicates": set(),
            },
        )
        slot["claim_count"] += 1
        slot["predicates"].add(claim["predicate"])
    trials = []
    for trial_id in sorted(by_trial):
        bucket = by_trial[trial_id]
        intervals = []
        for slot in bucket["intervals"].values():
            intervals.append(
                {
                    "valid_time_start": slot["valid_time_start"],
                    "valid_time_end": slot["valid_time_end"],
                    "valid_time_uncertainty": slot["valid_time_uncertainty"],
                    "claim_count": slot["claim_count"],
                    "predicates": sorted(slot["predicates"]),
                }
            )
        intervals.sort(key=lambda item: (item["valid_time_start"], item["valid_time_end"]))
        assertions = sorted(
            bucket["assertions"],
            key=lambda item: (item["document_date"] or "", item["external_key"]),
        )
        unselected = sorted(bucket["unselected"], key=lambda item: item["claim_id"])
        trials.append(
            {
                "trial_id": trial_id,
                "intervals": intervals,
                "unselected": unselected,
                "assertions": assertions,
            }
        )
    return {"note": TIMELINE_NOTE, "trials": trials}
