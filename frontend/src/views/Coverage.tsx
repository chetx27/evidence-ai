import { useEffect, useState } from "react";
import { getJson } from "../api";
import { AsOfField, DocumentLink, Notice, Panel } from "../components";
import type { CoveragePayload, CoverageRow } from "../types";

export function CoverageView() {
  const [payload, setPayload] = useState<CoveragePayload | null>(null);
  const [asOf, setAsOf] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const query = asOf ? `?assertion_time_lte=${asOf}` : "";
    getJson<CoveragePayload>(`/api/coverage${query}`)
      .then(setPayload)
      .catch(() => setError("Coverage could not be loaded."));
  }, [asOf]);

  if (error) return <Notice>{error}</Notice>;
  if (!payload) return <Notice>Loading expected-slot coverage.</Notice>;
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{payload.note}</p>
      <AsOfField value={asOf} onChange={setAsOf} />
      {payload.as_of_note ? <p className="text-sm text-muted">{payload.as_of_note}</p> : null}
      <p className="text-sm">
        Pack {payload.pack_id} {payload.pack_version}. Missing slots: {payload.missing_slots}.
        Documents with a gap: {payload.documents_with_gaps}.
      </p>
      <Panel title="Gaps">
        {payload.gaps.length === 0 ? (
          <Notice>Every expected slot has a recorded claim.</Notice>
        ) : (
          <CoverageTable rows={payload.gaps} />
        )}
      </Panel>
      <Panel title="All documents">
        <CoverageTable rows={payload.documents} />
      </Panel>
    </div>
  );
}

function CoverageTable({ rows }: { rows: CoverageRow[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-line text-muted">
          <tr>
            <th className="px-3 py-2 font-medium">Document</th>
            <th className="px-3 py-2 font-medium">Expected</th>
            <th className="px-3 py-2 font-medium">Recorded</th>
            <th className="px-3 py-2 font-medium">Missing</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.document_id} className="border-b border-line-subtle">
              <td className="px-3 py-2">
                <DocumentLink id={row.document_id} label={row.external_key} />
              </td>
              <td className="px-3 py-2 font-mono text-xs">{row.expected.join(", ")}</td>
              <td className="px-3 py-2 font-mono text-xs">{row.present.join(", ") || "none"}</td>
              <td className="px-3 py-2 font-mono text-xs text-uncertain">
                {row.missing.length === 0 ? "none" : `missing: ${row.missing.join(", ")}`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
