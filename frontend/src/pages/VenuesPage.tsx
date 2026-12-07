import React, { useEffect, useState } from "react";
import { CalendarSearch, Edit2, Plus, Search, Trash2 } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { Venue } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const VENUE_TYPES = [
  "Auditorium",
  "Conference Hall",
  "Seminar Hall",
  "Open Ground",
  "Banquet Hall",
  "Classroom",
  "Other",
];

const AVAILABILITY_STATUSES = ["Available", "Maintenance", "Unavailable"];

const EMPTY_VENUE = {
  name: "",
  venue_type: "Auditorium",
  address: "",
  capacity: 200,
  description: "",
  availability_status: "Available",
  facilities: "",
};

export const VenuesPage: React.FC = () => {
  const [venues, setVenues] = useState<Venue[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY_VENUE });
  const [formError, setFormError] = useState("");

  const [checkModalOpen, setCheckModalOpen] = useState(false);
  const [checkingVenue, setCheckingVenue] = useState<Venue | null>(null);
  const [checkParams, setCheckParams] = useState({
    event_date: new Date().toISOString().slice(0, 10),
    start_time: "10:00",
    end_time: "12:00",
    expected_attendees: 100,
  });
  const [checkResult, setCheckResult] = useState<{
    is_available: boolean;
    issues: string[];
  } | null>(null);

  const loadVenues = async () => {
    setLoading(true);
    try {
      const res = await api.get("/venues", {
        params: {
          search: search || undefined,
          venue_type: typeFilter || undefined,
          per_page: 50,
        },
      });
      setVenues(res.data.venues || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadVenues();
  }, [search, typeFilter]);

  const openCreate = () => {
    setEditingId(null);
    setForm({ ...EMPTY_VENUE });
    setFormError("");
    setModalOpen(true);
  };

  const openEdit = (v: Venue) => {
    setEditingId(v.id);
    setForm({
      name: v.name,
      venue_type: v.venue_type,
      address: v.address,
      capacity: v.capacity,
      description: v.description || "",
      availability_status: v.availability_status,
      facilities: v.facilities_text || "",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");
    try {
      const payload = { ...form, capacity: Number(form.capacity) };
      if (editingId) {
        await api.put(`/venues/${editingId}`, payload);
        setFeedback("Venue updated successfully.");
      } else {
        await api.post("/venues", payload);
        setFeedback("Venue added successfully.");
      }
      setModalOpen(false);
      await loadVenues();
    } catch (err) {
      setFormError(getErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Delete this venue?")) return;
    setError("");
    try {
      await api.delete(`/venues/${id}`);
      setFeedback("Venue deleted.");
      await loadVenues();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const runSlotCheck = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checkingVenue) return;
    try {
      const res = await api.post(`/venues/${checkingVenue.id}/check-availability`, checkParams);
      setCheckResult(res.data);
    } catch (err) {
      setCheckResult({ is_available: false, issues: [getErrorMessage(err)] });
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Venues</h1>
          <p className="page-subtitle">
            Manage event spaces, seating capacities, facilities, and real-time slot availability.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Add Venue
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
                placeholder="Search venues by name, location, facilities..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <select
              className="form-control"
              style={{ width: 190 }}
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
            >
              <option value="">All Venue Types</option>
              {VENUE_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Venue</th>
                <th>Type</th>
                <th>Capacity</th>
                <th>Facilities</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="empty-state">
                    Loading venues...
                  </td>
                </tr>
              ) : venues.length === 0 ? (
                <tr>
                  <td colSpan={7} className="empty-state">
                    No venues found.
                  </td>
                </tr>
              ) : (
                venues.map((v) => (
                  <tr key={v.id}>
                    <td>{v.venue_code}</td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{v.name}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{v.address}</div>
                    </td>
                    <td>{v.venue_type}</td>
                    <td>{v.capacity.toLocaleString()}</td>
                    <td>
                      <div style={{ display: "flex", gap: 4, flexWrap: "wrap", maxWidth: 260 }}>
                        {v.facilities.slice(0, 3).map((f) => (
                          <span key={f} className="badge badge-slate">
                            {f}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td>
                      <StatusBadge status={v.availability_status} />
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: 6 }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => {
                            setCheckingVenue(v);
                            setCheckResult(null);
                            setCheckModalOpen(true);
                          }}
                          title="Check Slot Availability"
                        >
                          <CalendarSearch size={14} /> Check
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEdit(v)}
                          title="Edit"
                        >
                          <Edit2 size={14} />
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          style={{ color: "var(--danger)" }}
                          onClick={() => handleDelete(v.id)}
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
        title={editingId ? "Edit Venue" : "Add New Venue"}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="venue-form" className="btn btn-primary">
              {editingId ? "Save Changes" : "Create Venue"}
            </button>
          </>
        }
      >
        {formError && <div className="alert alert-error">{formError}</div>}
        <form id="venue-form" onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Venue Name</label>
            <input
              className="form-control"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Venue Type</label>
            <select
              className="form-control"
              value={form.venue_type}
              onChange={(e) => setForm({ ...form, venue_type: e.target.value })}
            >
              {VENUE_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Seating Capacity</label>
            <input
              type="number"
              min={1}
              className="form-control"
              required
              value={form.capacity}
              onChange={(e) => setForm({ ...form, capacity: Number(e.target.value) })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Availability Status</label>
            <select
              className="form-control"
              value={form.availability_status}
              onChange={(e) => setForm({ ...form, availability_status: e.target.value })}
            >
              {AVAILABILITY_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Facilities (Comma-separated)</label>
            <input
              className="form-control"
              value={form.facilities}
              onChange={(e) => setForm({ ...form, facilities: e.target.value })}
              placeholder="Wi-Fi, Stage, Projector"
            />
          </div>

          <div className="form-group full">
            <label className="form-label">Address / Location</label>
            <input
              className="form-control"
              required
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
            />
          </div>

          <div className="form-group full">
            <label className="form-label">Description</label>
            <textarea
              className="form-control"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
        </form>
      </Modal>

      <Modal
        open={checkModalOpen}
        onClose={() => setCheckModalOpen(false)}
        title={`Check Availability — ${checkingVenue?.name || ""}`}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setCheckModalOpen(false)}
            >
              Close
            </button>
            <button type="submit" form="check-venue-form" className="btn btn-primary">
              Run Availability Check
            </button>
          </>
        }
      >
        {checkResult && (
          <div className={`alert ${checkResult.is_available ? "alert-success" : "alert-error"}`}>
            {checkResult.is_available
              ? "Venue is available for this date, time slot, and attendee count."
              : checkResult.issues.join(" ")}
          </div>
        )}
        <form id="check-venue-form" onSubmit={runSlotCheck} className="form-grid">
          <div className="form-group">
            <label className="form-label">Date</label>
            <input
              type="date"
              className="form-control"
              required
              value={checkParams.event_date}
              onChange={(e) => setCheckParams({ ...checkParams, event_date: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Expected Attendees</label>
            <input
              type="number"
              min={1}
              className="form-control"
              required
              value={checkParams.expected_attendees}
              onChange={(e) =>
                setCheckParams({ ...checkParams, expected_attendees: Number(e.target.value) })
              }
            />
          </div>
          <div className="form-group">
            <label className="form-label">Start Time</label>
            <input
              type="time"
              className="form-control"
              required
              value={checkParams.start_time}
              onChange={(e) => setCheckParams({ ...checkParams, start_time: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">End Time</label>
            <input
              type="time"
              className="form-control"
              required
              value={checkParams.end_time}
              onChange={(e) => setCheckParams({ ...checkParams, end_time: e.target.value })}
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

