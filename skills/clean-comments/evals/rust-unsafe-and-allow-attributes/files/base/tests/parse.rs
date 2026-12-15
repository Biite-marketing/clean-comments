use ledger::{parse_line, Entry};

#[test]
fn parses_entries() {
    assert_eq!(parse_line("12.34;EUR"), Entry { cents: 1234, currency: "EUR".into() });
    assert_eq!(parse_line("12.3;EUR"), Entry { cents: 1230, currency: "EUR".into() });
    assert_eq!(parse_line("7; USD"), Entry { cents: 700, currency: "USD".into() });
}
