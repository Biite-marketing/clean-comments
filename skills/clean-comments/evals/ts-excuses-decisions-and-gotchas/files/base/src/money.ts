// Copyright 2025 Acme Shop B.V. SPDX-License-Identifier: MIT

// Amounts are stored as integer cents everywhere, never as floats. We chose this
// over a decimal library to keep the bundle small, and finance signed off on
// rounding half-up at the line-item level.
export type Cents = number;

// convert euros to cents
export function toCents(euros: number): Cents {
  return Math.round(euros * 100); // multiply by 100
}

/**
 * Formats cents as a euro string, e.g. 1234 -> "€12.34".
 */
export function formatCents(c: Cents): string {
  // TODO: remove once legacyFormat is deleted (it's still used by the invoice PDF)
  return "€" + (c / 100).toFixed(2);
}
