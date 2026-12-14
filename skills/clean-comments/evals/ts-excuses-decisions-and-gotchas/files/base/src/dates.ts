// Safari's Date parser returns Invalid Date for "2024-01-05 10:00" (space separator);
// it only accepts the ISO "T" separator, so we normalize before parsing.
export function parseTimestamp(s: string): Date {
  return new Date(s.replace(" ", "T"));
}
