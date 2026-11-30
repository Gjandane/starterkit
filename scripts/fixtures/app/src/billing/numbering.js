// Invoice numbers: INV- and a four-digit sequence.
export function formatNumber(sequence) {
  return `INV-${String(sequence).padStart(4, '0')}`;
}
