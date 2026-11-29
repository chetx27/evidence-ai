# ADR 0002: Append-only SQLite, with a rebuildable projection

## Status

Accepted for version 0.1.0.

## Context

The data model is event sourced. Corrections must not overwrite a stored object. The deployment target is one machine. The fixture holds 50 documents and about a hundred claims.

## Decision

Events are inserted into a SQLite table and are not updated. Each event id is derived from the event type and the object id, so replaying the same slice does not duplicate rows. A relational projection (documents, spans, entities, claims, pair assessments, answers) is rebuilt from those events. The projection is what the read API queries.

A replacement document is a new version plus a supersession row. Readers use the version that has not been superseded.

## Alternatives set aside for this version

- A graph database as the system of record. Set aside because the fixture fits in one file, the projection is rebuildable, and no graph-database benchmark has been run.
- Mutable rows for claims. Rejected because a correction would destroy the earlier assertion.

## Consequences

Operators can delete the projection and rebuild it from the event log. They should not hand-edit `eval/logs/gate1.json` or the event rows to change a result. Confidence columns are nullable. A missing probability is stored as null, not as zero.
