import React, { useState, useEffect } from 'react';
import DeadlineForm from './components/DeadlineForm';
import DeadlineList from './components/DeadlineList';
import SlackStatus from './components/SlackStatus';
import { useSlackNotifications } from './hooks/useSlackNotifications';
import { useDeadlineReminders } from './hooks/useDeadlineReminders';

const STORAGE_KEY = 'commissions-deadlines';

function loadDeadlines() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored ? JSON.parse(stored) : [];
  } catch {
    return [];
  }
}

function saveDeadlines(deadlines) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(deadlines));
}

export default function App() {
  const [deadlines, setDeadlines] = useState(loadDeadlines);
  const [toast, setToast] = useState(null);
  const { sendSlackNotification, isConnected } = useSlackNotifications();

  useEffect(() => {
    saveDeadlines(deadlines);
  }, [deadlines]);

  useDeadlineReminders(deadlines, sendSlackNotification);

  const showToast = (message) => {
    setToast(message);
    setTimeout(() => setToast(null), 3000);
  };

  const addDeadline = (deadline) => {
    const newDeadline = {
      ...deadline,
      id: Date.now(),
      createdAt: new Date().toISOString(),
    };
    setDeadlines((prev) => [...prev, newDeadline]);
    showToast('Deadline added');
  };

  const removeDeadline = (id) => {
    setDeadlines((prev) => prev.filter((d) => d.id !== id));
    showToast('Deadline removed');
  };

  const notifySlack = async (deadline) => {
    const success = await sendSlackNotification(deadline);
    if (success) {
      showToast('Slack notification sent');
    } else {
      showToast('Failed to send notification');
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Commissions Deadline Bot</h1>
        <SlackStatus connected={isConnected} />
      </header>

      <DeadlineForm onSubmit={addDeadline} />
      <DeadlineList
        deadlines={deadlines}
        onRemove={removeDeadline}
        onNotify={notifySlack}
      />

      {toast && <div className="notification-toast">{toast}</div>}
    </div>
  );
}
