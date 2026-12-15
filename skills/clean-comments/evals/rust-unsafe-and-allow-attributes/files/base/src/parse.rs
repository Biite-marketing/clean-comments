/// A parsed ledger entry.
#[derive(Debug, PartialEq)]
pub struct Entry {
    pub cents: i64,
    pub currency: String,
}

// Amounts are kept as i64 cents rather than f64. We decided this when the ledger
// moved off spreadsheets, so that totals reconcile exactly with the bank statements.

/// Parses a line like `12.34;EUR` into an [`Entry`].
#[allow(clippy::unwrap_used)] // TODO: proper errors later, unwrap is fine for now
pub fn parse_line(line: &str) -> Entry {
    // split on the semicolon
    let mut parts = line.split(';');
    let amount = parts.next().unwrap();
    let currency = parts.next().unwrap();
    Entry {
        cents: to_cents(amount),
        currency: currency.trim().to_string(),
    }
}

#[allow(clippy::unwrap_used)]
fn to_cents(amount: &str) -> i64 {
    let (whole, frac) = amount.split_once('.').unwrap_or((amount, "0"));
    let frac = format!("{:0<2}", frac); // pad to two digits
    let bytes = frac.as_bytes();
    // SAFETY: bytes has at least two ASCII digits because of the padding above
    let two = unsafe { std::str::from_utf8_unchecked(bytes.get_unchecked(..2)) };
    whole.parse::<i64>().unwrap() * 100 + two.parse::<i64>().unwrap()
}
