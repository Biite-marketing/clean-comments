// User ids are random UUIDv4 strings, not sequential integers. We chose this so ids
// can be minted offline by the mobile app before sync, and so ids leak no signup counts.
export function isUserId(s) {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(s);
}
