import React, { useState } from "react";
import { CheckCircle2, SearchCheck, ShieldAlert } from "lucide-react";
import api, { getErrorMessage } from "../services/api";

export const VerifyTicketPage: React.FC = () => {
  const [ticketCode, setTicketCode] = useState("");
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setResult(null);
    try {
      const res = await api.post("/tickets/verify", { ticket_code: ticketCode });
      setResult(res.data);
    } catch (err: any) {
      setResult(err?.response?.data || null);
      setError(err?.response?.data?.reason || getErrorMessage(err));
    }
  };

  return (
    <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: 20 }}>
      <div className="card" style={{ width: "100%", maxWidth: 480 }}>
        <div className="card-header">
          <h2 className="card-title">EventSphere Ticket Verification</h2>
        </div>
        <div className="card-body">
          <form onSubmit={handleVerify} style={{ display: "grid", gap: 14 }}>
            <div className="form-group">
              <label className="form-label">Enter Ticket ID</label>
              <input
                className="form-control"
                required
                value={ticketCode}
                onChange={(e) => setTicketCode(e.target.value)}
                placeholder="e.g. TKT-001-A1B2C3"
              />
            </div>
            <button type="submit" className="btn btn-primary">
              <SearchCheck size={16} /> Verify Ticket
            </button>
          </form>

          {error && (
            <div className="alert alert-error" style={{ marginTop: 16 }}>
              <ShieldAlert size={16} />
              <span>{error}</span>
            </div>
          )}

          {result?.valid && (
            <div className="alert alert-success" style={{ marginTop: 16 }}>
              <CheckCircle2 size={16} />
              <div>
                <strong>{result.reason}</strong>
                {result.ticket && (
                  <div style={{ marginTop: 4, fontSize: 12.5 }}>
                    {result.ticket.attendee_name} • {result.ticket.event_name}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

