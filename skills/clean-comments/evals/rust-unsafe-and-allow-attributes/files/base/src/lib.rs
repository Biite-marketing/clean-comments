//! Tiny ledger parsing library.
//! Parses `amount;currency` lines such as `12.34;EUR`.

pub mod parse;

pub use parse::{parse_line, Entry};
