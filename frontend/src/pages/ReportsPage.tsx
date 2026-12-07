import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { EventItem } from "../types";
import { StatusBadge } from "../components/StatusBadge";

const PERF_REPORTS = [
  { key: "attendees", label: "Attendee Registrations" },
  { key: "budgets", label: "Event-wise Budgets" },
  { key: "vendors", label: "Vendor Performance" },
  { key: "attendance", label: "Attendance Summary" },
  { key: "resources", label: "Resource Utilization" },
];

export const ReportsPage: React.FC = () => {
  const [section, setSection] = useState<"performance" | "foundation">("performance");
  const [perfType, setPerfType] = useState("attendees");
  const [events, setEvents] = useState<EventItem[]>([]);
  const [eventFilter, setEventFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [perfData, setPerfData] = useState<{ title: string; rows: any[] }>({
    title: "",
    rows: [],
  });

  const [foundationData, setFoundationData] = useState<any>(null);
  const [foundationTab, setFoundationTab] = useState<string>("all_events");
  const [error, setError] = useState("");

  useEffect(() => {
    const loadEventsAndFoundation = async () => {
      try {
        const [evRes, fRes] = await Promise.all([
          api.get("/events", { params: { per_page: 100 } }),
          api.get("/reports/foundation"),
        ]);
        setEvents(evRes.data.events || []);
        setFoundationData(fRes.data);
      } catch (err) {
        setError(getErrorMessage(err));
      }
    };
    loadEventsAndFoundation();
  }, []);

  useEffect(() => {
    const loadPerf = async () => {
      try {
        const res = await api.get("/reports/performance", {
          params: {
            report_type: perfType,
            event_id: eventFilter || undefined,
            date_from: dateFrom || undefined,
            date_to: dateTo || undefined,
          },
        });
        setPerfData(res.data);
      } catch (err) {
        setError(getErrorMessage(err));
      }
    };
    loadPerf();
  }, [perfType, eventFilter, dateFrom, dateTo]);

  const handleDownload = async (format: "csv" | "pdf") => {
    setError("");
    try {
      const res = await api.get("/reports/export", {
        params: {
          report_type: perfType,
          format,
          event_id: eventFilter || undefined,
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
        },
        responseType: "blob",
      });
      const blob = new Blob([res.data], {
        type: format === "pdf" ? "application/pdf" : "text/csv",
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `eventsphere_${perfType}_report.${format}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const foundationTabs = [
    { key: "all_events", label: "All Events" },
    { key: "event_schedules", label: "Event Schedules" },
    { key: "venue_availability", label: "Venue Availability" },
    { key: "resource_availability", label: "Resource Availability" },
    { key: "resource_allocations", label: "Resource Allocations" },
    { key: "upcoming_events", label: "Upcoming Events" },
  ];

  const headers = perfData.rows.length > 0 ? Object.keys(perfData.rows[0]) : [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Reports &amp; Exports</h1>
          <p className="page-subtitle">
            Generate filtered operational &amp; performance reports and export as PDF or CSV.
          </p>
        </div>
        {section === "performance" && (
          <div style={{ display: "flex", gap: 10 }}>
            <button type="button" className="btn btn-secondary" onClick={() => handleDownload("csv")}>
              <FileSpreadsheet size={15} /> Export CSV
            </button>
            <button type="button" className="btn btn-primary" onClick={() => handleDownload("pdf")}>
              <Download size={15} /> Export PDF
            </button>
          </div>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn ${section === "performance" ? "active" : ""}`}
          onClick={() => setSection("performance")}
        >
          <FileText size={14} style={{ marginRight: 6 }} />
          Performance Reports (PDF / CSV)
        </button>
        <button
          type="button"
          className={`tab-btn ${section === "foundation" ? "active" : ""}`}
          onClick={() => setSection("foundation")}
        >
          Foundation Registers
        </button>
      </div>

      {section === "performance" ? (
        <div className="card">
          <div className="card-body" style={{ paddingBottom: 10 }}>
            <div className="toolbar">
              <select
                className="form-control"
                style={{ width: 220 }}
                value={perfType}
                onChange={(e) => setPerfType(e.target.value)}
              >
                {PERF_REPORTS.map((r) => (
                  <option key={r.key} value={r.key}>
                    {r.label}
                  </option>
                ))}
              </select>

              <select
                className="form-control"
                style={{ width: 220 }}
                value={eventFilter}
                onChange={(e) => setEventFilter(e.target.value)}
              >
                <option value="">All Events</option>
                {events.map((ev) => (
                  <option key={ev.id} value={ev.id}>
                    {ev.name}
                  </option>
                ))}
              </select>

              <input
                type="date"
                className="form-control"
                style={{ width: 155 }}
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                title="From Date"
              />
              <input
                type="date"
                className="form-control"
                style={{ width: 155 }}
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                title="To Date"
              />
            </div>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  {headers.length === 0 ? (
                    <th>{perfData.title || "Report"}</th>
                  ) : (
                    headers.map((h) => <th key={h}>{h}</th>)
                  )}
                </tr>
              </thead>
              <tbody>
                {perfData.rows.length === 0 ? (
                  <tr>
                    <td colSpan={Math.max(1, headers.length)} className="empty-state">
                      No records match the selected filters.
                    </td>
                  </tr>
                ) : (
                  perfData.rows.map((row, idx) => (
                    <tr key={idx}>
                      {headers.map((h) => (
                        <td key={h}>{String(row[h] ?? "")}</td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        foundationData && (
          <>
            <div className="tabs">
              {foundationTabs.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  className={`tab-btn ${foundationTab === t.key ? "active" : ""}`}
                  onClick={() => setFoundationTab(t.key)}
                >
                  {t.label} ({(foundationData[t.key] || []).length})
                </button>
              ))}
            </div>
            <div className="card">
              <div className="table-wrap">
                {(foundationTab === "all_events" || foundationTab === "upcoming_events") && (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Code</th>
                        <th>Event</th>
                        <th>Category</th>
                        <th>Date</th>
                        <th>Venue</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(foundationData[foundationTab] || []).map((ev: any) => (
                        <tr key={ev.id}>
                          <td>{ev.event_code}</td>
                          <td style={{ fontWeight: 600 }}>{ev.name}</td>
                          <td>{ev.category}</td>
                          <td>
                            {ev.event_date} ({ev.start_time}–{ev.end_time})
                          </td>
                          <td>{ev.venue_name}</td>
                          <td>
                            <StatusBadge status={ev.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {foundationTab === "event_schedules" && (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Code</th>
                        <th>Event</th>
                        <th>Date</th>
                        <th>Start</th>
                        <th>End</th>
                        <th>Venue</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {foundationData.event_schedules.map((s: any) => (
                        <tr key={s.event_id}>
                          <td>{s.event_code}</td>
                          <td style={{ fontWeight: 600 }}>{s.name}</td>
                          <td>{s.event_date}</td>
                          <td>{s.start_time}</td>
                          <td>{s.end_time}</td>
                          <td>{s.venue_name}</td>
                          <td>
                            <StatusBadge status={s.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {foundationTab === "venue_availability" && (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Code</th>
                        <th>Venue</th>
                        <th>Type</th>
                        <th>Capacity</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {foundationData.venue_availability.map((v: any) => (
                        <tr key={v.id}>
                          <td>{v.venue_code}</td>
                          <td style={{ fontWeight: 600 }}>{v.name}</td>
                          <td>{v.venue_type}</td>
                          <td>{v.capacity}</td>
                          <td>
                            <StatusBadge status={v.availability_status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {foundationTab === "resource_availability" && (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Code</th>
                        <th>Resource</th>
                        <th>Category</th>
                        <th>Total</th>
                        <th>Available</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {foundationData.resource_availability.map((r: any) => (
                        <tr key={r.id}>
                          <td>{r.resource_code}</td>
                          <td style={{ fontWeight: 600 }}>{r.name}</td>
                          <td>{r.resource_type}</td>
                          <td>{r.total_quantity}</td>
                          <td>{r.available_quantity}</td>
                          <td>
                            <StatusBadge status={r.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {foundationTab === "resource_allocations" && (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Resource</th>
                        <th>Event</th>
                        <th>Date</th>
                        <th>Quantity</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {foundationData.resource_allocations.map((a: any) => (
                        <tr key={a.id}>
                          <td style={{ fontWeight: 600 }}>{a.resource_name}</td>
                          <td>{a.event_name}</td>
                          <td>{a.event_date}</td>
                          <td>{a.quantity_allocated}</td>
                          <td>
                            <StatusBadge status={a.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
};
