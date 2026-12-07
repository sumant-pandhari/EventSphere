import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Edit2, Plus, QrCode, Search, UserX } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { EventItem, Registration } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const ATTENDEE_CATEGORIES = ["VIP", "Guest", "Speaker", "Sponsor", "Volunteer", "General"];

export const AttendeesPage: React.FC = () => {
  const [registrations, setRegistrations] = useState<Registration[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [eventFilter, setEventFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [formError, setFormError] = useState("");
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    organization: "",
    event_id: "",
    category: "General",
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [attRes, evRes] = await Promise.all([
        api.get("/attendees", {
          params: {
            search: search || undefined,
            event_id: eventFilter || undefined,
            category: categoryFilter || undefined,
            per_page: 50,
          },
        }),
        api.get("/events", { params: { per_page: 100 } }),
      ]);
      setRegistrations(attRes.data.registrations || []);
      setEvents(evRes.data.events || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, eventFilter, categoryFilter]);

  const openRegister = () => {
    setEditingId(null);
    const activeEvent = events.find((e) => e.status === "Upcoming" || e.status === "Ongoing") || events[0];
    setForm({
      full_name: "",
      email: "",
      phone: "",
      organization: "",
      event_id: activeEvent ? String(activeEvent.id) : "",
      category: "General",
    });
    setFormError("");
    setModalOpen(true);
  };

  const openEdit = (r: Registration) => {
    setEditingId(r.id);
    setForm({
      full_name: r.full_name,
      email: r.email,
      phone: r.phone,
      organization: r.organization || "",
      event_id: String(r.event_id),
      category: r.category,
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");
    try {
      if (editingId) {
        await api.put(`/attendees/${editingId}`, {
          full_name: form.full_name,
          email: form.email,
          phone: form.phone,
          organization: form.organization,
          category: form.category,
        });
        setFeedback("Attendee details updated.");
      } else {
        const res = await api.post("/attendees", {
          ...form,
          event_id: Number(form.event_id),
        });
        setFeedback(
          `Attendee registered! Digital Ticket ${res.data.ticket?.ticket_code} generated.`
        );
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setFormError(getErrorMessage(err));
    }
  };

  const handleCancel = async (id: number) => {
    if (!window.confirm("Cancel this registration and invalidate its digital ticket?")) return;
    setError("");
    try {
      await api.post(`/attendees/${id}/cancel`);
      setFeedback("Registration cancelled.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Attendees</h1>
          <p className="page-subtitle">
            Register attendees, validate event capacity, prevent duplicates, and issue QR tickets.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openRegister}>
          <Plus size={16} /> Register Attendee
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="card">
        <div className="card-body" style={{ paddingBottom: 8 }}>
          <div className="toolbar">
            <div className="search-wrap">
              <Search size={16} />
              <input
                className="form-control"
                placeholder="Search by name, email, phone, ticket ID..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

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

            <select
              className="form-control"
              style={{ width: 160 }}
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
            >
              <option value="">All Categories</option>
              {ATTENDEE_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Attendee</th>
                <th>Event</th>
                <th>Category</th>
                <th>Ticket ID</th>
                <th>Status</th>
                <th>Check-in</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="empty-state">
                    Loading attendees...
                  </td>
                </tr>
              ) : registrations.length === 0 ? (
                <tr>
                  <td colSpan={7} className="empty-state">
                    No registrations found.
                  </td>
                </tr>
              ) : (
                registrations.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{r.full_name}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {r.email} • {r.phone}
                      </div>
                    </td>
                    <td>
                      <div>{r.event_name}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {r.event_date}
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-slate">{r.category}</span>
                    </td>
                    <td>
                      {r.ticket_code ? (
                        <Link
                          to={`/tickets/${r.ticket_code}`}
                          style={{ fontWeight: 600, color: "var(--accent)" }}
                        >
                          {r.ticket_code}
                        </Link>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      <StatusBadge status={r.status} />
                    </td>
                    <td>
                      {r.checked_in ? (
                        <StatusBadge status="Present" />
                      ) : (
                        <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Not yet</span>
                      )}
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: 6 }}>
                        {r.ticket_code && (
                          <Link
                            to={`/tickets/${r.ticket_code}`}
                            className="btn btn-secondary btn-sm"
                            title="View Digital Ticket"
                          >
                            <QrCode size={14} /> Ticket
                          </Link>
                        )}
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEdit(r)}
                          title="Edit"
                        >
                          <Edit2 size={14} />
                        </button>
                        {r.status !== "Cancelled" && (
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            style={{ color: "var(--danger)" }}
                            onClick={() => handleCancel(r.id)}
                            title="Cancel Registration"
                          >
                            <UserX size={14} />
                          </button>
                        )}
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
        title={editingId ? "Edit Attendee Registration" : "Register New Attendee"}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="attendee-form" className="btn btn-primary">
              {editingId ? "Save Changes" : "Register & Generate Ticket"}
            </button>
          </>
        }
      >
        {formError && <div className="alert alert-error">{formError}</div>}
        <form id="attendee-form" onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Full Name</label>
            <input
              className="form-control"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input
              type="email"
              className="form-control"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Phone Number</label>
            <input
              className="form-control"
              required
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+91-9876543210"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Event</label>
            <select
              className="form-control"
              required
              disabled={!!editingId}
              value={form.event_id}
              onChange={(e) => setForm({ ...form, event_id: e.target.value })}
            >
              <option value="">Select event...</option>
              {events.map((ev) => (
                <option key={ev.id} value={ev.id}>
                  {ev.name} ({ev.event_date})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Attendee Category</label>
            <select
              className="form-control"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            >
              {ATTENDEE_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group full">
            <label className="form-label">Organization (Optional)</label>
            <input
              className="form-control"
              value={form.organization}
              onChange={(e) => setForm({ ...form, organization: e.target.value })}
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

