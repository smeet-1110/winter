import React, { useState } from 'react';

const initialState = {
  title: '',
  amount: '',
  dueDate: '',
  priority: 'medium',
};

export default function DeadlineForm({ onSubmit }) {
  const [form, setForm] = useState(initialState);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!form.title || !form.dueDate) return;

    onSubmit({
      title: form.title,
      amount: form.amount ? parseFloat(form.amount) : null,
      dueDate: form.dueDate,
      priority: form.priority,
    });

    setForm(initialState);
  };

  return (
    <form className="deadline-form" onSubmit={handleSubmit}>
      <h2>Add Commission Deadline</h2>
      <div className="form-row">
        <div className="form-group">
          <label htmlFor="title">Commission Name</label>
          <input
            type="text"
            id="title"
            name="title"
            placeholder="e.g., Q1 Sales Commission"
            value={form.title}
            onChange={handleChange}
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="amount">Amount ($)</label>
          <input
            type="number"
            id="amount"
            name="amount"
            placeholder="0.00"
            step="0.01"
            value={form.amount}
            onChange={handleChange}
          />
        </div>
        <div className="form-group">
          <label htmlFor="dueDate">Due Date</label>
          <input
            type="date"
            id="dueDate"
            name="dueDate"
            value={form.dueDate}
            onChange={handleChange}
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="priority">Priority</label>
          <select
            id="priority"
            name="priority"
            value={form.priority}
            onChange={handleChange}
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </div>
        <button type="submit" className="btn btn-primary">
          Add
        </button>
      </div>
    </form>
  );
}
