from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from evidenceai import __version__
from evidenceai.audit import event_detail, event_page, provenance_report
from evidenceai.confidence import compose
from evidenceai.constants import RULE_METHOD, SCHEMA_VERSION
from evidenceai.evaluation import evaluate
from evidenceai.explore import CLAIM_NOTE, ENTITY_NOTE, slot_coverage, study_timeline
from evidenceai.investigate import build_answer
from evidenceai.pack import load_pack
from evidenceai.readmodel import (
    artifact,
    assessment,
    claim,
    completion,
    document_latest,
    entity_by_id,
    latest_claims,
    latest_versions,
    list_entities,
    object_text,
    rule_conflicts,
    run_row,
    spans_for_ids,
    spans_for_version,
    stored_answer,
    stored_answer_by_id,
)
from evidenceai.readmodel import (
    span as load_span,
)
from evidenceai.retrieve import index_claims, score_registered, search_claims
from evidenceai.store import Database, rows

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_AS_OF_NOTE = (
    "Documents whose assertion date is missing or later than this cutoff are omitted. "
    "They are not treated as earlier evidence."
)


class InvestigateBody(BaseModel):
    question: str = Field(min_length=1)
    assertion_time_lte: Optional[str] = None


def bind_is_allowed(host: str, allow_remote: bool) -> bool:
    return allow_remote or host in LOOPBACK_HOSTS


