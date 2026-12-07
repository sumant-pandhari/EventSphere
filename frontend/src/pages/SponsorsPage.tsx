import React, { useEffect, useState } from "react";
import { Edit2, Plus, Trash2 } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { EventItem, SponsorItem } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const SPONSOR_CATEGORIES = ["Title", "Platinum", "Gold", "Silver", "Bronze", "Media", "Community", "Other"];

export const SponsorsPage: React.FC = () => {
  const [sponsors, setSponsors] = useState<SponsorItem[]>([]);
  const [summary, setSummary] = useState({
    confirmed_revenue: 0,
    pending_revenue: 0,
    total_sponsors: 0,
    event_wise_revenue: [] as { event_name: string; revenue: number }[],
  });
  const [events, setEvents] = useState<EventItem[]>([]);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({
    sponsor_name: "",
    company: "",
    contact_info: "",
    sponsorship_amount: 50000,
    sponsorship_category: "Gold",
    event_id: "",
    payment_status: "Pending",
    notes: "",
  });

  const loadData = async () => {
    try {
      const [sRes, eRes] = await Promise.all([
        api.get("/sponsors"),
        api.get("/events", { params: { per_page: 100 } }),
      ]);
      setSponsors(sRes.data.sponsors || []);
      setSummary(sRes.data.summary);
      setEvents(eRes.data.events || []);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const openCreate = () => {
    setEditingId(null);
    setForm({
      sponsor_name: "",
      company: "",
      contact_info: "",
      sponsorship_amount: 50000,
      sponsorship_category: "Gold",
      event_id: events[0]?.id ? String(events[0].id) : "",
      payment_status: "Pending",
      notes: "",
    });
    setModalOpen(true);
  };

  const openEdit = (s: SponsorItem) => {
    setEditingId(s.id);
    setForm({
      sponsor_name: s.sponsor_name,
      company: s.company,
      contact_info: s.contact_info,
      sponsorship_amount: s.sponsorship_amount,
      sponsorship_category: s.sponsorship_category,
      event_id: String(s.event_id),
      payment_status: s.payment_status,
      notes: s.notes || "",
    });
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const payload = {
        ...form,
        event_id: Number(form.event_id),
        sponsorship_amount: Number(form.sponsorship_amount),
      };
      if (editingId) {
        await api.put(`/sponsors/${editingId}`, payload);
        setFeedback("Sponsor updated.");
      } else {
        await api.post("/sponsors", payload);
        setFeedback("Sponsor registered.");
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Remove this sponsor?")) return;
    try {
      await api.delete(`/sponsors/${id}`);
      setFeedback("Sponsor removed.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Sponsors</h1>
          <p className="page-subtitle">
            Manage event sponsorships and track confirmed received sponsorship revenue.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Register Sponsor
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Confirmed Revenue Received</div>
          <div className="kpi-value" style={{ color: "var(--success)" }}>
            ₹{summary.confirmed_revenue.toLocaleString()}
          </div>
          <div className="kpi-sub">Only confirmed payments counted</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Pending Pledges</div>
          <div className="kpi-value" style={{ color: "var(--warning)" }}>
            ₹{summary.pending_revenue.toLocaleString()}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Sponsors</div>
          <div className="kpi-value">{summary.total_sponsors}</div>
        </div>
      </div>

      <div className="card">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Company &amp; Contact</th>
                <th>Event</th>
                <th>Tier</th>
                <th>Amount</th>
                <th>Payment Status</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sponsors.length === 0 ? (
                <tr>
                  <td colSpan={6} className="empty-state">
                    No sponsors registered yet.
                  </td>
                </tr>
              ) : (
                sponsors.map((s) => (
                  <tr key={s.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{s.company}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {s.sponsor_code} • {s.sponsor_name} ({s.contact_info})
                      </div>
                    </td>
                    <td>{s.event_name}</td>
                    <td>
                      <span className="badge badge-indigo">{s.sponsorship_category}</span>
                    </td>
                    <td style={{ fontWeight: 600 }}>₹{s.sponsorship_amount.toLocaleString()}</td>
                    <td>
                      <StatusBadge status={s.payment_status} />
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: 6 }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEdit(s)}
                        >
                          <Edit2 size={13} />
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          style={{ color: "var(--danger)" }}
                          onClick={() => handleDelete(s.id)}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingId ? "Edit Sponsor" : "Register Sponsor"}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="sponsor-form" className="btn btn-primary">
              Save Sponsor
            </button>
          </>
        }
      >
        <form id="sponsor-form" onSubmit={handleSave} className="form-grid">
          <div className="form-group">
            <label className="form-label">Sponsor Contact Name</label>
            <input
              className="form-control"
              required
              value={form.sponsor_name}
              onChange={(e) => setForm({ ...form, sponsor_name: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Company</label>
            <input
              className="form-control"
              required
              value={form.company}
              onChange={(e) => setForm({ ...form, company: e.target.value })}
            />
          </div>
          <div className="form-group full">
            <label className="form-label">Contact Info (Email / Phone)</label>
            <input
              className="form-control"
              required
              value={form.contact_info}
              onChange={(e) => setForm({ ...form, contact_info: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Associated Event</label>
            <select
              className="form-control"
              required
              value={form.event_id}
              onChange={(e) => setForm({ ...form, event_id: e.target.value })}
            >
              <option value="">Select event...</option>
              {events.map((ev) => (
                <option key={ev.id} value={ev.id}>
                  {ev.name}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Sponsorship Tier</label>
            <select
              className="form-control"
              value={form.sponsorship_category}
              onChange={(e) => setForm({ ...form, sponsorship_category: e.target.value })}
            >
              {SPONSOR_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Amount (₹)</label>
            <input
              type="number"
              min={1}
              className="form-control"
              required
              value={form.sponsorship_amount}
              onChange={(e) =>
                setForm({ ...form, sponsorship_amount: Number(e.target.value) })
              }
            />
          </div>
          <div className="form-group">
            <label className="form-label">Payment Status</label>
            <select
              className="form-control"
              value={form.payment_status}
              onChange={(e) => setForm({ ...form, payment_status: e.target.value })}
            >
              <option value="Pending">Pending</option>
              <option value="Confirmed">Confirmed</option>
              <option value="Cancelled">Cancelled</option>
            </select>
          </div>
        </form>
      </Modal>
    </div>
  );
};

