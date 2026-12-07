import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle,
  Edit2,
  Eye,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { EventItem, Venue } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const CATEGORIES = [
  "Conference",
  "Seminar",
  "Workshop",
  "College Event",
  "Corporate Event",
  "Exhibition",
  "Sports Event",
  "Other",
];

const STATUSES = ["Draft", "Upcoming", "Ongoing", "Completed", "Cancelled"];

const EMPTY_FORM = {
  name: "",
  description: "",
  category: "Conference",
  event_date: "",
  start_time: "10:00",
  end_time: "12:00",
  venue_id: "",
  expected_attendees: 50,
  max_capacity: 100,
  status: "Draft",
  budget: 0,
};

export const EventsPage: React.FC = () => {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [formError, setFormError] = useState("");
  const [availabilityCheck, setAvailabilityCheck] = useState<{
    is_available: boolean;
    issues: string[];
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [evRes, venRes] = await Promise.all([
        api.get("/events", {
          params: {
            search: search || undefined,
            category: categoryFilter || undefined,
            status: statusFilter || undefined,
            per_page: 50,
          },
        }),
        api.get("/venues", { params: { per_page: 100 } }),
      ]);
      setEvents(evRes.data.events || []);
      setVenues(venRes.data.venues || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, categoryFilter, statusFilter]);

  const openCreateModal = () => {
    setEditingId(null);
    setForm({
      ...EMPTY_FORM,
      venue_id: venues[0]?.id ? String(venues[0].id) : "",
    });
    setFormError("");
    setAvailabilityCheck(null);
    setModalOpen(true);
  };

  const openEditModal = (ev: EventItem) => {
    setEditingId(ev.id);
    setForm({
      name: ev.name,
      description: ev.description || "",
      category: ev.category,
      event_date: ev.event_date,
      start_time: ev.start_time,
      end_time: ev.end_time,
      venue_id: String(ev.venue_id),
      expected_attendees: ev.expected_attendees,
      max_capacity: ev.max_capacity,
      status: ev.status,
      budget: ev.budget,
    });
    setFormError("");
    setAvailabilityCheck(null);
    setModalOpen(true);
  };

  const runLiveVenueCheck = async () => {
    if (!form.venue_id || !form.event_date || !form.start_time || !form.end_time) return;
    try {
      const res = await api.post(`/venues/${form.venue_id}/check-availability`, {
        event_date: form.event_date,
        start_time: form.start_time,
        end_time: form.end_time,
        expected_attendees: Number(form.expected_attendees),
        exclude_event_id: editingId || undefined,
      });
      setAvailabilityCheck(res.data);
    } catch (err) {
      setAvailabilityCheck({
        is_available: false,
        issues: [getErrorMessage(err)],
      });
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      const payload = {
        ...form,
        venue_id: Number(form.venue_id),
        expected_attendees: Number(form.expected_attendees),
        max_capacity: Number(form.max_capacity),
        budget: Number(form.budget),
      };
      if (editingId) {
        await api.put(`/events/${editingId}`, payload);
        setFeedback("Event updated successfully.");
      } else {
        await api.post("/events", payload);
        setFeedback("Event created successfully.");
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleConfirm = async (id: number) => {
    setError("");
    setFeedback("");
    try {
      await api.post(`/events/${id}/confirm`);
      setFeedback("Event confirmed and venue/resource conflicts validated.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Delete this event and release its allocated resources?")) return;
    setError("");
    try {
      await api.delete(`/events/${id}`);
      setFeedback("Event deleted.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Events</h1>
          <p className="page-subtitle">
            Create, schedule, validate venue capacity, detect time conflicts, and confirm events.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreateModal}>
          <Plus size={16} /> Create Event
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
                placeholder="Search events by name or code..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <select
              className="form-control"
              style={{ width: 170 }}
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
            >
              <option value="">All Categories</option>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>

            <select
              className="form-control"
              style={{ width: 150 }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Event</th>
                <th>Category</th>
                <th>Date &amp; Time</th>
                <th>Venue</th>
                <th>Capacity</th>
                <th>Budget</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={8} className="empty-state">
                    Loading events...
                  </td>
                </tr>
              ) : events.length === 0 ? (
                <tr>
                  <td colSpan={8} className="empty-state">
                    No events match your filters.
                  </td>
                </tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.id}>
                    <td>
                      <Link
                        to={`/events/${ev.id}`}
                        style={{ fontWeight: 600, color: "var(--accent)" }}
                      >
                        {ev.name}
                      </Link>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {ev.event_code}
                      </div>
                    </td>
                    <td>{ev.category}</td>
                    <td>
                      <div>{ev.event_date}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {ev.start_time} – {ev.end_time}
                      </div>
                    </td>
                    <td>{ev.venue_name}</td>
                    <td>
                      {ev.expected_attendees} / {ev.max_capacity}
                    </td>
                    <td>₹{ev.budget.toLocaleString()}</td>
                    <td>
                      <StatusBadge status={ev.status} />
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: 6 }}>
                        <Link
                          to={`/events/${ev.id}`}
                          className="btn btn-secondary btn-sm"
                          title="View Details & Resources"
                        >
                          <Eye size={14} />
                        </Link>
                        {ev.status === "Draft" && (
                          <button
                            type="button"
                            className="btn btn-success btn-sm"
                            onClick={() => handleConfirm(ev.id)}
                            title="Confirm Booking"
                          >
                            <CheckCircle size={14} /> Confirm
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEditModal(ev)}
                          title="Edit"
                        >
                          <Edit2 size={14} />
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          style={{ color: "var(--danger)" }}
                          onClick={() => handleDelete(ev.id)}
                          title="Delete"
                        >
                          <Trash2 size={14} />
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
        title={editingId ? "Edit Event" : "Create New Event"}
        size="lg"
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={runLiveVenueCheck}
            >
              Check Venue &amp; Conflicts
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="event-form" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : editingId ? "Save Changes" : "Create Event"}
            </button>
          </>
        }
      >
        {formError && <div className="alert alert-error">{formError}</div>}

        {availabilityCheck && (
          <div
            className={`alert ${
              availabilityCheck.is_available ? "alert-success" : "alert-warning"
            }`}
          >
            <AlertTriangle size={16} />
            <div>
              {availabilityCheck.is_available
                ? "Venue is available with sufficient capacity and zero schedule conflicts."
                : availabilityCheck.issues.join(" ")}
            </div>
          </div>
        )}

        <form id="event-form" onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Event Name</label>
            <input
              className="form-control"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g. Springboard Annual Tech Summit"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Category</label>
            <select
              className="form-control"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Status</label>
            <select
              className="form-control"
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Event Date</label>
            <input
              type="date"
              className="form-control"
              required
              value={form.event_date}
              onChange={(e) => setForm({ ...form, event_date: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Venue</label>
            <select
              className="form-control"
              required
              value={form.venue_id}
              onChange={(e) => setForm({ ...form, venue_id: e.target.value })}
            >
              <option value="">Select venue...</option>
              {venues.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name} (Cap: {v.capacity} • {v.availability_status})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Start Time</label>
            <input
              type="time"
              className="form-control"
              required
              value={form.start_time}
              onChange={(e) => setForm({ ...form, start_time: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">End Time</label>
            <input
              type="time"
              className="form-control"
              required
              value={form.end_time}
              onChange={(e) => setForm({ ...form, end_time: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Expected Attendees</label>
            <input
              type="number"
              min={0}
              className="form-control"
              required
              value={form.expected_attendees}
              onChange={(e) => setForm({ ...form, expected_attendees: Number(e.target.value) })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Maximum Capacity</label>
            <input
              type="number"
              min={1}
              className="form-control"
              required
              value={form.max_capacity}
              onChange={(e) => setForm({ ...form, max_capacity: Number(e.target.value) })}
            />
          </div>

          <div className="form-group full">
            <label className="form-label">Allocated Budget (₹)</label>
            <input
              type="number"
              min={0}
              step="0.01"
              className="form-control"
              value={form.budget}
              onChange={(e) => setForm({ ...form, budget: Number(e.target.value) })}
            />
          </div>

          <div className="form-group full">
            <label className="form-label">Description</label>
            <textarea
              className="form-control"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Objectives, agenda highlights, and special notes..."
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

