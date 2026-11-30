import { FormEvent, useEffect, useState } from "react";
import { getJson } from "../api";
import { DocumentLink, Notice } from "../components";
import type { RetrievalPayload, SearchPayload } from "../types";

export function SearchView() {
  const [draft, setDraft] = useState("What sample size was reported for SYNTH-005?");
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<SearchPayload | null>(null);
  const [census, setCensus] = useState<RetrievalPayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getJson<RetrievalPayload>("/api/retrieval")
      .then(setCensus)
      .catch(() => setError("The retrieval census could not be loaded."));
  }, []);

  useEffect(() => {
    if (!query) return;
    let cancelled = false;
    const params = new URLSearchParams({ q: query });
    getJson<SearchPayload>(`/api/search?${params.toString()}`)
      .then((payload) => {
        if (!cancelled) setResult(payload);
      })
      .catch(() => {
        if (!cancelled) setError("Search could not be completed.");
      });
    return () => {
      cancelled = true;
    };
  }, [query]);

  function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setQuery(draft.trim());
  }

  return (
    <div className="grid gap-4">
      <form onSubmit={submit} className="grid gap-3">
        <label className="text-sm" htmlFor="search-query">
          Span query
        </label>
        <input
          id="search-query"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          className="rounded-sm border border-line bg-inset px-3 py-2 text-sm text-ink"
        />
        <button type="submit" className="w-fit rounded-sm border border-line-strong bg-overlay px-3 py-1 text-sm">
          Search
        </button>
      </form>
      {census ? (
        <p className="text-sm text-muted">
          {census.method} on the registered questions: {census.hits}/{census.questions_scored} hit at{" "}
          {census.k}. {census.note}
        </p>
      ) : null}
      {error ? <Notice>{error}</Notice> : null}
      {result ? <SearchResults result={result} /> : <Notice>Enter a query. No model is called.</Notice>}
    </div>
  );
}

function SearchResults({ result }: { result: SearchPayload }) {
  return (
    <div className="grid gap-3">
      <p className="text-sm text-muted">{result.note}</p>
      <p className="font-mono text-xs text-muted">
        k1 {result.parameters.k1} · b {result.parameters.b} · tokens {result.token_count}
      </p>
      {result.hits.length === 0 ? <Notice>No claim span matched this query.</Notice> : null}
      <ul className="grid gap-3">
        {result.hits.map((hit) => (
          <li key={hit.claim_id} className="rounded-sm border border-line bg-raised px-3 py-2">
            <p className="text-sm">
              <span className="font-mono text-xs">{hit.rank}</span> {hit.trial_id} {hit.predicate}{" "}
              <span className="font-mono text-xs">score {hit.score}</span>
            </p>
            <p className="mt-1 font-mono text-xs">{hit.span_text}</p>
            <p className="mt-2 text-xs">
              <DocumentLink id={hit.document_id} label={hit.external_key} />
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
