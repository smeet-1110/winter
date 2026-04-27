import { useEffect, useRef } from 'react';
import { getDaysUntil } from '../utils/dateUtils';

const REMINDER_DAYS = [7, 3, 1, 0];
const CHECK_INTERVAL = 1000 * 60 * 60; // Check hourly

export function useDeadlineReminders(deadlines, sendNotification) {
  const notifiedRef = useRef(new Set());

  useEffect(() => {
    const checkDeadlines = () => {
      const today = new Date().toDateString();

      deadlines.forEach((deadline) => {
        const daysUntil = getDaysUntil(deadline.dueDate);
        const shouldRemind = REMINDER_DAYS.includes(daysUntil);
        const notificationKey = `${deadline.id}-${daysUntil}-${today}`;

        if (shouldRemind && !notifiedRef.current.has(notificationKey)) {
          notifiedRef.current.add(notificationKey);
          sendNotification({
            ...deadline,
            reminderType: daysUntil === 0 ? 'due-today' : `${daysUntil}-days`,
          });
        }
      });
    };

    checkDeadlines();
    const interval = setInterval(checkDeadlines, CHECK_INTERVAL);

    return () => clearInterval(interval);
  }, [deadlines, sendNotification]);
}
