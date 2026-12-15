// Stripe's API returns amounts in the smallest currency unit, so 1000 means EUR 10.00
// for EUR but 1000 yen for JPY (a zero-decimal currency). Do not divide JPY by 100.
export function fromStripe(amount, currency) {
  return currency === "jpy" ? amount : amount / 100;
}
