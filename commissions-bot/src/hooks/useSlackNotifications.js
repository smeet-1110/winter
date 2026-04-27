import { useState, useCallback } from 'react';
import { formatDate, formatCurrency } from '../utils/dateUtils';

const SLACK_WEBHOOK_URL = import.meta.env.VITE_SLACK_WEBHOOK_URL;

export function useSlackNotifications() {
  const [isConnected] = useState(!!SLACK_WEBHOOK_URL);

  const sendSlackNotification = useCallback(async (deadline) => {
    if (!SLACK_WEBHOOK_URL) {
      console.warn('Slack webhook URL not configured');
      return false;
    }

    const message = {
      blocks: [
        {
          type: 'header',
          text: {
            type: 'plain_text',
            text: 'Commission Deadline Reminder',
            emoji: true,
          },
        },
        {
          type: 'section',
          fields: [
            {
              type: 'mrkdwn',
              text: `*Commission:*\n${deadline.title}`,
            },
            {
              type: 'mrkdwn',
              text: `*Due Date:*\n${formatDate(deadline.dueDate)}`,
            },
            {
              type: 'mrkdwn',
              text: `*Amount:*\n${deadline.amount ? formatCurrency(deadline.amount) : 'N/A'}`,
            },
            {
              type: 'mrkdwn',
              text: `*Priority:*\n${deadline.priority.toUpperCase()}`,
            },
          ],
        },
      ],
    };

    try {
      const response = await fetch(SLACK_WEBHOOK_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(message),
      });
      return response.ok;
    } catch (error) {
      console.error('Failed to send Slack notification:', error);
      return false;
    }
  }, []);

  return { sendSlackNotification, isConnected };
}
