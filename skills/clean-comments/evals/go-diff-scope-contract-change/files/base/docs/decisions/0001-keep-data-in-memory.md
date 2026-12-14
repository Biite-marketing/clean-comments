# 1. Keep ledger rows in memory

Date: 2025-02-10

## Status

Accepted

## Context

The ledger is rebuilt from the bank feed every night and never exceeds 50k rows.

## Decision

Rows live in memory in `store.Store`; there is no database.

## Consequences

Restarts lose nothing because the nightly rebuild is the source of truth.