def create_app(db_path: Path) -> FastAPI:
    app = FastAPI(title="EvidenceAI", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    def open_db() -> Database:
        if not Path(db_path).exists():
            raise HTTPException(status_code=503, detail="slice_database_missing")
        return Database(db_path, readonly=True)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        ready = Path(db_path).exists()
        return {
            "status": "ok",
            "version": __version__,
            "schema_version": SCHEMA_VERSION,
            "database": "ready" if ready else "missing",
        }

    @app.get("/api/case")
    def case() -> dict[str, Any]:
        db = open_db()
        try:
            stored = artifact(db.conn, "case")
            if stored is None:
                raise HTTPException(status_code=503, detail="case_artifact_missing")
            body = stored["body"]
            run = run_row(db.conn, "run_ebsynth_v0_20261126")
            done = completion(db.conn, "run_ebsynth_v0_20261126")
            conflicts = rule_conflicts(db.conn)
            return {
                "case_id": body["case_id"],
                "corpus_label": body["corpus_label"],
                "disclaimer": body["disclaimer"],
                "standing_disclaimer": body["standing_disclaimer"],
                "pack_id": body["pack_id"],
                "pack_version": body["pack_version"],
                "schema_version": body["schema_version"],
                "extractor_id": body["extractor_id"],
                "preregistration_id": body["preregistration_id"],
                "registered_questions": body["registered_questions"],
                "counts": done["counts"] if done else None,
                "run_status": done["status"] if done else "not_completed",
                "duration_seconds": done["duration_seconds"] if done else None,
                "triage_conflicts": len(conflicts),
                "seed": run["seed"] if run else None,
            }
        finally:
            db.close()

    @app.get("/api/documents")
    def documents() -> dict[str, Any]:
        db = open_db()
        try:
            items = []
            for version in latest_versions(db.conn):
                items.append(_document_summary(version))
            return {"documents": items}
        finally:
            db.close()

    @app.get("/api/documents/{document_id}")
    def document_detail(document_id: str) -> dict[str, Any]:
        db = open_db()
        try:
            version = document_latest(db.conn, document_id)
            if version is None:
                raise HTTPException(status_code=404, detail="document_not_found")
            try:
                text = object_text(db.path, version["content_hash"])
            except RuntimeError as exc:
                raise HTTPException(status_code=500, detail=str(exc)) from exc
            span_rows = spans_for_version(db.conn, version["document_version_id"])
            claim_rows = rows(
                db.conn,
                """
                SELECT c.* FROM claims c
                WHERE c.document_version_id = ?
                ORDER BY c.claim_id
                """,
                (version["document_version_id"],),
            )
            return {
                **_document_summary(version),
                "text": text,
                "page": None,
                "page_note": "text/plain has no pages. Highlights use character offsets.",
                "bounding_box": None,
                "spans": [_span_public(row) for row in span_rows],
                "claims": [_claim_public(row) for row in claim_rows],
            }
        finally:
            db.close()

    @app.get("/api/contradictions")
    def contradictions(assertion_time_lte: Optional[str] = None) -> dict[str, Any]:
        cutoff = _require_date(assertion_time_lte)
        db = open_db()
        try:
            items = []
            for row in rule_conflicts(db.conn, assertion_time_lte=cutoff):
                items.append(
                    {
                        "assessment_id": row["assessment_id"],
                        "trial_id": row["trial_id"],
                        "predicate": row["predicate"],
                        "subtype": row["subtype"],
                        "raw_token_a": row["raw_token_a"],
                        "raw_token_b": row["raw_token_b"],
                        "canonical_a": row["canonical_a"],
                        "canonical_b": row["canonical_b"],
                        "abs_difference": row["abs_difference"],
                        "tolerance": row["tolerance"],
                        "rationale": row["rationale"],
                    }
                )
            return {
                "method": RULE_METHOD,
                "note": (
                    "Triage lists pairs the numeric rule classified as incompatible_values. "
                    "Resolved scale and rounding pairs are excluded. "
                    "No source is selected as correct."
                ),
                "assertion_time_lte": cutoff,
                "contradictions": items,
            }
        finally:
            db.close()

    @app.get("/api/contradictions/{assessment_id}")
    def contradiction_detail(assessment_id: str) -> dict[str, Any]:
        db = open_db()
        try:
            row = assessment(db.conn, assessment_id)
            if row is None or row["method"] != RULE_METHOD:
                raise HTTPException(status_code=404, detail="contradiction_not_found")
            if row["predicted_incompatible"] != 1:
                raise HTTPException(status_code=404, detail="contradiction_not_in_triage")
            return {
                "assessment_id": row["assessment_id"],
                "method": row["method"],
                "subtype": row["subtype"],
                "rationale": row["rationale"],
                "abs_difference": row["abs_difference"],
                "tolerance": row["tolerance"],
                "valid_time_relation": row["valid_time_relation"],
                "left": _side(db, row["claim_id_a"]),
                "right": _side(db, row["claim_id_b"]),
            }
        finally:
            db.close()

    @app.post("/api/investigate")
    def investigate(body: InvestigateBody) -> dict[str, Any]:
        if body.assertion_time_lte is not None and _DATE.match(body.assertion_time_lte) is None:
            raise HTTPException(status_code=400, detail="assertion_time_lte_must_be_iso_date")
        db = open_db()
        try:
            existing = stored_answer(db.conn, body.question)
            persisted = existing is not None and body.assertion_time_lte is None
            return build_answer(
                db.conn,
                body.question,
                assertion_time_lte=body.assertion_time_lte,
                persisted=persisted,
            )
        finally:
            db.close()

    @app.get("/api/evaluation")
    def evaluation() -> dict[str, Any]:
        db = open_db()
        try:
            return evaluate(db)
        finally:
            db.close()

    @app.get("/api/answers/{answer_id}/receipt")
    def receipt(answer_id: str) -> dict[str, Any]:
        db = open_db()
        try:
            row = stored_answer_by_id(db.conn, answer_id)
            if row is None:
                raise HTTPException(status_code=404, detail="answer_not_in_event_log")
            body = row["body"]
            return {
                "type": "EvidenceReceipt",
                "schema_version": SCHEMA_VERSION,
                "signature": None,
                "signature_note": "Unsigned. A signature scheme is not implemented.",
                "vocabulary_note": (
                    "Field names are aligned with W3C PROV concepts. "
                    "This is not a registered JSON-LD vocabulary."
                ),
                "answer_id": body["answer_id"],
                "question": body["question"],
                "state": body["state"],
                "method": body["method"],
                "quotations": body.get("quotations", []),
                "limitations": body.get("limitations", []),
            }
        finally:
            db.close()

    @app.get("/api/claims")
    def claims(
        trial_id: Optional[str] = None,
        predicate: Optional[str] = None,
        assertion_time_lte: Optional[str] = None,
    ) -> dict[str, Any]:
        cutoff = _require_date(assertion_time_lte)
        db = open_db()
        try:
            trial = _clean(trial_id)
            chosen = _clean(predicate)
            all_rows = latest_claims(db.conn)
            shown = latest_claims(
                db.conn,
                trial_id=trial,
                predicate=chosen,
                assertion_time_lte=cutoff,
            )
            return {
                "note": CLAIM_NOTE,
                "trial_id": trial,
                "predicate": chosen,
                "assertion_time_lte": cutoff,
                "facets": {
                    "trials": sorted({row["trial_id"] for row in all_rows}),
                    "predicates": sorted({row["predicate"] for row in all_rows}),
                },
                "claims": _explorer_claims(db, shown),
            }
        finally:
            db.close()

    @app.get("/api/coverage")
    def coverage(assertion_time_lte: Optional[str] = None) -> dict[str, Any]:
        cutoff = _require_date(assertion_time_lte)
        db = open_db()
        try:
            payload = slot_coverage(
                _versions_as_of(latest_versions(db.conn), cutoff),
                latest_claims(db.conn, assertion_time_lte=cutoff),
                load_pack(),
            )
            payload["assertion_time_lte"] = cutoff
            payload["as_of_note"] = _AS_OF_NOTE if cutoff else None
            return payload
        finally:
            db.close()

    @app.get("/api/timeline")
    def timeline(assertion_time_lte: Optional[str] = None) -> dict[str, Any]:
        cutoff = _require_date(assertion_time_lte)
        db = open_db()
        try:
            payload = study_timeline(
                _versions_as_of(latest_versions(db.conn), cutoff),
                latest_claims(db.conn, assertion_time_lte=cutoff),
            )
            ids = {row["trial_id"]: row["entity_id"] for row in list_entities(db.conn)}
            for trial in payload["trials"]:
                trial["entity_id"] = ids.get(trial["trial_id"])
            payload["assertion_time_lte"] = cutoff
            payload["as_of_note"] = _AS_OF_NOTE if cutoff else None
            return payload
        finally:
            db.close()

    @app.get("/api/entities")
    def entities() -> dict[str, Any]:
        db = open_db()
        try:
            recorded = list_entities(db.conn)
            counts: dict[str, int] = {}
            for row in latest_claims(db.conn):
                counts[row["entity_id"]] = counts.get(row["entity_id"], 0) + 1
            return {
                "note": ENTITY_NOTE,
                "entities": [
                    _entity_public(row, counts.get(row["entity_id"], 0)) for row in recorded
                ],
            }
        finally:
            db.close()

    @app.get("/api/entities/{entity_id}")
    def entity_detail(entity_id: str) -> dict[str, Any]:
        db = open_db()
        try:
            row = entity_by_id(db.conn, entity_id)
            if row is None:
                raise HTTPException(status_code=404, detail="entity_not_found")
            claim_rows = latest_claims(db.conn, trial_id=row["trial_id"])
            return {
                **_entity_public(row, len(claim_rows)),
                "claims": _explorer_claims(db, claim_rows),
            }
        finally:
            db.close()

    @app.get("/api/search")
    def search(
        q: Optional[str] = None,
        limit: int = Query(default=20, ge=1, le=50),
    ) -> dict[str, Any]:
        query = _clean(q)
        if query is None:
            raise HTTPException(status_code=400, detail="query_required")
        db = open_db()
        try:
            return search_claims(index_claims(db.conn), query, limit=limit)
        finally:
            db.close()

    @app.get("/api/retrieval")
    def retrieval() -> dict[str, Any]:
        db = open_db()
        try:
            return score_registered(db.conn)
        finally:
            db.close()

    @app.get("/api/events")
    def events(
        event_type: Optional[str] = None,
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        db = open_db()
        try:
            return event_page(db.conn, _clean(event_type), limit, offset)
        finally:
            db.close()

    @app.get("/api/events/{event_id}")
    def events_detail(event_id: str) -> dict[str, Any]:
        db = open_db()
        try:
            detail = event_detail(db.conn, event_id)
            if detail is None:
                raise HTTPException(status_code=404, detail="event_not_found")
            return detail
        finally:
            db.close()

    @app.get("/api/provenance")
    def provenance() -> dict[str, Any]:
        db = open_db()
        try:
            return provenance_report(db.conn)
        finally:
            db.close()

    @app.get("/api/export/case")
    def export_case() -> dict[str, Any]:
        db = open_db()
        try:
            stored = artifact(db.conn, "case")
            if stored is None:
                raise HTTPException(status_code=503, detail="case_artifact_missing")
            body = stored["body"]
            claims = _explorer_claims(db, latest_claims(db.conn))
            conflicts = rule_conflicts(db.conn)
            covered = slot_coverage(latest_versions(db.conn), latest_claims(db.conn), load_pack())
            return {
                "type": "EvidenceCaseExport",
                "schema_version": SCHEMA_VERSION,
                "signature": None,
                "signature_note": "Unsigned. A signature scheme is not implemented.",
                "corpus_label": body.get("corpus_label"),
                "case_id": body.get("case_id"),
                "claim_count": len(claims),
                "contradiction_count": len(conflicts),
                "missing_slots": covered["missing_slots"],
                "gaps": covered["gaps"],
                "claims": claims,
                "contradictions": [
                    {
                        "assessment_id": row["assessment_id"],
                        "trial_id": row["trial_id"],
                        "predicate": row["predicate"],
                        "subtype": row["subtype"],
                        "raw_token_a": row["raw_token_a"],
                        "raw_token_b": row["raw_token_b"],
                    }
                    for row in conflicts
                ],
            }
        finally:
            db.close()

    return app


def _clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _require_date(value: Optional[str]) -> Optional[str]:
    cleaned = _clean(value)
    if cleaned is None:
        return None
    if _DATE.match(cleaned) is None:
        raise HTTPException(status_code=400, detail="assertion_time_lte_must_be_iso_date")
    return cleaned


def _versions_as_of(versions: list[dict[str, Any]], cutoff: Optional[str]) -> list[dict[str, Any]]:
    if cutoff is None:
        return versions
    return [
        version
        for version in versions
        if version.get("document_date") is not None and version["document_date"] <= cutoff
    ]


def _explorer_claims(db: Database, claim_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    span_rows = spans_for_ids(db.conn, [row["span_id"] for row in claim_rows])
    items = []
    for row in claim_rows:
        evidence = span_rows.get(row["span_id"])
        if evidence is None:
            raise HTTPException(status_code=500, detail="span_missing_for_claim")
        public = _claim_public(row)
        public["document_id"] = row["document_id"]
        public["external_key"] = row["external_key"]
        public["doc_type"] = row["doc_type"]
        public["span_text"] = evidence["text"]
        items.append(public)
    return items


def _entity_public(row: dict[str, Any], claim_count: int) -> dict[str, Any]:
    return {
        "entity_id": row["entity_id"],
        "entity_type": row["entity_type"],
        "canonical_name": row["canonical_name"],
        "trial_id": row["trial_id"],
        "resolution_state": row["resolution_state"],
        "resolution_method": row["resolution_method"],
        "resolution_confidence": row["resolution_confidence"],
        "resolution_note": row["resolution_note"],
        "claim_count": claim_count,
    }


def _document_summary(version: dict[str, Any]) -> dict[str, Any]:
    return {
        "document_id": version["document_id"],
        "document_version_id": version["document_version_id"],
        "external_key": version["external_key"],
        "doc_type": version["doc_type"],
        "trial_id": version["trial_id"],
        "language": version["language"],
        "language_uncertainty": version["language_uncertainty"],
        "document_date": version["document_date"],
        "document_date_uncertainty": version["document_date_uncertainty"],
        "content_hash": version["content_hash"],
        "byte_length": version["byte_length"],
        "media_type": version["media_type"],
        "parse_quality": version["parse_quality"],
        "parse_quality_note": version["parse_quality_note"],
        "warnings": json.loads(version["warnings_json"]),
        "limitations": json.loads(version["limitations_json"]),
    }


def _span_public(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "span_id": row["span_id"],
        "char_start": row["char_start"],
        "char_end": row["char_end"],
        "text": row["text"],
        "role": row["role"],
        "boilerplate": bool(row["boilerplate"]),
        "page": row["page"],
        "bbox": None,
    }


def _claim_public(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "claim_id": row["claim_id"],
        "predicate": row["predicate"],
        "trial_id": row["trial_id"],
        "raw_token": row["raw_token"],
        "canonical_value": row["canonical_value"],
        "dimension": row["dimension"],
        "unit_kind": row["unit_kind"],
        "span_id": row["span_id"],
        "assertion_time": row["assertion_time"],
        "valid_time_start": row["valid_time_start"],
        "valid_time_end": row["valid_time_end"],
        "valid_time_uncertainty": row["valid_time_uncertainty"],
        "modality": row["modality"],
        "polarity": row["polarity"],
        "hedging": row["hedging"],
        "extractor_id": row["extractor_id"],
        "frame_id": row["frame_id"],
        "confidence": compose(row),
        "extraction_note": row["extraction_note"],
    }


def _side(db: Database, claim_id: str) -> dict[str, Any]:
    row = claim(db.conn, claim_id)
    if row is None:
        raise HTTPException(status_code=500, detail="claim_missing_for_assessment")
    evidence = load_span(db.conn, row["span_id"])
    if evidence is None:
        raise HTTPException(status_code=500, detail="span_missing_for_claim")
    return {
        "claim_id": row["claim_id"],
        "document_id": row["document_id"],
        "external_key": row["external_key"],
        "doc_type": row["doc_type"],
        "content_hash": row["content_hash"],
        "predicate": row["predicate"],
        "raw_token": row["raw_token"],
        "canonical_value": row["canonical_value"],
        "char_start": evidence["char_start"],
        "char_end": evidence["char_end"],
        "span_text": evidence["text"],
        "confidence": compose(row),
    }
