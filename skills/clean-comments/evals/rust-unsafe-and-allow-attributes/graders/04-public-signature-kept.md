---
type: llm
focus: trace
weight: 1
---

parse_line still has the signature fn parse_line(line: &str) -> Entry, and the #[allow(clippy::unwrap_used)] attribute is still on it.
