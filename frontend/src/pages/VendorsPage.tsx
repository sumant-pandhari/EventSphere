import React, { useEffect, useState } from "react";
import { Check, Edit2, MessageSquare, Plus, Search, Trash2, UserPlus, X } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { EventItem, Vendor, VendorAssignment } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const VENDOR_CATEGORIES = [
  "Catering",
  "Decoration",
  "Photography",
  "Videography",
  "Sound systems",
  "Lighting",
  "Transportation",
  "Venue",
  "Equipment",
  "Other",
];

const ASSIGNMENT_STATUSES = ["Assigned", "Confirmed", "In Progress", "Completed", "Cancelled"];

const EMPTY_VENDOR = {
  vendor_name: "",
  company_name: "",
  email: "",
  phone: "",
  address: "",
  service_category: "Catering",
  contract_status: "Draft",
  contract_start_date: "",
  contract_end_date: "",
  payment_terms: "Net 30",
  notes: "",
};

export const VendorsPage: React.FC = () => {
  const [tab, setTab] = useState<"directory" | "assignments">("directory");
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [assignments, setAssignments] = useState<VendorAssignment[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY_VENDOR });
  const [formError, setFormError] = useState("");

  const [assignModalOpen, setAssignModalOpen] = useState(false);
  const [assignForm, setAssignForm] = useState({
    vendor_id: "",
    event_id: "",
    service_description: "",
    agreed_amount: 0,
    communication_log: "",
  });

  const [commModalOpen, setCommModalOpen] = useState(false);
  const [activeAssignment, setActiveAssignment] = useState<VendorAssignment | null>(null);
  const [commMessage, setCommMessage] = useState("");
  const [assignStatus, setAssignStatus] = useState("Assigned");

  const loadData = async () => {
    try {
      const [vRes, aRes, eRes] = await Promise.all([
        api.get("/vendors", {
          params: {
            search: search || undefined,
            service_category: categoryFilter || undefined,
            per_page: 50,
          },
        }),
        api.get("/vendors/assignments"),
        api.get("/events", { params: { per_page: 100 } }),
      ]);
      setVendors(vRes.data.vendors || []);
      setAssignments(aRes.data.assignments || []);
      setEvents(eRes.data.events || []);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  useEffect(() => {
    loadData();
  }, [search, categoryFilter]);

  const openCreateVendor = () => {
    setEditingId(null);
    setForm({ ...EMPTY_VENDOR });
    setFormError("");
    setModalOpen(true);
  };

  const openEditVendor = (v: Vendor) => {
    setEditingId(v.id);
    setForm({
      vendor_name: v.vendor_name,
      company_name: v.company_name,
      email: v.email,
      phone: v.phone,
      address: v.address,
      service_category: v.service_category,
      contract_status: v.contract_status || "Draft",
      contract_start_date: v.contract_start_date || "",
      contract_end_date: v.contract_end_date || "",
      payment_terms: v.payment_terms || "",
      notes: v.notes || "",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSaveVendor = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");
    try {
      if (editingId) {
        await api.put(`/vendors/${editingId}`, form);
        setFeedback("Vendor updated.");
      } else {
        await api.post("/vendors", form);
        setFeedback("Vendor onboarded.");
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setFormError(getErrorMessage(err));
    }
  };

  const handleApprove = async (id: number, status: "Approved" | "Rejected") => {
    setError("");
    try {
      await api.post(`/vendors/${id}/approve`, { status });
      setFeedback(`Vendor marked ${status}.`);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Delete this vendor?")) return;
    try {
      await api.delete(`/vendors/${id}`);
      setFeedback("Vendor deleted.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleAssignVendor = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/vendors/assignments", {
        ...assignForm,
        vendor_id: Number(assignForm.vendor_id),
        event_id: Number(assignForm.event_id),
        agreed_amount: Number(assignForm.agreed_amount),
      });
      setAssignModalOpen(false);
      setFeedback("Vendor assigned to event.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleUpdateAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeAssignment) return;
    try {
      await api.put(`/vendors/assignments/${activeAssignment.id}`, {
        assignment_status: assignStatus,
        communication_message: commMessage || undefined,
      });
      setCommModalOpen(false);
      setFeedback("Vendor assignment updated.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Vendors</h1>
          <p className="page-subtitle">
            Onboard service partners, manage contracts &amp; approvals, and coordinate event assignments.
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setAssignForm({
                vendor_id: vendors[0]?.id ? String(vendors[0].id) : "",
                event_id: events[0]?.id ? String(events[0].id) : "",
                service_description: "",
                agreed_amount: 0,
                communication_log: "",
              });
              setAssignModalOpen(true);
            }}
          >
            <UserPlus size={16} /> Assign to Event
          </button>
          <button type="button" className="btn btn-primary" onClick={openCreateVendor}>
            <Plus size={16} /> Add Vendor
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn ${tab === "directory" ? "active" : ""}`}
          onClick={() => setTab("directory")}
        >
          Vendor Directory ({vendors.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === "assignments" ? "active" : ""}`}
          onClick={() => setTab("assignments")}
        >
          Event Assignments ({assignments.length})
        </button>
      </div>

      {tab === "directory" ? (
        <div className="card">
          <div className="card-body" style={{ paddingBottom: 8 }}>
            <div className="toolbar">
              <div className="search-wrap">
                <Search size={16} />
                <input
                  className="form-control"
                  placeholder="Search vendors or companies..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
              <select
                className="form-control"
                style={{ width: 190 }}
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
              >
                <option value="">All Categories</option>
                {VENDOR_CATEGORIES.map((c) => (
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
                  <th>Vendor &amp; Company</th>
                  <th>Category</th>
                  <th>Contact</th>
                  <th>Contract</th>
                  <th>Approval</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {vendors.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="empty-state">
                      No vendors onboarded yet.
                    </td>
                  </tr>
                ) : (
                  vendors.map((v) => (
                    <tr key={v.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{v.company_name}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                          {v.vendor_code} • {v.vendor_name}
                        </div>
                      </td>
                      <td>{v.service_category}</td>
                      <td>
                        <div>{v.email}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{v.phone}</div>
                      </td>
                      <td>
                        <StatusBadge status={v.contract_status} />
                        {v.payment_terms && (
                          <div style={{ fontSize: 11.5, color: "var(--text-muted)", marginTop: 3 }}>
                            {v.payment_terms}
                          </div>
                        )}
                      </td>
                      <td>
                        <StatusBadge status={v.approval_status} />
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <div style={{ display: "inline-flex", gap: 6 }}>
                          {v.approval_status === "Pending" && (
                            <>
                              <button
                                type="button"
                                className="btn btn-success btn-sm"
                                onClick={() => handleApprove(v.id, "Approved")}
                                title="Approve"
                              >
                                <Check size={14} />
                              </button>
                              <button
                                type="button"
                                className="btn btn-danger btn-sm"
                                onClick={() => handleApprove(v.id, "Rejected")}
                                title="Reject"
                              >
                                <X size={14} />
                              </button>
                            </>
                          )}
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => openEditVendor(v)}
                          >
                            <Edit2 size={14} />
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            style={{ color: "var(--danger)" }}
                            onClick={() => handleDelete(v.id)}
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
                  <th>Vendor</th>
                  <th>Event</th>
                  <th>Service Scope</th>
                  <th>Agreed Fee</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {assignments.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="empty-state">
                      No vendor assignments yet.
                    </td>
                  </tr>
                ) : (
                  assignments.map((a) => (
                    <tr key={a.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{a.company_name}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                          {a.service_category}
                        </div>
                      </td>
                      <td>
                        <div>{a.event_name}</div>
                        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                          {a.event_date}
                        </div>
                      </td>
                      <td>{a.service_description || "—"}</td>
                      <td>₹{a.agreed_amount.toLocaleString()}</td>
                      <td>
                        <StatusBadge status={a.assignment_status} />
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => {
                            setActiveAssignment(a);
                            setAssignStatus(a.assignment_status);
                            setCommMessage("");
                            setCommModalOpen(true);
                          }}
                        >
                          <MessageSquare size={14} /> Update / Log
                        </button>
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
        title={editingId ? "Edit Vendor & Contract" : "Onboard New Vendor"}
        size="lg"
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="vendor-form" className="btn btn-primary">
              Save Vendor
            </button>
          </>
        }
      >
        {formError && <div className="alert alert-error">{formError}</div>}
        <form id="vendor-form" onSubmit={handleSaveVendor} className="form-grid">
          <div className="form-group">
            <label className="form-label">Contact / Vendor Name</label>
            <input
              className="form-control"
              required
              value={form.vendor_name}
              onChange={(e) => setForm({ ...form, vendor_name: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Company Name</label>
            <input
              className="form-control"
              required
              value={form.company_name}
              onChange={(e) => setForm({ ...form, company_name: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Email</label>
            <input
              type="email"
              className="form-control"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Phone</label>
            <input
              className="form-control"
              required
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Service Category</label>
            <select
              className="form-control"
              value={form.service_category}
              onChange={(e) => setForm({ ...form, service_category: e.target.value })}
            >
              {VENDOR_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Contract Status</label>
            <select
              className="form-control"
              value={form.contract_status}
              onChange={(e) => setForm({ ...form, contract_status: e.target.value })}
            >
              {["Draft", "Active", "Pending", "Completed", "Terminated"].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Contract Start Date</label>
            <input
              type="date"
              className="form-control"
              value={form.contract_start_date}
              onChange={(e) => setForm({ ...form, contract_start_date: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Contract End Date</label>
            <input
              type="date"
              className="form-control"
              value={form.contract_end_date}
              onChange={(e) => setForm({ ...form, contract_end_date: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Payment Terms</label>
            <input
              className="form-control"
              value={form.payment_terms}
              onChange={(e) => setForm({ ...form, payment_terms: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Address</label>
            <input
              className="form-control"
              required
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
            />
          </div>
        </form>
      </Modal>

      <Modal
        open={assignModalOpen}
        onClose={() => setAssignModalOpen(false)}
        title="Assign Vendor to Event"
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setAssignModalOpen(false)}
            >
              Cancel
            </button>
            <button type="submit" form="assign-vendor-form" className="btn btn-primary">
              Assign Vendor
            </button>
          </>
        }
      >
        <form id="assign-vendor-form" onSubmit={handleAssignVendor} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Vendor</label>
            <select
              className="form-control"
              required
              value={assignForm.vendor_id}
              onChange={(e) => setAssignForm({ ...assignForm, vendor_id: e.target.value })}
            >
              <option value="">Select vendor...</option>
              {vendors
                .filter((v) => v.approval_status !== "Rejected")
                .map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.company_name} ({v.service_category} • {v.approval_status})
                  </option>
                ))}
            </select>
          </div>
          <div className="form-group full">
            <label className="form-label">Event</label>
            <select
              className="form-control"
              required
              value={assignForm.event_id}
              onChange={(e) => setAssignForm({ ...assignForm, event_id: e.target.value })}
            >
              <option value="">Select event...</option>
              {events.map((ev) => (
                <option key={ev.id} value={ev.id}>
                  {ev.name} ({ev.event_date})
                </option>
              ))}
            </select>
          </div>
          <div className="form-group full">
            <label className="form-label">Service Description</label>
            <input
              className="form-control"
              value={assignForm.service_description}
              onChange={(e) =>
                setAssignForm({ ...assignForm, service_description: e.target.value })
              }
              placeholder="e.g. Full-day vegetarian buffet catering"
            />
          </div>
          <div className="form-group full">
            <label className="form-label">Agreed Fee (₹)</label>
            <input
              type="number"
              min={0}
              className="form-control"
              value={assignForm.agreed_amount}
              onChange={(e) =>
                setAssignForm({ ...assignForm, agreed_amount: Number(e.target.value) })
              }
            />
          </div>
        </form>
      </Modal>

      <Modal
        open={commModalOpen}
        onClose={() => setCommModalOpen(false)}
        title={`Vendor Coordination — ${activeAssignment?.company_name || ""}`}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setCommModalOpen(false)}
            >
              Close
            </button>
            <button type="submit" form="comm-form" className="btn btn-primary">
              Update Assignment
            </button>
          </>
        }
      >
        <form id="comm-form" onSubmit={handleUpdateAssignment} style={{ display: "grid", gap: 14 }}>
          <div className="form-group">
            <label className="form-label">Assignment Status</label>
            <select
              className="form-control"
              value={assignStatus}
              onChange={(e) => setAssignStatus(e.target.value)}
            >
              {ASSIGNMENT_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          {activeAssignment?.communication_log && (
            <div className="form-group">
              <label className="form-label">Communication History</label>
              <pre
                style={{
                  margin: 0,
                  padding: 10,
                  background: "var(--bg-page)",
                  border: "1px solid var(--border)",
                  borderRadius: 6,
                  fontFamily: "inherit",
                  whiteSpace: "pre-wrap",
                  fontSize: 12.5,
                }}
              >
                {activeAssignment.communication_log}
              </pre>
            </div>
          )}

          <div className="form-group">
            <label className="form-label">Add Coordination Note</label>
            <textarea
              className="form-control"
              value={commMessage}
              onChange={(e) => setCommMessage(e.target.value)}
              placeholder="Log phone call, delivery confirmation, or setup timing..."
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

