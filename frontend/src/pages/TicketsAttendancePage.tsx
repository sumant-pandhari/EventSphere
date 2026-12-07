import React, { useEffect, useRef, useState } from "react";
import { Html5Qrcode } from "html5-qrcode";
import { Camera, CameraOff, CheckCircle2, QrCode, SearchCheck, ShieldAlert } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { AttendanceRecord, AttendanceSummary, EventItem } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const TicketsAttendancePage: React.FC = () => {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [selectedEventId, setSelectedEventId] = useState("");
  const [summary, setSummary] = useState<AttendanceSummary>({
    total_registered: 0,
    total_present: 0,
    total_absent: 0,
    total_cancelled: 0,
    attendance_percentage: 0,
  });
  const [records, setRecords] = useState<AttendanceRecord[]>([]);

  const [ticketInput, setTicketInput] = useState("");
  const [actionResult, setActionResult] = useState<{
    type: "success" | "error" | "info";
    message: string;
  } | null>(null);
  const [verifyOutput, setVerifyOutput] = useState<any>(null);

  const [scannerActive, setScannerActive] = useState(false);
  const scannerRef = useRef<Html5Qrcode | null>(null);

  const loadSummary = async () => {
    try {
      const [evRes, sumRes] = await Promise.all([
        api.get("/events", { params: { per_page: 100 } }),
        api.get("/attendance/summary", {
          params: { event_id: selectedEventId || undefined },
        }),
      ]);
      setEvents(evRes.data.events || []);
      setSummary(sumRes.data.summary);
      setRecords(sumRes.data.records || []);
    } catch (err) {
      setActionResult({ type: "error", message: getErrorMessage(err) });
    }
  };

  useEffect(() => {
    loadSummary();
  }, [selectedEventId]);

  useEffect(() => {
    return () => {
      if (scannerRef.current && scannerRef.current.isScanning) {
        scannerRef.current.stop().catch(() => {});
      }
    };
  }, []);

  const startScanner = async () => {
    setActionResult(null);
    try {
      const html5QrCode = new Html5Qrcode("qr-reader");
      scannerRef.current = html5QrCode;
      setScannerActive(true);
      await html5QrCode.start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 220, height: 220 } },
        async (decodedText) => {
          setTicketInput(decodedText);
          await stopScanner();
          await performCheckIn(decodedText, "QR Scan");
        },
        () => {}
      );
    } catch (err) {
      setScannerActive(false);
      setActionResult({
        type: "error",
        message: "Camera unavailable or permission denied. Use manual Ticket ID entry below.",
      });
    }
  };

  const stopScanner = async () => {
    if (scannerRef.current) {
      try {
        if (scannerRef.current.isScanning) {
          await scannerRef.current.stop();
        }
      } catch {
        // ignore
      }
    }
    setScannerActive(false);
  };

  const performVerify = async () => {
    setActionResult(null);
    setVerifyOutput(null);
    try {
      const res = await api.post("/tickets/verify", { ticket_code: ticketInput });
      setVerifyOutput(res.data);
      setActionResult({ type: "success", message: res.data.reason });
    } catch (err: any) {
      const data = err?.response?.data;
      setVerifyOutput(data || null);
      setActionResult({ type: "error", message: data?.reason || getErrorMessage(err) });
    }
  };

  const performCheckIn = async (codeOverride?: string, method = "Manual") => {
    const code = codeOverride ?? ticketInput;
    setActionResult(null);
    setVerifyOutput(null);
    try {
      const res = await api.post("/attendance/check-in", {
        ticket_code: code,
        verification_method: method,
      });
      setActionResult({
        type: "success",
        message: `Checked in ${res.data.ticket?.attendee_name} (${res.data.ticket?.ticket_code})!`,
      });
      setTicketInput("");
      await loadSummary();
    } catch (err) {
      setActionResult({ type: "error", message: getErrorMessage(err) });
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Tickets &amp; Attendance</h1>
          <p className="page-subtitle">
            Scan digital QR passes, verify ticket validity, and record real-time check-ins.
          </p>
        </div>

        <select
          className="form-control"
          style={{ width: 260 }}
          value={selectedEventId}
          onChange={(e) => setSelectedEventId(e.target.value)}
        >
          <option value="">All Events Summary</option>
          {events.map((ev) => (
            <option key={ev.id} value={ev.id}>
              {ev.name}
            </option>
          ))}
        </select>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total Registered</div>
          <div className="kpi-value">{summary.total_registered}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Present</div>
          <div className="kpi-value" style={{ color: "var(--success)" }}>
            {summary.total_present}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Absent</div>
          <div className="kpi-value">{summary.total_absent}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Cancelled</div>
          <div className="kpi-value" style={{ color: "var(--danger)" }}>
            {summary.total_cancelled}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Attendance Rate</div>
          <div className="kpi-value" style={{ color: "var(--accent)" }}>
            {summary.attendance_percentage}%
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">QR Scanner &amp; Manual Check-in</h3>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={scannerActive ? stopScanner : startScanner}
            >
              {scannerActive ? (
                <>
                  <CameraOff size={14} /> Stop Camera
                </>
              ) : (
                <>
                  <Camera size={14} /> Scan QR Camera
                </>
              )}
            </button>
          </div>
          <div className="card-body" style={{ display: "grid", gap: 14 }}>
            <div
              id="qr-reader"
              style={{
                display: scannerActive ? "block" : "none",
                width: "100%",
                borderRadius: 10,
                overflow: "hidden",
              }}
            />

            {actionResult && (
              <div
                className={`alert ${
                  actionResult.type === "success" ? "alert-success" : "alert-error"
                }`}
              >
                {actionResult.type === "success" ? (
                  <CheckCircle2 size={16} />
                ) : (
                  <ShieldAlert size={16} />
                )}
                <span>{actionResult.message}</span>
              </div>
            )}

            <div className="form-group">
              <label className="form-label">Ticket ID or QR Payload</label>
              <input
                className="form-control"
                value={ticketInput}
                onChange={(e) => setTicketInput(e.target.value)}
                placeholder="e.g. TKT-001-A1B2C3"
              />
            </div>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={!ticketInput.trim()}
                onClick={performVerify}
              >
                <SearchCheck size={16} /> Verify Ticket
              </button>
              <button
                type="button"
                className="btn btn-primary"
                disabled={!ticketInput.trim()}
                onClick={() => performCheckIn()}
              >
                <QrCode size={16} /> Check In Attendee
              </button>
            </div>

            {verifyOutput?.ticket && (
              <div
                style={{
                  padding: 12,
                  background: "var(--bg-page)",
                  border: "1px solid var(--border)",
                  borderRadius: 8,
                  fontSize: 13,
                }}
              >
                <div>
                  <strong>Attendee:</strong> {verifyOutput.ticket.attendee_name} (
                  {verifyOutput.ticket.attendee_category})
                </div>
                <div>
                  <strong>Event:</strong> {verifyOutput.ticket.event_name}
                </div>
                <div>
                  <strong>Status:</strong> {verifyOutput.ticket.status}
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Check-ins</h3>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Attendee</th>
                  <th>Ticket</th>
                  <th>Method</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {records.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="empty-state">
                      No check-ins recorded yet.
                    </td>
                  </tr>
                ) : (
                  records.slice(0, 12).map((rec) => (
                    <tr key={rec.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{rec.attendee_name}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                          {rec.event_name}
                        </div>
                      </td>
                      <td style={{ fontFamily: "monospace" }}>{rec.ticket_code}</td>
                      <td>{rec.verification_method}</td>
                      <td>
                        <StatusBadge status={rec.check_in_status} />
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};

