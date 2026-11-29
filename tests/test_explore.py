from evidenceai.explore import slot_coverage, study_timeline


def test_ambiguous_interval_is_listed_and_not_drawn() -> None:
    timeline = study_timeline(
        [
            {
                "trial_id": "SYNTH-001",
                "document_id": "doc",
                "external_key": "SYNTH-001__publication",
                "doc_type": "publication",
                "document_date": "2023-05-20",
                "document_date_uncertainty": "explicit",
            }
        ],
        [
            {
                "trial_id": "SYNTH-001",
                "claim_id": "cl_a",
                "predicate": "sample_size",
                "valid_time_start": None,
                "valid_time_end": None,
                "valid_time_uncertainty": "ambiguous",
                "external_key": "SYNTH-001__publication",
            }
        ],
    )
    trial = timeline["trials"][0]
    assert trial["intervals"] == []
    assert trial["unselected"][0]["valid_time_uncertainty"] == "ambiguous"
    assert trial["assertions"][0]["document_date"] == "2023-05-20"
    assert "invented" in timeline["note"]


def test_missing_expected_slot_is_a_gap_not_a_world_fact() -> None:
    report = slot_coverage(
        [
            {
                "document_id": "doc",
                "external_key": "SYNTH-008__publication",
                "doc_type": "publication",
                "trial_id": "SYNTH-008",
            }
        ],
        [{"document_id": "doc", "predicate": "hazard_ratio"}],
        {
            "pack_id": "clinical",
            "version": "0.1.0",
            "expected_slots_by_doc_type": {"publication": ["sample_size", "hazard_ratio"]},
        },
    )
    assert report["missing_slots"] == 1
    assert report["gaps"][0]["missing"] == ["sample_size"]
    assert report["gaps"][0]["present"] == ["hazard_ratio"]
    assert "does not mean" in report["note"]
