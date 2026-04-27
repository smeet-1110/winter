import React from 'react';

export default function SlackStatus({ connected }) {
  return (
    <div className={`slack-status ${connected ? 'connected' : 'disconnected'}`}>
      <span className="status-dot" />
      {connected ? 'Slack Connected' : 'Slack Disconnected'}
    </div>
  );
}
