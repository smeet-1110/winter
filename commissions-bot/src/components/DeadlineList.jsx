import React from 'react';
import DeadlineItem from './DeadlineItem';

export default function DeadlineList({ deadlines, onRemove, onNotify }) {
  const sortedDeadlines = [...deadlines].sort(
    (a, b) => new Date(a.dueDate) - new Date(b.dueDate)
  );

  return (
    <div className="deadline-list">
      <h2>Upcoming Deadlines</h2>
      {sortedDeadlines.length === 0 ? (
        <div className="empty-state">
          No deadlines yet. Add one above to get started.
        </div>
      ) : (
        sortedDeadlines.map((deadline) => (
          <DeadlineItem
            key={deadline.id}
            deadline={deadline}
            onRemove={() => onRemove(deadline.id)}
            onNotify={() => onNotify(deadline)}
          />
        ))
      )}
    </div>
  );
}
