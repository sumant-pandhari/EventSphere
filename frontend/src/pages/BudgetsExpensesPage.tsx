import React, { useEffect, useState } from "react";
import { Edit2, Plus, Trash2 } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { BudgetItem, EventItem, ExpenseItem } from "../types";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

const EXPENSE_CATEGORIES = [
  "Venue",
  "Catering",
  "Staffing",
  "Marketing",
  "Logistics",
  "Equipment",
  "Transportation",
  "Other",
];

export const BudgetsExpensesPage: React.FC = () => {
  const [budgets, setBudgets] = useState<BudgetItem[]>([]);
  const [summary, setSummary] = useState({
    total_budget: 0,
    total_expenses: 0,
    remaining_balance: 0,
    utilization_percentage: 0,
  });
  const [expenses, setExpenses] = useState<ExpenseItem[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [eventFilter, setEventFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [expenseModal, setExpenseModal] = useState(false);
  const [editingExpenseId, setEditingExpenseId] = useState<number | null>(null);
  const [expForm, setExpForm] = useState({
    event_id: "",
    title: "",
    category: "Venue",
    amount: 0,
    expense_date: new Date().toISOString().slice(0, 10),
    description: "",
  });

  const [budgetModal, setBudgetModal] = useState(false);
  const [editingBudget, setEditingBudget] = useState<BudgetItem | null>(null);
  const [newBudgetAmount, setNewBudgetAmount] = useState(0);

  const loadData = async () => {
    try {
      const [bRes, eRes, evRes] = await Promise.all([
        api.get("/budgets"),
        api.get("/expenses", {
          params: {
            event_id: eventFilter || undefined,
            category: categoryFilter || undefined,
            per_page: 100,
          },
        }),
        api.get("/events", { params: { per_page: 100 } }),
      ]);
      setBudgets(bRes.data.budgets || []);
      setSummary(bRes.data.summary);
      setExpenses(eRes.data.expenses || []);
      setEvents(evRes.data.events || []);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  useEffect(() => {
    loadData();
  }, [eventFilter, categoryFilter]);

  const openAddExpense = () => {
    setEditingExpenseId(null);
    setExpForm({
      event_id: events[0]?.id ? String(events[0].id) : "",
      title: "",
      category: "Catering",
      amount: 0,
      expense_date: new Date().toISOString().slice(0, 10),
      description: "",
    });
    setExpenseModal(true);
  };

  const openEditExpense = (exp: ExpenseItem) => {
    setEditingExpenseId(exp.id);
    setExpForm({
      event_id: String(exp.event_id),
      title: exp.title,
      category: exp.category,
      amount: exp.amount,
      expense_date: exp.expense_date,
      description: exp.description || "",
    });
    setExpenseModal(true);
  };

  const handleSaveExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const payload = {
        ...expForm,
        event_id: Number(expForm.event_id),
        amount: Number(expForm.amount),
      };
      if (editingExpenseId) {
        await api.put(`/expenses/${editingExpenseId}`, payload);
        setFeedback("Expense updated.");
      } else {
        await api.post("/expenses", payload);
        setFeedback("Expense submitted for approval.");
      }
      setExpenseModal(false);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDeleteExpense = async (id: number) => {
    if (!window.confirm("Delete this expense record?")) return;
    try {
      await api.delete(`/expenses/${id}`);
      setFeedback("Expense deleted.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleSaveBudget = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingBudget) return;
    try {
      await api.put(`/budgets/${editingBudget.event_id}`, {
        total_allocated_budget: Number(newBudgetAmount),
      });
      setBudgetModal(false);
      setFeedback("Event budget updated.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Budgets &amp; Expenses</h1>
          <p className="page-subtitle">
            Monitor event-wise allocated budgets, approved expenses, remaining balances, and utilization.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openAddExpense}>
          <Plus size={16} /> Record Expense
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total Allocated Budget</div>
          <div className="kpi-value">₹{summary.total_budget.toLocaleString()}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Approved Expenses</div>
          <div className="kpi-value">₹{summary.total_expenses.toLocaleString()}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Remaining Balance</div>
          <div className="kpi-value" style={{ color: "var(--success)" }}>
            ₹{summary.remaining_balance.toLocaleString()}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Overall Utilization</div>
          <div className="kpi-value" style={{ color: "var(--accent)" }}>
            {summary.utilization_percentage}%
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <h3 className="card-title">Event-wise Budget Summary</h3>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Event</th>
                <th>Allocated Budget</th>
                <th>Approved Expenses</th>
                <th>Pending</th>
                <th>Remaining</th>
                <th>Utilization</th>
                <th style={{ textAlign: "right" }}>Edit Budget</th>
              </tr>
            </thead>
            <tbody>
              {budgets.map((b) => (
                <tr key={b.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{b.event_name}</div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                      {b.event_code} • {b.event_date}
                    </div>
                  </td>
                  <td>₹{b.total_allocated_budget.toLocaleString()}</td>
                  <td>₹{b.total_expenses.toLocaleString()}</td>
                  <td style={{ color: "var(--warning)" }}>₹{b.pending_expenses.toLocaleString()}</td>
                  <td
                    style={{
                      fontWeight: 600,
                      color: b.remaining_balance < 0 ? "var(--danger)" : "var(--success)",
                    }}
                  >
                    ₹{b.remaining_balance.toLocaleString()}
                  </td>
                  <td style={{ minWidth: 140 }}>
                    <div style={{ fontSize: 12, marginBottom: 4 }}>{b.utilization_percentage}%</div>
                    <div className="progress-track">
                      <div
                        className="progress-fill"
                        style={{
                          width: `${Math.min(100, b.utilization_percentage)}%`,
                          background:
                            b.utilization_percentage > 90 ? "var(--danger)" : "var(--accent)",
                        }}
                      />
                    </div>
                  </td>
                  <td style={{ textAlign: "right" }}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => {
                        setEditingBudget(b);
                        setNewBudgetAmount(b.total_allocated_budget);
                        setBudgetModal(true);
                      }}
                    >
                      <Edit2 size={13} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Expense Ledger</h3>
          <div style={{ display: "flex", gap: 10 }}>
            <select
              className="form-control"
              style={{ width: 200 }}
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
              {EXPENSE_CATEGORIES.map((c) => (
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
                <th>Expense</th>
                <th>Event</th>
                <th>Category</th>
                <th>Date</th>
                <th>Amount</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {expenses.length === 0 ? (
                <tr>
                  <td colSpan={8} className="empty-state">
                    No expenses recorded.
                  </td>
                </tr>
              ) : (
                expenses.map((exp) => (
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
                    <td>{exp.expense_date}</td>
                    <td style={{ fontWeight: 600 }}>₹{exp.amount.toLocaleString()}</td>
                    <td>
                      <StatusBadge status={exp.status} />
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: 6 }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEditExpense(exp)}
                        >
                          <Edit2 size={13} />
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          style={{ color: "var(--danger)" }}
                          onClick={() => handleDeleteExpense(exp.id)}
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
        open={expenseModal}
        onClose={() => setExpenseModal(false)}
        title={editingExpenseId ? "Edit Expense" : "Record New Expense"}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setExpenseModal(false)}
            >
              Cancel
            </button>
            <button type="submit" form="expense-form" className="btn btn-primary">
              Save Expense
            </button>
          </>
        }
      >
        <form id="expense-form" onSubmit={handleSaveExpense} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Expense Title</label>
            <input
              className="form-control"
              required
              value={expForm.title}
              onChange={(e) => setExpForm({ ...expForm, title: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Event</label>
            <select
              className="form-control"
              required
              value={expForm.event_id}
              onChange={(e) => setExpForm({ ...expForm, event_id: e.target.value })}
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
            <label className="form-label">Category</label>
            <select
              className="form-control"
              value={expForm.category}
              onChange={(e) => setExpForm({ ...expForm, category: e.target.value })}
            >
              {EXPENSE_CATEGORIES.map((c) => (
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
              step="0.01"
              className="form-control"
              required
              value={expForm.amount}
              onChange={(e) => setExpForm({ ...expForm, amount: Number(e.target.value) })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Expense Date</label>
            <input
              type="date"
              className="form-control"
              required
              value={expForm.expense_date}
              onChange={(e) => setExpForm({ ...expForm, expense_date: e.target.value })}
            />
          </div>
          <div className="form-group full">
            <label className="form-label">Description</label>
            <textarea
              className="form-control"
              value={expForm.description}
              onChange={(e) => setExpForm({ ...expForm, description: e.target.value })}
            />
          </div>
        </form>
      </Modal>

      <Modal
        open={budgetModal}
        onClose={() => setBudgetModal(false)}
        title={`Update Budget — ${editingBudget?.event_name || ""}`}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setBudgetModal(false)}
            >
              Cancel
            </button>
            <button type="submit" form="budget-form" className="btn btn-primary">
              Update Budget
            </button>
          </>
        }
      >
        <form id="budget-form" onSubmit={handleSaveBudget}>
          <div className="form-group">
            <label className="form-label">Total Allocated Budget (₹)</label>
            <input
              type="number"
              min={0}
              step="0.01"
              className="form-control"
              required
              value={newBudgetAmount}
              onChange={(e) => setNewBudgetAmount(Number(e.target.value))}
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};

