import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Calendar, Download, MapPin, Printer, ShieldCheck, User } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { TicketInfo } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const TicketPage: React.FC = () => {
  const { ticketCode } = useParams();
  const [ticket, setTicket] = useState<TicketInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get(`/tickets/${ticketCode}`);
        setTicket(res.data.ticket);
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [ticketCode]);

  const handleDownloadQr = () => {
    if (!ticket?.qr_code_data_uri) return;
    const link = document.createElement("a");
    link.href = ticket.qr_code_data_uri;
    link.download = `${ticket.ticket_code}.png`;
    link.click();
  };

  if (loading) return <div className="card card-body">Loading digital ticket...</div>;
  if (error || !ticket) {
    return <div className="alert alert-error">{error || "Ticket not found."}</div>;
  }

  return (
    <div style={{ maxWidth: 720, margin: "0 auto" }}>
      <div className="page-header no-print">
        <div>
          <Link to="/attendees" className="btn btn-ghost btn-sm" style={{ paddingLeft: 0 }}>
            <ArrowLeft size={15} /> Back to Attendees
          </Link>
          <h1 className="page-title">Digital Event Ticket</h1>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button type="button" className="btn btn-secondary" onClick={handleDownloadQr}>
            <Download size={15} /> Download QR
          </button>
          <button type="button" className="btn btn-primary" onClick={() => window.print()}>
            <Printer size={15} /> Print Ticket
          </button>
        </div>
      </div>

      <div
        className="card"
        style={{
          overflow: "hidden",
          border: "1px solid var(--border-strong)",
          boxShadow: "var(--shadow-md)",
        }}
      >
        <div
          style={{
            background: "linear-gradient(135deg, #0f172a 0%, #312e81 100%)",
            color: "#ffffff",
            padding: "24px 28px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 16,
            flexWrap: "wrap",
          }}
        >
          <div>
            <div style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.08em", color: "#c7d2fe" }}>
              EventSphere Official Pass • {ticket.attendee_category}
            </div>
            <h2 style={{ margin: "6px 0 0", fontSize: 22 }}>{ticket.event_name}</h2>
          </div>
          <StatusBadge status={ticket.status} />
        </div>

        <div
          className="card-body"
          style={{
            display: "grid",
            gridTemplateColumns: "1fr auto",
            gap: 24,
            alignItems: "center",
          }}
        >
          <div style={{ display: "grid", gap: 14 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <User size={17} color="var(--accent)" />
              <div>
                <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>ATTENDEE</div>
                <div style={{ fontWeight: 700, fontSize: 16 }}>{ticket.attendee_name}</div>
                <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                  {ticket.attendee_email}
                </div>
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <Calendar size={17} color="var(--accent)" />
              <div>
                <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>DATE &amp; TIME</div>
                <div style={{ fontWeight: 600 }}>
                  {ticket.event_date} • {ticket.start_time} – {ticket.end_time}
                </div>
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <MapPin size={17} color="var(--accent)" />
              <div>
                <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>VENUE</div>
                <div style={{ fontWeight: 600 }}>{ticket.venue_name}</div>
                <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                  {ticket.venue_address}
                </div>
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <ShieldCheck size={17} color="var(--accent)" />
              <div>
                <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>TICKET ID</div>
                <div style={{ fontWeight: 700, fontFamily: "monospace", fontSize: 15 }}>
                  {ticket.ticket_code}
                </div>
              </div>
            </div>
          </div>

          <div
            style={{
              textAlign: "center",
              padding: 14,
              border: "1px dashed var(--border-strong)",
              borderRadius: 12,
              background: "#ffffff",
            }}
          >
            {ticket.qr_code_data_uri && (
              <img
                src={ticket.qr_code_data_uri}
                alt={`QR code for ${ticket.ticket_code}`}
                style={{ width: 170, height: 170, display: "block" }}
              />
            )}
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 6 }}>
              Scan at venue entrance
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

