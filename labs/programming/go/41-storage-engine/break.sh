#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken41"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken41

go 1.26.0
END
cat > "$d/journal.go" <<'END'
// Package journal keeps the entries of a till in a file.
// A record is: checksum 4 bytes, length 4 bytes, text.
package journal

import (
	"encoding/binary"
	"errors"
	"hash/crc32"
	"io"
	"os"
)

var errBroken = errors.New("journal: broken record")

type Journal struct {
	f   *os.File
	end int64
}

// Open reads all entries. A broken end is what a power cut leaves behind.
func Open(path string) (*Journal, []string, error) {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_RDWR, 0o644)
	if err != nil {
		return nil, nil, err
	}
	j := &Journal{f: f}
	var entries []string
	for {
		text, err := readRecord(f)
		if err == io.EOF {
			break
		}
		if err != nil {
			f.Close()
			return nil, nil, err
		}
		entries = append(entries, text)
	}
	j.end, err = f.Seek(0, io.SeekEnd)
	return j, entries, err
}

func readRecord(r io.Reader) (string, error) {
	head := make([]byte, 8)
	if _, err := io.ReadFull(r, head); err == io.ErrUnexpectedEOF {
		return "", errBroken
	} else if err != nil {
		return "", err
	}
	n := binary.BigEndian.Uint32(head[4:])
	if n > 1<<20 {
		return "", errBroken
	}
	text := make([]byte, n)
	if _, err := io.ReadFull(r, text); err == io.EOF || err == io.ErrUnexpectedEOF {
		return "", errBroken
	} else if err != nil {
		return "", err
	}
	return string(text), nil
}

// Append stores one entry. When it returns nil, the entry is safe.
func (j *Journal) Append(text string) error {
	b := make([]byte, 8, 8+len(text))
	binary.BigEndian.PutUint32(b[4:], uint32(len(text)))
	b = append(b, text...)
	binary.BigEndian.PutUint32(b, crc32.ChecksumIEEE(b[4:]))
	if _, err := j.f.WriteAt(b, j.end); err != nil {
		return err
	}
	j.end += int64(len(b))
	return nil
}

func (j *Journal) Close() error { return j.f.Close() }
END
cat > "$d/journal_test.go" <<'END'
package journal

import (
	"os"
	"path/filepath"
	"slices"
	"testing"
)

func write(t *testing.T, entries ...string) string {
	path := filepath.Join(t.TempDir(), "journal")
	j, _, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	for _, e := range entries {
		if err := j.Append(e); err != nil {
			t.Fatal(err)
		}
	}
	j.Close()
	return path
}

func expect(t *testing.T, path string, want ...string) *Journal {
	t.Helper()
	j, got, err := Open(path)
	if err != nil {
		t.Fatalf("does not open: %v", err)
	}
	t.Cleanup(func() { j.Close() })
	if !slices.Equal(got, want) {
		t.Errorf("got %q, want %q", got, want)
	}
	return j
}

func TestNormal(t *testing.T) {
	expect(t, write(t, "latte 450", "cake 390"), "latte 450", "cake 390")
}

func TestTuesday(t *testing.T) {
	path := write(t, "latte 450", "cake 390")
	info, _ := os.Stat(path)
	os.Truncate(path, info.Size()-3) // the power cut
	expect(t, path, "latte 450")
}

func TestThursday(t *testing.T) {
	path := write(t, "latte 450", "cake 390")
	info, _ := os.Stat(path)
	os.Truncate(path, info.Size()-3)
	j, _, err := Open(path)
	if err != nil {
		t.Fatalf("does not open: %v", err)
	}
	if err := j.Append("tea 300"); err != nil {
		t.Fatal(err)
	}
	j.Close()
	expect(t, path, "latte 450", "tea 300")
}

func TestWrongDigit(t *testing.T) {
	path := write(t, "latte 450", "cake 390")
	b, _ := os.ReadFile(path)
	b[len(b)-3] = '9' // 390 becomes 990
	os.WriteFile(path, b, 0o644)
	expect(t, path, "latte 450")
}
END
echo "Broken. Go to $d and run: go test"
