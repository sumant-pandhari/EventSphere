import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle, PackagePlus, RotateCcw } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { EventItem, Resource } from "../types";
import { StatusBadge } from "../components/StatusBadge";
import { Modal } from "../components/Modal";

export const EventDetailPage: React.FC = () => {
  const { id } = useParams();
  const [event, setEvent] = useState<EventItem | null>(null);
  const [resources, setResources] = useState<Resource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [allocModalOpen, setAllocModalOpen] = useState(false);
  const [selectedResourceId, setSelectedResourceId] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [notes, setNotes] = useState("");
  const [allocError, setAllocError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [evRes, resRes] = await Promise.all([
        api.get(`/events/${id}`),
        api.get("/resources", { params: { per_page: 100 } }),
      ]);
      setEvent(evRes.data.event);
      setResources(resRes.data.resources || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleConfirm = async () => {
    setError("");
    setFeedback("");
    try {
      const res = await api.post(`/events/${id}/confirm`);
      setEvent(res.data.event);
      setFeedback("Event confirmed! All venue and resource checks passed.");
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleAllocate = async (e: React.FormEvent) => {
    e.preventDefault();
    setAllocError("");
    try {
      await api.post("/resources/allocate", {
        event_id: Number(id),
        resource_id: Number(selectedResourceId),
        quantity: Number(quantity),
        notes,
      });
      setAllocModalOpen(false);
      setFeedback("Resource allocated successfully.");
      await load();
    } catch (err) {
      setAllocError(getErrorMessage(err));
    }
  };

  const handleRelease = async (allocationId: number) => {
    setError("");
    setFeedback("");
    try {
      await api.post(`/resources/allocations/${allocationId}/release`);
      setFeedback("Resource released back to inventory.");
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  if (loading) return <div className="card card-body">Loading event details...</div>;
  if (!event) return <div className="alert alert-error">{error || "Event not found."}</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <Link
            to="/events"
            className="btn btn-ghost btn-sm"
            style={{ marginBottom: 8, paddingLeft: 0 }}
          >
            <ArrowLeft size={15} /> Back to Events
          </Link>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <h1 className="page-title">{event.name}</h1>
            <StatusBadge status={event.status} />
          </div>
          <p className="page-subtitle">
            {event.event_code} • {event.category} • {event.event_date} ({event.start_time} –{" "}
            {event.end_time})
          </p>
        </div>

        <div style={{ display: "flex", gap: 10 }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setSelectedResourceId(resources[0]?.id ? String(resources[0].id) : "");
              setQuantity(1);
              setNotes("");
              setAllocError("");
              setAllocModalOpen(true);
            }}
          >
            <PackagePlus size={16} /> Allocate Resource
          </button>
          {event.status === "Draft" && (
            <button type="button" className="btn btn-success" onClick={handleConfirm}>
              <CheckCircle size={16} /> Confirm Event
            </button>
          )}
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Event &amp; Schedule Details</h3>
          </div>
          <div className="card-body" style={{ display: "grid", gap: 10 }}>
            <div>
              <strong>Description:</strong>{" "}
              <span style={{ color: "var(--text-secondary)" }}>
                {event.description || "No description provided."}
              </span>
            </div>
            <div>
              <strong>Expected / Max Capacity:</strong> {event.expected_attendees} /{" "}
              {event.max_capacity} attendees
            </div>
            <div>
              <strong>Allocated Budget:</strong> ₹{event.budget.toLocaleString()}
            </div>
            <div>
              <strong>Organizer:</strong> {event.organizer_name || "Organizer"}
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Assigned Venue</h3>
          </div>
          <div className="card-body" style={{ display: "grid", gap: 10 }}>
            <div>
              <strong>Venue:</strong> {event.venue?.name} ({event.venue?.venue_code})
            </div>
            <div>
              <strong>Type:</strong> {event.venue?.venue_type}
            </div>
            <div>
              <strong>Address:</strong> {event.venue?.address}
            </div>
            <div>
              <strong>Venue Capacity:</strong> {event.venue?.capacity} guests
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Allocated Resources</h3>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Resource</th>
                <th>Category</th>
                <th>Quantity</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {!event.resource_allocations || event.resource_allocations.length === 0 ? (
                <tr>
                  <td colSpan={6} className="empty-state">
                    No resources allocated to this event yet.
                  </td>
                </tr>
              ) : (
                event.resource_allocations.map((alloc) => (
                  <tr key={alloc.id}>
                    <td>{alloc.resource_code}</td>
                    <td style={{ fontWeight: 600 }}>{alloc.resource_name}</td>
                    <td>{alloc.resource_type}</td>
                    <td>{alloc.quantity_allocated}</td>
                    <td>
                      <StatusBadge status={alloc.status} />
                    </td>
                    <td style={{ textAlign: "right" }}>
                      {alloc.status === "Allocated" && (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleRelease(alloc.id)}
                        >
                          <RotateCcw size={13} /> Release
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        open={allocModalOpen}
        onClose={() => setAllocModalOpen(false)}
        title="Allocate Resource to Event"
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setAllocModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="alloc-form" className="btn btn-primary">
              Allocate
            </button>
          </>
        }
      >
        {allocError && <div className="alert alert-error">{allocError}</div>}
        <form id="alloc-form" onSubmit={handleAllocate} style={{ display: "grid", gap: 14 }}>
          <div className="form-group">
            <label className="form-label">Resource</label>
            <select
              className="form-control"
              required
              value={selectedResourceId}
              onChange={(e) => setSelectedResourceId(e.target.value)}
            >
              <option value="">Select resource...</option>
              {resources.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.resource_code} • {r.name} ({r.resource_type} — {r.available_quantity}/
                  {r.total_quantity} available)
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Quantity Required</label>
            <input
              type="number"
              min={1}
              className="form-control"
              required
              value={quantity}
              onChange={(e) => setQuantity(Number(e.target.value))}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Notes (Optional)</label>
            <input
              className="form-control"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Setup zone or handler instructions..."
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

