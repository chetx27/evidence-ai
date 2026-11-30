from evidenceai.retrieve import search_claims


def _claim(claim_id: str, text: str, trial_id: str, predicate: str) -> dict:
    return {
        "claim_id": claim_id,
        "span_text": text,
        "trial_id": trial_id,
        "predicate": predicate,
        "doc_type": "publication",
        "external_key": f"{trial_id}__publication",
        "document_id": claim_id,
        "assertion_time": "2023-05-20",
    }


def test_matching_span_outranks_an_unrelated_span() -> None:
    result = search_claims(
        [
            _claim("a", "The hazard ratio was 0.10.", "SYNTH-001", "hazard_ratio"),
            _claim(
                "b",
                "The randomized sample size was 240 participants.",
                "SYNTH-005",
                "sample_size",
            ),
        ],
        "sample size SYNTH-005",
        limit=5,
    )
    assert result["hits"][0]["claim_id"] == "b"
    assert result["hits"][0]["score"]
    assert "probability" in result["note"]


def test_stopwords_alone_do_not_retrieve() -> None:
    result = search_claims(
        [
            _claim(
                "a",
                "The randomized sample size was 240 participants.",
                "SYNTH-001",
                "sample_size",
            )
        ],
        "what was the",
        limit=5,
    )
    assert result["hits"] == []
    assert result["reason"] == "query_has_no_index_tokens"
