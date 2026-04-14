export function formatIsk(value: string | number): string {
  const numericValue = typeof value === 'number' ? value : Number(value);

  if (Number.isNaN(numericValue)) {
    return 'N/A';
  }

  return `${new Intl.NumberFormat('en-US', {
    maximumFractionDigits: numericValue >= 100 ? 0 : 2,
    minimumFractionDigits: numericValue < 100 ? 2 : 0,
  }).format(numericValue)} ISK`;
}

export function formatCompactIsk(value: string | number): string {
  const numericValue = typeof value === 'number' ? value : Number(value);

  if (Number.isNaN(numericValue)) {
    return 'N/A';
  }

  return `${new Intl.NumberFormat('en-US', {
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(numericValue)} ISK`;
}

export function formatPercent(value: string | number, digits = 2): string {
  const numericValue = typeof value === 'number' ? value : Number(value);

  if (Number.isNaN(numericValue)) {
    return 'N/A';
  }

  const formatted = numericValue.toLocaleString('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
  const prefix = numericValue > 0 ? '+' : '';

  return `${prefix}${formatted}%`;
}

export function formatVolume(value: number): string {
  return value.toLocaleString('en-US');
}

export function formatTimestamp(value: string): string {
  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value));
}
