import json

import jsonschema
import pytest
from fastapi.testclient import TestClient

from evidenceai.api import bind_is_allowed, create_app
from evidenceai.paths import repo_root
from evidenceai.pipeline import run_slice


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> TestClient:
    out = tmp_path_factory.mktemp("slice")
    result = run_slice(out, system_time="2026-11-26T16:30:00+00:00")
    app = create_app(result["db_path"])
    with TestClient(app) as test_client:
        yield test_client


def test_loopback_bind_is_the_default() -> None:
    assert bind_is_allowed("127.0.0.1", allow_remote=False) is True
    assert bind_is_allowed("0.0.0.0", allow_remote=False) is False
    assert bind_is_allowed("0.0.0.0", allow_remote=True) is True


def test_health_case_and_documents(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["database"] == "ready"
    case = client.get("/api/case").json()
    assert case["corpus_label"] == "synthetic"
    assert case["counts"]["documents"] == 50
    documents = client.get("/api/documents").json()["documents"]
    assert len(documents) == 50
    detail = client.get(f"/api/documents/{documents[0]['document_id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert "NOT A REAL TRIAL" in body["text"]
    assert body["page"] is None
    for span in body["spans"]:
        assert body["text"][span["char_start"] : span["char_end"]] == span["text"]
    assert body["claims"]
    assert body["claims"][0]["confidence"]["value"] is None
    assert body["claims"][0]["confidence"]["calibration"] == "not yet measured"


def test_contradiction_and_investigate(client: TestClient) -> None:
    listing = client.get("/api/contradictions").json()
    assert listing["contradictions"]
    assessment_id = listing["contradictions"][0]["assessment_id"]
    detail = client.get(f"/api/contradictions/{assessment_id}").json()
    assert detail["left"]["span_text"]
    assert detail["right"]["span_text"]
    assert detail["left"]["span_text"] != detail["right"]["span_text"]
    answer = client.post(
        "/api/investigate",
        json={"question": "What sample size was reported for SYNTH-005?"},
    ).json()
    assert answer["state"] == "contradicted"
    assert answer["persisted"] is True
    assert "latent" not in str(answer)
    receipt = client.get(f"/api/answers/{answer['answer_id']}/receipt")
    assert receipt.status_code == 200
    assert receipt.json()["signature"] is None
    assert receipt.json()["quotations"][0]["content_hash"]
    custom = client.post(
        "/api/investigate",
        json={"question": "What hazard ratio was reported for SYNTH-007?"},
    ).json()
    assert custom["persisted"] is False
    missing = client.get("/api/answers/ans_missing/receipt")
    assert missing.status_code == 404


def test_claims_coverage_timeline_and_entities(client: TestClient) -> None:
    listed = client.get("/api/claims").json()
    assert listed["claims"]
    assert listed["claims"][0]["confidence"]["value"] is None
    assert listed["claims"][0]["confidence"]["calibration"] == "not yet measured"
    schema_path = repo_root() / "schemas" / "jsonschema" / "explorer_claim.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    for claim in listed["claims"]:
        jsonschema.validate(claim, schema)
    filtered = client.get(
        "/api/claims",
        params={"trial_id": "SYNTH-008", "predicate": "sample_size"},
    ).json()
    keys = {item["external_key"] for item in filtered["claims"]}
    assert "SYNTH-008__registry" in keys
    assert "SYNTH-008__publication" not in keys
    coverage = client.get("/api/coverage").json()
    assert coverage["missing_slots"] == 1
    assert coverage["gaps"][0]["external_key"] == "SYNTH-008__publication"
    assert coverage["gaps"][0]["missing"] == ["sample_size"]
    assert "does not mean" in coverage["note"]
    assert all("all_cause_mortality" not in row["expected"] for row in coverage["documents"])
    timeline = client.get("/api/timeline").json()
    assert len(timeline["trials"]) == 10
    trial = next(item for item in timeline["trials"] if item["trial_id"] == "SYNTH-001")
    assert trial["unselected"] == []
    assert trial["entity_id"]
    assert len(trial["intervals"]) == 1
    assert trial["intervals"][0]["valid_time_start"] == "2021-06-01"
    assert trial["intervals"][0]["valid_time_end"] == "2022-12-31"
    assert {item["doc_type"] for item in trial["assertions"]} == {
        "registry",
        "protocol",
        "publication",
        "press_release",
        "regulatory_summary",
    }
    registry = next(item for item in trial["assertions"] if item["doc_type"] == "registry")
    assert registry["document_date"] == "2021-02-01"
    entities = client.get("/api/entities").json()
    assert entities["note"]
    assert len(entities["entities"]) == 10
    assert entities["entities"][0]["resolution_confidence"] is None
    detail = client.get(f"/api/entities/{trial['entity_id']}")
    assert detail.status_code == 200
    assert detail.json()["trial_id"] == "SYNTH-001"
    assert detail.json()["claims"]
    missing = client.get("/api/entities/ent_missing")
    assert missing.status_code == 404


def test_search_audit_provenance_export_and_as_of(client: TestClient) -> None:
    missing = client.get("/api/search")
    assert missing.status_code == 400
    found = client.get(
        "/api/search",
        params={"q": "What sample size was reported for SYNTH-005?"},
    ).json()
    assert found["method"] == "bm25_span_v0"
    assert "not a probability" in found["note"]
    assert any(
        hit["trial_id"] == "SYNTH-005" and hit["predicate"] == "sample_size"
        for hit in found["hits"][:5]
    )
    assert "latent" not in str(found)
    census = client.get("/api/retrieval").json()
    assert census["questions_scored"] == 3
    mortality = next(
        item for item in census["questions"] if item["predicate"] == "all_cause_mortality"
    )
    assert mortality["hit_at_k"] is False
    logged = json.loads(
        (repo_root() / "eval" / "logs" / "retrieval_v0.json").read_text(encoding="utf-8")
    )
    assert census == logged
    early_claims = client.get(
        "/api/claims",
        params={
            "trial_id": "SYNTH-005",
            "predicate": "sample_size",
            "assertion_time_lte": "2022-01-01",
        },
    ).json()
    assert {item["external_key"] for item in early_claims["claims"]} == {
        "SYNTH-005__registry",
        "SYNTH-005__protocol",
    }
    assert {item["raw_token"] for item in early_claims["claims"]} == {"240"}
    bad_date = client.get("/api/claims", params={"assertion_time_lte": "January"})
    assert bad_date.status_code == 400
    early_conflicts = client.get(
        "/api/contradictions",
        params={"assertion_time_lte": "2022-01-01"},
    ).json()["contradictions"]
    assert all(
        not (
            item["trial_id"] == "SYNTH-005"
            and "218" in (item["raw_token_a"], item["raw_token_b"])
        )
        for item in early_conflicts
    )
    early_coverage = client.get(
        "/api/coverage",
        params={"assertion_time_lte": "2022-01-01"},
    ).json()
    assert early_coverage["missing_slots"] == 0
    assert "omitted" in early_coverage["as_of_note"]
    assert all(
        row["doc_type"] in {"registry", "protocol"} for row in early_coverage["documents"]
    )
    early_timeline = client.get("/api/timeline", params={"assertion_time_lte": "2022-01-01"}).json()
    trial = next(item for item in early_timeline["trials"] if item["trial_id"] == "SYNTH-001")
    assert {item["doc_type"] for item in trial["assertions"]} == {"registry", "protocol"}
    answer = client.post(
        "/api/investigate",
        json={
            "question": "What sample size was reported for SYNTH-005?",
            "assertion_time_lte": "2022-01-01",
        },
    ).json()
    assert answer["state"] == "supported"
    assert answer["persisted"] is False
    assert all("218" not in quotation["text"] for quotation in answer["quotations"])
    provenance = client.get("/api/provenance").json()
    observed = {item["status"]: item["count"] for item in provenance["observations"]}
    assert observed["ingested"] == 50
    assert observed["exact_duplicate"] == 0
    assert provenance["lineage"] == []
    assert provenance["supersessions"] == []
    assert len(provenance["sources"]) == 5
    assert all(source["reliability_estimate"] is None for source in provenance["sources"])
    listing = client.get("/api/events").json()
    counts = {item["event_type"]: item["count"] for item in listing["counts"]}
    assert counts["claim_recorded"] == 109
    assert counts["document_version_recorded"] == 50
    detail = client.get(f"/api/events/{listing['events'][0]['event_id']}")
    assert detail.status_code == 200
    assert detail.json()["payload"]
    assert client.get("/api/events/ev_missing").status_code == 404
    exported = client.get("/api/export/case").json()
    assert exported["signature"] is None
    assert exported["claim_count"] == 109
    assert exported["missing_slots"] == 1
    assert exported["gaps"][0]["external_key"] == "SYNTH-008__publication"
    assert "latent" not in str(exported)


def test_openapi_lists_the_slice_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/api/health",
        "/api/case",
        "/api/documents",
        "/api/documents/{document_id}",
        "/api/contradictions",
        "/api/contradictions/{assessment_id}",
        "/api/investigate",
        "/api/evaluation",
        "/api/answers/{answer_id}/receipt",
        "/api/claims",
        "/api/coverage",
        "/api/timeline",
        "/api/entities",
        "/api/entities/{entity_id}",
        "/api/search",
        "/api/retrieval",
        "/api/events",
        "/api/events/{event_id}",
        "/api/provenance",
        "/api/export/case",
    ):
        assert path in paths


def test_missing_database_is_visible(tmp_path) -> None:
    app = create_app(tmp_path / "missing.db")
    with TestClient(app) as test_client:
        assert test_client.get("/api/health").json()["database"] == "missing"
        assert test_client.get("/api/case").status_code == 503
