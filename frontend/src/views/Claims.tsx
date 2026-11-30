import { useEffect, useState } from "react";
import { getJson } from "../api";
import { AsOfField, DocumentLink, Notice } from "../components";
import type { ClaimListPayload } from "../types";

export function ClaimExplorer() {
  const [trialId, setTrialId] = useState("");
  const [predicate, setPredicate] = useState("");
  const [asOf, setAsOf] = useState("");
  const [payload, setPayload] = useState<ClaimListPayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const params = new URLSearchParams();
    if (trialId) params.set("trial_id", trialId);
    if (predicate) params.set("predicate", predicate);
    if (asOf) params.set("assertion_time_lte", asOf);
    const query = params.toString();
    getJson<ClaimListPayload>(`/api/claims${query ? `?${query}` : ""}`)
      .then((body) => {
        if (cancelled) return;
        setPayload(body);
        setError(null);
      })
      .catch(() => {
        if (!cancelled) setError("Claims could not be loaded.");
      });
    return () => {
      cancelled = true;
    };
  }, [trialId, predicate, asOf]);

  if (error) return <Notice>{error}</Notice>;
  if (!payload) return <Notice>Loading claims.</Notice>;
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{payload.note}</p>
      <form className="flex flex-wrap gap-4" onSubmit={(event) => event.preventDefault()}>
        <label className="grid gap-1 text-sm" htmlFor="claim-trial">
          <span className="text-muted">Trial</span>
          <select
            id="claim-trial"
            className="rounded-sm border border-line bg-inset px-2 py-1 text-ink"
            value={trialId}
            onChange={(event) => setTrialId(event.target.value)}
          >
            <option value="">All trials</option>
            {payload.facets.trials.map((trial) => (
              <option key={trial} value={trial}>
                {trial}
              </option>
            ))}
          </select>
        </label>
        <AsOfField value={asOf} onChange={setAsOf} />
        <label className="grid gap-1 text-sm" htmlFor="claim-predicate">
          <span className="text-muted">Predicate</span>
          <select
            id="claim-predicate"
            className="rounded-sm border border-line bg-inset px-2 py-1 text-ink"
            value={predicate}
            onChange={(event) => setPredicate(event.target.value)}
          >
            <option value="">All predicates</option>
            {payload.facets.predicates.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
      </form>
      {payload.claims.length === 0 ? <Notice>No claims match this filter.</Notice> : null}
      <div className="overflow-x-auto rounded-sm border border-line">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-line bg-raised text-muted">
            <tr>
              <th className="px-3 py-2 font-medium">Trial</th>
              <th className="px-3 py-2 font-medium">Predicate</th>
              <th className="px-3 py-2 font-medium">Value</th>
              <th className="px-3 py-2 font-medium">Valid time</th>
              <th className="px-3 py-2 font-medium">Span</th>
              <th className="px-3 py-2 font-medium">Confidence</th>
            </tr>
          </thead>
          <tbody>
            {payload.claims.map((claim) => (
              <tr key={claim.claim_id} className="border-b border-line-subtle">
                <td className="px-3 py-2 font-mono text-xs">{claim.trial_id}</td>
                <td className="px-3 py-2">{claim.predicate}</td>
                <td className="px-3 py-2 font-mono text-xs">
                  {claim.raw_token} ({claim.canonical_value})
                </td>
                <td className="px-3 py-2 font-mono text-xs">
                  {claim.valid_time_uncertainty === "explicit" && claim.valid_time_start
                    ? `${claim.valid_time_start} to ${claim.valid_time_end}`
                    : claim.valid_time_uncertainty}
                </td>
                <td className="px-3 py-2">
                  <DocumentLink id={claim.document_id} label={claim.external_key} />
                  <p className="mt-1 max-w-md font-mono text-xs">{claim.span_text}</p>
                </td>
                <td className="px-3 py-2">{claim.confidence.calibration}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
