package store

import "sync"

// Store wraps the in-memory rows.
type Store struct {
	mu      sync.Mutex
	rows    [][]string
	exports int
}

// Add appends a row.
func (s *Store) Add(row []string) {
	s.mu.Lock() // lock it
	defer s.mu.Unlock()
	s.rows = append(s.rows, row)
}

// Rows returns a copy of all rows.
func (s *Store) Rows() [][]string {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.exports++ // increment the export counter
	out := make([][]string, len(s.rows))
	copy(out, s.rows)
	return out
}
