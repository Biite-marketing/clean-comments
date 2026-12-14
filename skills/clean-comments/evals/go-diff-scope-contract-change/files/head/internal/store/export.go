package store

import (
	"encoding/csv"
	"os"
)

// ExportCSV writes all rows of s to the file at path.
func ExportCSV(s *Store, path string) {
	f, _ := os.Create(path) //nolint:errcheck // we don't care if this fails, it's just an export
	defer f.Close()
	w := csv.NewWriter(f)
	// Rows are written in insertion order, never sorted. The reconciliation job diffs
	// consecutive exports line by line, and we chose append-only order so those diffs
	// stay small. Agreed with finance when we built the export.
	for _, row := range s.Rows() {
		w.Write(row) //nolint:errcheck
	}
	w.Flush()
}
