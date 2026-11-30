import { useEffect, useState } from "react";
import { getJson } from "../api";
import { DocumentLink, Notice, Panel } from "../components";
import type { CaseExport } from "../types";

export function ExportView() {
  const [payload, setPayload] = useState<CaseExport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getJson<CaseExport>("/api/export/case")
      .then(setPayload)
      .catch(() => setError("The case export could not be loaded."));
  }, []);

  if (error) return <Notice>{error}</Notice>;
  if (!payload) return <Notice>Loading the unsigned export.</Notice>;
  return (
    <div className="grid gap-4">
      <Panel title={payload.type}>
        <dl className="grid grid-cols-2 gap-2 text-sm">
          <dt className="text-muted">Signature</dt>
          <dd>{payload.signature === null ? "unsigned" : payload.signature}</dd>
          <dt className="text-muted">Corpus</dt>
          <dd>{payload.corpus_label}</dd>
          <dt className="text-muted">Claims</dt>
          <dd>{payload.claim_count}</dd>
          <dt className="text-muted">Numeric conflicts</dt>
          <dd>{payload.contradiction_count}</dd>
          <dt className="text-muted">Missing slots</dt>
          <dd>{payload.missing_slots}</dd>
        </dl>
        <p className="mt-3 text-sm text-muted">{payload.signature_note}</p>
        <button
          type="button"
          className="mt-4 rounded-sm border border-line-strong bg-overlay px-3 py-1 text-sm"
          onClick={() => download(payload)}
        >
          Download JSON
        </button>
      </Panel>
      <Panel title="Gaps included in the export">
        {payload.gaps.length === 0 ? (
          <Notice>No expected-slot gap is in this export.</Notice>
        ) : (
          <ul className="grid gap-2 text-sm">
            {payload.gaps.map((gap) => (
              <li key={gap.document_id}>
                <DocumentLink id={gap.document_id} label={gap.external_key} /> missing{" "}
                {gap.missing.join(", ")}
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}

function download(payload: CaseExport) {
  const blob = new Blob([JSON.stringify(payload)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "evidence-case.json";
  anchor.click();
  URL.revokeObjectURL(url);
}
