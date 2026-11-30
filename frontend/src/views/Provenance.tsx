import { useEffect, useState } from "react";
import { getJson } from "../api";
import { Notice, Panel } from "../components";
import type { ProvenancePayload } from "../types";

export function ProvenanceView() {
  const [payload, setPayload] = useState<ProvenancePayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getJson<ProvenancePayload>("/api/provenance")
      .then(setPayload)
      .catch(() => setError("Provenance could not be loaded."));
  }, []);

  if (error) return <Notice>{error}</Notice>;
  if (!payload) return <Notice>Loading provenance.</Notice>;
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{payload.note}</p>
      <Panel title="Sources">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-line text-muted">
            <tr>
              <th className="px-3 py-2 font-medium">Name</th>
              <th className="px-3 py-2 font-medium">Type</th>
              <th className="px-3 py-2 font-medium">Reliability</th>
            </tr>
          </thead>
          <tbody>
            {payload.sources.map((source) => (
              <tr key={source.source_id} className="border-b border-line-subtle">
                <td className="px-3 py-2">{source.name}</td>
                <td className="px-3 py-2">{source.source_type}</td>
                <td className="px-3 py-2">
                  {source.reliability_estimate === null ? "not yet measured" : source.reliability_estimate}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
      <Panel title="File observations">
        <ul className="grid gap-1 text-sm">
          {payload.observations.map((item) => (
            <li key={item.status}>
              {item.status}: {item.count}
            </li>
          ))}
        </ul>
      </Panel>
      <Panel title="Exact-byte duplicates">
        {payload.lineage.length === 0 ? (
          <Notice>No exact-byte duplicate was recorded in this run.</Notice>
        ) : (
          <ul className="grid gap-2 text-sm">
            {payload.lineage.map((edge) => (
              <li key={edge.edge_id} className="font-mono text-xs">
                {edge.relation} {edge.duplicate_relative_path}
              </li>
            ))}
          </ul>
        )}
      </Panel>
      <Panel title="Supersessions">
        {payload.supersessions.length === 0 ? (
          <Notice>No document version superseded another in this run.</Notice>
        ) : (
          <ul className="grid gap-2 font-mono text-xs">
            {payload.supersessions.map((item) => (
              <li key={item.supersession_id}>
                {item.older_document_version_id} to {item.newer_document_version_id}
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}
