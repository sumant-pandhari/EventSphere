import React, { useEffect, useState } from "react";
import { Edit2, Plus, RotateCcw, Search, Trash2 } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { Resource, ResourceAllocation } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const RESOURCE_CATEGORIES = [
  "Equipment",
  "Staff",
  "Transportation",
  "Furniture",
  "Security",
  "Technology",
  "Other",
];

const EMPTY_RESOURCE = {
  name: "",
  resource_type: "Equipment",
  total_quantity: 10,
  status: "Available",
  description: "",
};

export const ResourcesPage: React.FC = () => {
  const [tab, setTab] = useState<"inventory" | "allocations">("inventory");
  const [resources, setResources] = useState<Resource[]>([]);
  const [allocations, setAllocations] = useState<ResourceAllocation[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY_RESOURCE });
  const [formError, setFormError] = useState("");

  const loadData = async () => {
    setLoading(true);
    try {
      const [resList, allocList] = await Promise.all([
        api.get("/resources", {
          params: {
            search: search || undefined,
            resource_type: categoryFilter || undefined,
            per_page: 50,
          },
        }),
        api.get("/resources/allocations"),
      ]);
      setResources(resList.data.resources || []);
      setAllocations(allocList.data.allocations || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, categoryFilter]);

  const openCreate = () => {
    setEditingId(null);
    setForm({ ...EMPTY_RESOURCE });
    setFormError("");
    setModalOpen(true);
  };

  const openEdit = (r: Resource) => {
    setEditingId(r.id);
    setForm({
      name: r.name,
      resource_type: r.resource_type,
      total_quantity: r.total_quantity,
      status: r.status,
      description: r.description || "",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");
    try {
      const payload = { ...form, total_quantity: Number(form.total_quantity) };
      if (editingId) {
        await api.put(`/resources/${editingId}`, payload);
        setFeedback("Resource updated.");
      } else {
        await api.post("/resources", payload);
        setFeedback("Resource added.");
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setFormError(getErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Delete this resource?")) return;
    setError("");
    try {
      await api.delete(`/resources/${id}`);
      setFeedback("Resource deleted.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleRelease = async (allocationId: number) => {
    setError("");
    try {
      await api.post(`/resources/allocations/${allocationId}/release`);
      setFeedback("Resource allocation released.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Resources</h1>
          <p className="page-subtitle">
            Track equipment, staff, transportation inventory and event allocations.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Add Resource
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn ${tab === "inventory" ? "active" : ""}`}
          onClick={() => setTab("inventory")}
        >
          Resource Inventory ({resources.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === "allocations" ? "active" : ""}`}
          onClick={() => setTab("allocations")}
        >
          Allocations ({allocations.length})
        </button>
      </div>

      {tab === "inventory" ? (
        <div className="card">
          <div className="card-body" style={{ paddingBottom: 8 }}>
            <div className="toolbar">
              <div className="search-wrap">
                <Search size={16} />
                <input
                  className="form-control"
                  placeholder="Search resources..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
              <select
                className="form-control"
                style={{ width: 180 }}
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
              >
                <option value="">All Categories</option>
                {RESOURCE_CATEGORIES.map((c) => (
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
                  <th>Code</th>
                  <th>Resource</th>
                  <th>Category</th>
                  <th>Total</th>
                  <th>Available</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan={7} className="empty-state">
                      Loading resources...
                    </td>
                  </tr>
                ) : resources.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="empty-state">
                      No resources found.
                    </td>
                  </tr>
                ) : (
                  resources.map((r) => (
                    <tr key={r.id}>
                      <td>{r.resource_code}</td>
                      <td>
                        <div style={{ fontWeight: 600 }}>{r.name}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                          {r.description}
                        </div>
                      </td>
                      <td>{r.resource_type}</td>
                      <td>{r.total_quantity}</td>
                      <td>
                        <strong>{r.available_quantity}</strong>
                      </td>
                      <td>
                        <StatusBadge status={r.status} />
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <div style={{ display: "inline-flex", gap: 6 }}>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => openEdit(r)}
                          >
                            <Edit2 size={14} />
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            style={{ color: "var(--danger)" }}
                            onClick={() => handleDelete(r.id)}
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
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Resource</th>
                  <th>Event</th>
                  <th>Schedule</th>
                  <th>Allocated Qty</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {allocations.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="empty-state">
                      No resource allocations recorded yet.
                    </td>
                  </tr>
                ) : (
                  allocations.map((a) => (
                    <tr key={a.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{a.resource_name}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                          {a.resource_code} • {a.resource_type}
                        </div>
                      </td>
                      <td>{a.event_name}</td>
                      <td>
                        {a.event_date} ({a.start_time} – {a.end_time})
                      </td>
                      <td>{a.quantity_allocated}</td>
                      <td>
                        <StatusBadge status={a.status} />
                      </td>
                      <td style={{ textAlign: "right" }}>
                        {a.status === "Allocated" && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleRelease(a.id)}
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
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingId ? "Edit Resource" : "Add Resource"}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="resource-form" className="btn btn-primary">
              {editingId ? "Save Changes" : "Add Resource"}
            </button>
          </>
        }
      >
        {formError && <div className="alert alert-error">{formError}</div>}
        <form id="resource-form" onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Resource Name</label>
            <input
              className="form-control"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Category</label>
            <select
              className="form-control"
              value={form.resource_type}
              onChange={(e) => setForm({ ...form, resource_type: e.target.value })}
            >
              {RESOURCE_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Total Quantity</label>
            <input
              type="number"
              min={0}
              className="form-control"
              required
              value={form.total_quantity}
              onChange={(e) => setForm({ ...form, total_quantity: Number(e.target.value) })}
            />
          </div>

          <div className="form-group full">
            <label className="form-label">Status</label>
            <select
              className="form-control"
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              <option value="Available">Available</option>
              <option value="Maintenance">Maintenance</option>
            </select>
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
    </div>
  );
};

