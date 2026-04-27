import React from 'react';
import { formatDate, getDaysUntil, formatCurrency } from '../utils/dateUtils';

export default function DeadlineItem({ deadline, onRemove, onNotify }) {
  const daysUntil = getDaysUntil(deadline.dueDate);

  const getDateClass = () => {
    if (daysUntil < 0) return 'overdue';
    if (daysUntil <= 3) return 'soon';
    return '';
  };

  const getDateLabel = () => {
    if (daysUntil < 0) return `${Math.abs(daysUntil)} days overdue`;
    if (daysUntil === 0) return 'Due today';
    if (daysUntil === 1) return 'Due tomorrow';
    return `${daysUntil} days left`;
  };

  return (
    <div className="deadline-item">
      <div className="deadline-info">
        <h3>{deadline.title}</h3>
        {deadline.amount && <p>{formatCurrency(deadline.amount)}</p>}
      </div>
      <div className={`deadline-date ${getDateClass()}`}>
        <div>{formatDate(deadline.dueDate)}</div>
        <div style={{ fontSize: '12px' }}>{getDateLabel()}</div>
      </div>
      <span className={`priority ${deadline.priority}`}>
        {deadline.priority}
      </span>
      <div className="deadline-actions">
        <button className="btn btn-slack" onClick={onNotify}>
          Notify
        </button>
        <button className="btn btn-danger" onClick={onRemove}>
          Remove
        </button>
      </div>
    </div>
  );
}
