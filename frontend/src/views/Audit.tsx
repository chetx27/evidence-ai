import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getJson } from "../api";
import { Notice } from "../components";
import type { EventDetail, EventPage } from "../types";

export function AuditList() {
  const [eventType, setEventType] = useState("");
  const [page, setPage] = useState<EventPage | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams({ limit: "50" });
    if (eventType) params.set("event_type", eventType);
    getJson<EventPage>(`/api/events?${params.toString()}`)
      .then((payload) => {
        setPage(payload);
        setError(null);
      })
      .catch(() => setError("The event log could not be loaded."));
  }, [eventType]);

  if (error) return <Notice>{error}</Notice>;
  if (!page) return <Notice>Loading the event log.</Notice>;
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{page.note}</p>
      <label className="grid gap-1 text-sm" htmlFor="event-type">
        <span className="text-muted">Event type</span>
        <select
          id="event-type"
          value={eventType}
          onChange={(event) => setEventType(event.target.value)}
          className="w-fit rounded-sm border border-line bg-inset px-2 py-1 text-ink"
        >
          <option value="">All types</option>
          {page.counts.map((item) => (
            <option key={item.event_type} value={item.event_type}>
              {item.event_type} ({item.count})
            </option>
          ))}
        </select>
      </label>
      <p className="text-sm">Showing {page.events.length} of {page.total}.</p>
      <div className="overflow-x-auto rounded-sm border border-line">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-line bg-raised text-muted">
            <tr>
              <th className="px-3 py-2 font-medium">Type</th>
              <th className="px-3 py-2 font-medium">Object</th>
              <th className="px-3 py-2 font-medium">System time</th>
            </tr>
          </thead>
          <tbody>
            {page.events.map((event) => (
              <tr key={event.event_id} className="border-b border-line-subtle">
                <td className="px-3 py-2">
                  <Link className="text-accent underline" to={`/audit/${event.event_id}`}>
                    {event.event_type}
                  </Link>
                </td>
                <td className="px-3 py-2 font-mono text-xs">{event.object_id}</td>
                <td className="px-3 py-2 font-mono text-xs">{event.system_time}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AuditDetail() {
  const { eventId } = useParams();
  const [detail, setDetail] = useState<EventDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!eventId) return;
    getJson<EventDetail>(`/api/events/${eventId}`)
      .then(setDetail)
      .catch(() => setError("This event could not be loaded."));
  }, [eventId]);

  if (error) return <Notice>{error}</Notice>;
  if (!detail) return <Notice>Loading the event.</Notice>;
  return (
    <div className="grid gap-3">
      <p className="text-sm">
        {detail.event_type} <span className="font-mono text-xs">{detail.event_id}</span>
      </p>
      <p className="font-mono text-xs text-muted">{detail.system_time}</p>
      <pre className="overflow-auto rounded-sm border border-line bg-inset p-3 font-mono text-xs">
        {JSON.stringify(detail.payload, null, 2)}
      </pre>
    </div>
  );
}
