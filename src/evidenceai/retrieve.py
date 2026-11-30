"""BM25 over claim spans. Parameters come from the retrieval pre-registration.

The score is a rank on this corpus. It is not a probability, and it is not
an answer. Registered questions are scored only by whether a top-k claim
has the question's trial id and predicate.
"""

from __future__ import annotations

import json
import re
import sqlite3
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from typing import Any

from evidenceai.investigate import parse_question
from evidenceai.paths import repo_root
from evidenceai.readmodel import latest_claims, spans_for_ids

SEARCH_NOTE = (
    "Okapi BM25 over claim spans in this database, using the registered "
    "bm25_span_v0 parameters. The score is not a probability and not an answer."
)


@lru_cache(maxsize=1)
def load_retrieval_prereg() -> dict[str, Any]:
    path = repo_root() / "eval" / "preregistration_retrieval_v0.json"
    return json.loads(path.read_text(encoding="utf-8"))


def tokenize(text: str, *, unique: bool) -> list[str]:
    prereg = load_retrieval_prereg()
    pattern = re.compile(prereg["token_pattern"])
    stopwords = set(prereg["stopwords"])
    found = []
    seen: set[str] = set()
    for token in pattern.findall(text.lower()):
        if token in stopwords:
            continue
        if len(token) == 1 and not token.isdigit():
            continue
        if unique and token in seen:
            continue
        seen.add(token)
        found.append(token)
    return found


def index_claims(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    claim_rows = latest_claims(conn)
    span_rows = spans_for_ids(conn, [row["span_id"] for row in claim_rows])
    indexed = []
    for row in claim_rows:
        evidence = span_rows.get(row["span_id"])
        if evidence is None:
            raise RuntimeError("span_missing_for_claim")
        indexed.append(
            {
                "claim_id": row["claim_id"],
                "trial_id": row["trial_id"],
                "predicate": row["predicate"],
                "document_id": row["document_id"],
                "external_key": row["external_key"],
                "doc_type": row["doc_type"],
                "span_text": evidence["text"],
                "assertion_time": row["assertion_time"],
            }
        )
    return indexed


def search_claims(claims: list[dict[str, Any]], query: str, *, limit: int) -> dict[str, Any]:
    prereg = load_retrieval_prereg()
    tokens = tokenize(query, unique=True)
    base = {
        "note": SEARCH_NOTE,
        "method": prereg["method"],
        "query": query,
        "parameters": {"k1": prereg["k1"], "b": prereg["b"]},
        "token_count": len(tokens),
        "hits": [],
    }
    if not tokens or not claims:
        base["reason"] = "query_has_no_index_tokens" if not tokens else "corpus_has_no_claims"
        return base
    prepared = []
    document_frequency: dict[str, int] = {}
    total_length = 0
    for claim in claims:
        indexed_text = " ".join(
            str(claim.get(field) or "") for field in prereg["indexed_fields"]
        )
        claim_tokens = tokenize(indexed_text, unique=False)
        counts: dict[str, int] = {}
        for token in claim_tokens:
            counts[token] = counts.get(token, 0) + 1
        for token in counts:
            document_frequency[token] = document_frequency.get(token, 0) + 1
        total_length += len(claim_tokens)
        prepared.append((claim, counts, len(claim_tokens)))
    n_docs = len(prepared)
    average_length = Decimal(total_length) / Decimal(n_docs)
    k1 = Decimal(prereg["k1"])
    b = Decimal(prereg["b"])
    ranked = []
    for claim, counts, length in prepared:
        score = Decimal(0)
        for token in tokens:
            frequency = counts.get(token, 0)
            if frequency == 0:
                continue
            score += _term(
                n_docs,
                document_frequency[token],
                frequency,
                length,
                average_length,
                k1,
                b,
            )
        if score > 0:
            ranked.append((score, claim))
    ranked.sort(key=lambda item: (-item[0], item[1]["claim_id"]))
    hits = []
    for rank, (score, claim) in enumerate(ranked[:limit], start=1):
        hits.append(
            {
                "rank": rank,
                "score": _format_score(score),
                "claim_id": claim["claim_id"],
                "trial_id": claim["trial_id"],
                "predicate": claim["predicate"],
                "document_id": claim["document_id"],
                "external_key": claim["external_key"],
                "doc_type": claim["doc_type"],
                "span_text": claim["span_text"],
                "assertion_time": claim["assertion_time"],
            }
        )
    base["hits"] = hits
    return base


def score_registered(conn: sqlite3.Connection) -> dict[str, Any]:
    prereg = load_retrieval_prereg()
    claims = index_claims(conn)
    k = int(prereg["k"])
    questions = []
    hits = 0
    for question in prereg["questions"]:
        parsed = parse_question(question)
        if parsed is None:
            raise RuntimeError(f"Registered question is not a Gate 1 form: {question}")
        predicate, trial_id = parsed
        ranked = search_claims(claims, question, limit=k)
        top = ranked["hits"]
        hit = any(
            item["trial_id"] == trial_id and item["predicate"] == predicate for item in top
        )
        if hit:
            hits += 1
        questions.append(
            {
                "question": question,
                "predicate": predicate,
                "trial_id": trial_id,
                "hit_at_k": hit,
                "top_claim_ids": [item["claim_id"] for item in top],
            }
        )
    return {
        "preregistration_id": prereg["id"],
        "method": prereg["method"],
        "k": k,
        "fixture": prereg["fixture"],
        "fixture_role": prereg["fixture_role"],
        "corpus_label": prereg["corpus_label"],
        "questions": questions,
        "hits": hits,
        "questions_scored": len(questions),
        "note": prereg["result_note"],
    }


def _term(
    n_docs: int,
    doc_frequency: int,
    term_frequency: int,
    length: int,
    average_length: Decimal,
    k1: Decimal,
    b: Decimal,
) -> Decimal:
    numer = Decimal(n_docs - doc_frequency) + Decimal("0.5")
    denom = Decimal(doc_frequency) + Decimal("0.5")
    idf = (Decimal(1) + (numer / denom)).ln()
    norm = Decimal(1) - b + b * (Decimal(length) / average_length)
    tf = Decimal(term_frequency)
    return idf * (tf * (k1 + 1)) / (tf + k1 * norm)


def _format_score(score: Decimal) -> str:
    quantized = score.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return format(quantized, "f")
