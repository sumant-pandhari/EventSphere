import React, { useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { ApprovalRecord, ExpenseItem } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

export const ApprovalsPage: React.FC = () => {
  const [pending, setPending] = useState<ExpenseItem[]>([]);
  const [history, setHistory] = useState<ApprovalRecord[]>([]);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [decisionModal, setDecisionModal] = useState<{
    expense: ExpenseItem;
    action: "approve" | "reject";
  } | null>(null);
  const [comments, setComments] = useState("");

  const loadData = async () => {
    try {
      const res = await api.get("/approvals");
      setPending(res.data.pending || []);
      setHistory(res.data.history || []);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const submitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!decisionModal) return;
    setError("");
    try {
      await api.post(`/expenses/${decisionModal.expense.id}/${decisionModal.action}`, {
        comments,
      });
      setFeedback(
        `Expense ${decisionModal.expense.expense_code} ${
          decisionModal.action === "approve" ? "approved" : "rejected"
        }. Notification dispatched.`
      );
      setDecisionModal(null);
      setComments("");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Approvals</h1>
          <p className="page-subtitle">
            Review pending expense requests, record approval decisions, and audit decision history.
          </p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <h3 className="card-title">Pending Expense Requests ({pending.length})</h3>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Expense</th>
                <th>Event</th>
                <th>Category</th>
                <th>Amount</th>
                <th>Date</th>
                <th style={{ textAlign: "right" }}>Decision</th>
              </tr>
            </thead>
            <tbody>
              {pending.length === 0 ? (
                <tr>
                  <td colSpan={7} className="empty-state">
                    All pending expense requests have been reviewed.
                  </td>
                </tr>
              ) : (
                pending.map((exp) => (
                  <tr key={exp.id}>
                    <td>{exp.expense_code}</td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{exp.title}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {exp.description}
                      </div>
                    </td>
                    <td>{exp.event_name}</td>
                    <td>{exp.category}</td>
                    <td style={{ fontWeight: 600 }}>₹{exp.amount.toLocaleString()}</td>
                    <td>{exp.expense_date}</td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: 6 }}>
                        <button
                          type="button"
                          className="btn btn-success btn-sm"
                          onClick={() => {
                            setComments("");
                            setDecisionModal({ expense: exp, action: "approve" });
                          }}
                        >
                          <Check size={14} /> Approve
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => {
                            setComments("");
                            setDecisionModal({ expense: exp, action: "reject" });
                          }}
                        >
                          <X size={14} /> Reject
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

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Approval History</h3>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Expense</th>
                <th>Event</th>
                <th>Amount</th>
                <th>Decision</th>
                <th>Comments</th>
                <th>Reviewed By</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {history.length === 0 ? (
                <tr>
                  <td colSpan={7} className="empty-state">
                    No approval decisions recorded yet.
                  </td>
                </tr>
              ) : (
                history.map((h) => (
                  <tr key={h.id}>
                    <td>
                      <strong>{h.expense_code}</strong> — {h.expense_title}
                    </td>
                    <td>{h.event_name}</td>
                    <td>₹{h.amount.toLocaleString()}</td>
                    <td>
                      <StatusBadge status={h.decision} />
                    </td>
                    <td>{h.comments || "—"}</td>
                    <td>{h.decider_name}</td>
                    <td style={{ fontSize: 12, color: "var(--text-muted)" }}>
                      {h.decided_at ? new Date(h.decided_at).toLocaleString() : "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        open={!!decisionModal}
        onClose={() => setDecisionModal(null)}
        title={
          decisionModal?.action === "approve"
            ? `Approve Expense ${decisionModal.expense.expense_code}`
            : `Reject Expense ${decisionModal?.expense.expense_code || ""}`
        }
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setDecisionModal(null)}
            >
              Cancel
            </button>
            <button
              type="submit"
              form="decision-form"
              className={`btn ${
                decisionModal?.action === "approve" ? "btn-success" : "btn-danger"
              }`}
            >
              Confirm {decisionModal?.action === "approve" ? "Approval" : "Rejection"}
            </button>
          </>
        }
      >
        <form id="decision-form" onSubmit={submitDecision} style={{ display: "grid", gap: 12 }}>
          <div style={{ fontSize: 13.5 }}>
            <strong>{decisionModal?.expense.title}</strong> — ₹
            {decisionModal?.expense.amount.toLocaleString()}
          </div>
          <div className="form-group">
            <label className="form-label">Decision Comments</label>
            <textarea
              className="form-control"
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              placeholder="Add rationale or finance reference..."
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

