import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getJson } from "../api";
import { AsOfField, DocumentLink, Notice, Panel } from "../components";
import type { TimelinePayload, TimelineTrial } from "../types";

const DAY = 24 * 60 * 60 * 1000;

export function TimelineView() {
  const [payload, setPayload] = useState<TimelinePayload | null>(null);
  const [asOf, setAsOf] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const query = asOf ? `?assertion_time_lte=${asOf}` : "";
    getJson<TimelinePayload>(`/api/timeline${query}`)
      .then(setPayload)
      .catch(() => setError("The timeline could not be loaded."));
  }, [asOf]);

  if (error) return <Notice>{error}</Notice>;
  if (!payload) return <Notice>Loading study periods.</Notice>;
  const scale = bounds(payload.trials);
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{payload.note}</p>
      <AsOfField value={asOf} onChange={setAsOf} />
      {payload.as_of_note ? <p className="text-sm text-muted">{payload.as_of_note}</p> : null}
      {payload.trials.map((trial) => (
        <Panel key={trial.trial_id} title={trial.trial_id}>
          <TrialLane trial={trial} scale={scale} />
        </Panel>
      ))}
    </div>
  );
}

function TrialLane({
  trial,
  scale,
}: {
  trial: TimelineTrial;
  scale: { min: number; max: number } | null;
}) {
  return (
    <div className="grid gap-3 text-sm">
      {trial.entity_id ? (
        <p>
          <Link className="text-accent underline" to={`/entities/${trial.entity_id}`}>
            Entity {trial.trial_id}
          </Link>
        </p>
      ) : null}
      {trial.intervals.length === 0 ? (
        <p>No explicit study-period interval is recorded.</p>
      ) : (
        trial.intervals.map((interval) => (
          <div key={`${interval.valid_time_start}-${interval.valid_time_end}`}>
            <p className="font-mono text-xs">
              {interval.valid_time_start} to {interval.valid_time_end} ({interval.valid_time_uncertainty}
              , {interval.claim_count} claims)
            </p>
            {scale ? (
              <div className="relative mt-2 h-3 rounded-sm border border-line bg-inset" aria-hidden="true">
                <div
                  className="absolute top-0 h-full border border-line-strong bg-temporal"
                  style={barStyle(scale, interval.valid_time_start, interval.valid_time_end)}
                />
              </div>
            ) : null}
            <p className="mt-1 text-xs text-muted">{interval.predicates.join(", ")}</p>
          </div>
        ))
      )}
      <div>
        <p className="text-muted">Document dates</p>
        <ul className="mt-1 grid gap-1">
          {trial.assertions.map((assertion) => (
            <li key={assertion.document_id} className="font-mono text-xs">
              <DocumentLink id={assertion.document_id} label={assertion.external_key} />{" "}
              {assertion.document_date ?? "undated"} ({assertion.document_date_uncertainty ?? "unknown"})
            </li>
          ))}
        </ul>
      </div>
      <div>
        <p className="text-muted">Intervals not drawn</p>
        {trial.unselected.length === 0 ? (
          <p className="mt-1">None. Every claim on this trial has an explicit interval.</p>
        ) : (
          <ul className="mt-1 grid gap-1">
            {trial.unselected.map((item) => (
              <li key={item.claim_id} className="font-mono text-xs text-uncertain">
                not drawn: {item.external_key} {item.predicate} ({item.valid_time_uncertainty})
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

function bounds(trials: TimelineTrial[]): { min: number; max: number } | null {
  const values: number[] = [];
  for (const trial of trials) {
    for (const interval of trial.intervals) {
      values.push(day(interval.valid_time_start), day(interval.valid_time_end));
    }
    for (const assertion of trial.assertions) {
      if (assertion.document_date) values.push(day(assertion.document_date));
    }
  }
  if (values.length === 0) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  return { min, max: max === min ? min + DAY : max };
}

function barStyle(scale: { min: number; max: number }, start: string, end: string) {
  const span = scale.max - scale.min;
  const left = ((day(start) - scale.min) / span) * 100;
  const width = Math.max(((day(end) - day(start)) / span) * 100, 0.5);
  return { left: `${left}%`, width: `${width}%` };
}

function day(iso: string): number {
  return Date.parse(`${iso}T00:00:00Z`);
}
