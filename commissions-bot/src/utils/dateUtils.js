import { format, differenceInDays, parseISO } from 'date-fns';

export function formatDate(dateString) {
  return format(parseISO(dateString), 'MMM d, yyyy');
}

export function getDaysUntil(dateString) {
  const target = parseISO(dateString);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return differenceInDays(target, today);
}

export function formatCurrency(amount) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(amount);
}

export function isOverdue(dateString) {
  return getDaysUntil(dateString) < 0;
}

export function isDueSoon(dateString, days = 3) {
  const daysUntil = getDaysUntil(dateString);
  return daysUntil >= 0 && daysUntil <= days;
}
