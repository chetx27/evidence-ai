import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getJson } from "../api";
import { DocumentLink, Notice, Panel } from "../components";
import type { EntityDetail as EntityDetailPayload, EntityRecord } from "../types";

export function EntityList() {
  const [entities, setEntities] = useState<EntityRecord[] | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getJson<{ entities: EntityRecord[]; note: string }>("/api/entities")
      .then((payload) => {
        setEntities(payload.entities);
        setNote(payload.note);
      })
      .catch(() => setError("Entities could not be loaded."));
  }, []);

  if (error) return <Notice>{error}</Notice>;
  if (!entities) return <Notice>Loading trial entities.</Notice>;
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{note}</p>
      <div className="overflow-x-auto rounded-sm border border-line">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-line bg-raised text-muted">
            <tr>
              <th className="px-3 py-2 font-medium">Trial</th>
              <th className="px-3 py-2 font-medium">State</th>
              <th className="px-3 py-2 font-medium">Claims</th>
              <th className="px-3 py-2 font-medium">Resolution confidence</th>
            </tr>
          </thead>
          <tbody>
            {entities.map((entity) => (
              <tr key={entity.entity_id} className="border-b border-line-subtle">
                <td className="px-3 py-2 font-mono text-xs">
                  <Link className="text-accent underline" to={`/entities/${entity.entity_id}`}>
                    {entity.canonical_name}
                  </Link>
                </td>
                <td className="px-3 py-2">{entity.resolution_state}</td>
                <td className="px-3 py-2">{entity.claim_count}</td>
                <td className="px-3 py-2">
                  {entity.resolution_confidence === null
                    ? "not yet measured"
                    : entity.resolution_confidence}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function EntityDetail() {
  const { entityId } = useParams();
  const [entity, setEntity] = useState<EntityDetailPayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!entityId) return;
    getJson<EntityDetailPayload>(`/api/entities/${entityId}`)
      .then(setEntity)
      .catch(() => setError("This entity could not be loaded."));
  }, [entityId]);

  if (error) return <Notice>{error}</Notice>;
  if (!entity) return <Notice>Loading the entity.</Notice>;
  return (
    <div className="grid gap-4">
      <Panel title={entity.canonical_name}>
        <dl className="grid grid-cols-2 gap-2 text-sm">
          <dt className="text-muted">Type</dt>
          <dd>{entity.entity_type}</dd>
          <dt className="text-muted">Method</dt>
          <dd className="font-mono text-xs">{entity.resolution_method}</dd>
          <dt className="text-muted">State</dt>
          <dd>{entity.resolution_state}</dd>
          <dt className="text-muted">Confidence</dt>
          <dd>
            {entity.resolution_confidence === null ? "not yet measured" : entity.resolution_confidence}
          </dd>
        </dl>
        <p className="mt-3 text-sm text-muted">{entity.resolution_note}</p>
      </Panel>
      <Panel title="Claims">
        <ul className="grid gap-3">
          {entity.claims.map((claim) => (
            <li key={claim.claim_id} className="border-b border-line-subtle pb-3 text-sm">
              <p>
                {claim.predicate}{" "}
                <span className="font-mono text-xs">
                  {claim.raw_token} ({claim.canonical_value})
                </span>
              </p>
              <p className="mt-1 font-mono text-xs">{claim.span_text}</p>
              <p className="mt-1">
                <DocumentLink id={claim.document_id} label={claim.external_key} />
              </p>
              <p className="mt-1 text-xs text-muted">{claim.confidence.calibration}</p>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
