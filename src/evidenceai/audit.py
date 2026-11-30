"""Read the append-only event log, sources, and lineage rows.

Counts are returned even when they are zero. A reliability estimate that
was never measured stays null.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from evidenceai.store import one, rows

PROVENANCE_NOTE = (
    "Sources, file observations, exact-byte duplicates, and document supersessions "
    "recorded for this run. A null reliability estimate is not zero. "
    "An empty duplicate list means this run stored no exact-byte duplicate."
)
EVENT_NOTE = "Events are append-only. This list omits payloads."
_KNOWN_STATUSES = ("ingested", "exact_duplicate", "quarantined", "idempotent")


def event_counts(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    found = rows(
        conn,
        """
        SELECT event_type, COUNT(*) AS count
        FROM events
        GROUP BY event_type
        ORDER BY event_type
        """,
    )
    return [{"event_type": row["event_type"], "count": row["count"]} for row in found]


def event_page(
    conn: sqlite3.Connection,
    event_type: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    where = ""
    params: list[Any] = []
    if event_type is not None:
        where = "WHERE event_type = ?"
        params.append(event_type)
    total_row = one(conn, f"SELECT COUNT(*) AS n FROM events {where}", tuple(params))
    listed = rows(
        conn,
        f"""
        SELECT event_id, event_type, system_time, object_id
        FROM events
        {where}
        ORDER BY rowid
        LIMIT ? OFFSET ?
        """,
        tuple([*params, limit, offset]),
    )
    return {
        "note": EVENT_NOTE,
        "counts": event_counts(conn),
        "total": int(total_row["n"] if total_row else 0),
        "limit": limit,
        "offset": offset,
        "event_type": event_type,
        "events": listed,
    }


def event_detail(conn: sqlite3.Connection, event_id: str) -> dict[str, Any] | None:
    row = one(conn, "SELECT * FROM events WHERE event_id = ?", (event_id,))
    if row is None:
        return None
    return {
        "event_id": row["event_id"],
        "event_type": row["event_type"],
        "system_time": row["system_time"],
        "schema_version": row["schema_version"],
        "correlation_id": row["correlation_id"],
        "object_id": row["object_id"],
        "payload": json.loads(row["payload_json"]),
    }


def provenance_report(conn: sqlite3.Connection) -> dict[str, Any]:
    sources = rows(
        conn,
        """
        SELECT source_id, name, source_type, reliability_estimate, reliability_note
        FROM sources
        ORDER BY name
        """,
    )
    observed = {
        row["status"]: row["count"]
        for row in rows(
            conn,
            "SELECT status, COUNT(*) AS count FROM file_observations GROUP BY status",
        )
    }
    observations = [
        {"status": status, "count": int(observed.get(status, 0))} for status in _KNOWN_STATUSES
    ]
    for status in sorted(set(observed) - set(_KNOWN_STATUSES)):
        observations.append({"status": status, "count": int(observed[status])})
    lineage = rows(
        conn,
        """
        SELECT edge_id, relation, surviving_document_version_id,
               duplicate_relative_path, content_hash
        FROM lineage_edges
        ORDER BY edge_id
        """,
    )
    supersessions = rows(
        conn,
        """
        SELECT supersession_id, document_id, older_document_version_id, newer_document_version_id
        FROM supersessions
        ORDER BY supersession_id
        """,
    )
    return {
        "note": PROVENANCE_NOTE,
        "sources": sources,
        "observations": observations,
        "lineage": lineage,
        "supersessions": supersessions,
    }
