#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken40"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken40

go 1.26.0
END
cat > "$d/till.go" <<'END'
// Package till exchanges messages with the tills.
// A message is 4 bytes length, highest byte first, then the text.
package till

import (
	"encoding/binary"
	"errors"
	"io"
	"net"
	"time"
)

// MaxSize is the longest message a till ever sends.
const MaxSize = 64 << 10

var ErrTooLarge = errors.New("till: message too large")

// Patience is how long a till may say nothing.
var Patience = 200 * time.Millisecond

// ReadMessage returns the next message, io.EOF at a clean end.
func ReadMessage(r io.Reader) (string, error) {
	head := make([]byte, 4)
	if _, err := r.Read(head); err != nil {
		return "", err
	}
	text := make([]byte, binary.BigEndian.Uint32(head))
	if _, err := r.Read(text); err != nil {
		return "", err
	}
	return string(text), nil
}

func WriteMessage(w io.Writer, s string) error {
	b := binary.BigEndian.AppendUint32(nil, uint32(len(s)))
	_, err := w.Write(append(b, s...))
	return err
}

// Serve talks to one till: each message is answered by handle.
func Serve(c net.Conn, handle func(string) string) error {
	defer c.Close()
	for {
		m, err := ReadMessage(c)
		if err == io.EOF {
			return nil
		}
		if err != nil {
			return err
		}
		if err := WriteMessage(c, handle(m)); err != nil {
			return err
		}
	}
}
END
cat > "$d/till_test.go" <<'END'
package till

import (
	"errors"
	"io"
	"net"
	"os"
	"strings"
	"testing"
	"testing/iotest"
	"time"
)

func TestShop(t *testing.T) {
	a, b := net.Pipe()
	done := make(chan error, 1)
	go func() { done <- Serve(b, strings.ToUpper) }()
	go WriteMessage(a, "cake")
	if got, err := ReadMessage(io.MultiReader(io.LimitReader(a, 8))); got != "CAKE" {
		t.Errorf("got %q, %v", got, err)
	}
	a.Close()
	if err := <-done; err != nil {
		t.Error(err)
	}
}

func TestHarbour(t *testing.T) {
	r := iotest.OneByteReader(strings.NewReader("\x00\x00\x00\x05latte\x00\x00\x00\x04cake"))
	for _, want := range []string{"latte", "cake"} {
		if got, err := ReadMessage(r); got != want || err != nil {
			t.Fatalf("got %q, %v, want %q", got, err, want)
		}
	}
	if _, err := ReadMessage(r); err != io.EOF {
		t.Errorf("at the end: %v, want EOF", err)
	}
}

func TestLineBreaks(t *testing.T) {
	for _, in := range []string{"\x00\x00\x00\x05", "\x00\x00\x00\x05lat", "\x00\x00"} {
		if _, err := ReadMessage(strings.NewReader(in)); !errors.Is(err, io.ErrUnexpectedEOF) {
			t.Errorf("%q: got %v, want unexpected EOF", in, err)
		}
	}
}

func TestBrowser(t *testing.T) {
	if _, err := ReadMessage(strings.NewReader("GET / HTTP/1.1\r\n\r\n")); !errors.Is(err, ErrTooLarge) {
		t.Errorf("got %v, want ErrTooLarge", err)
	}
}

func TestSilentTill(t *testing.T) {
	a, b := net.Pipe()
	defer a.Close()
	done := make(chan error, 1)
	go func() { done <- Serve(b, strings.ToUpper) }()
	select {
	case err := <-done:
		if !errors.Is(err, os.ErrDeadlineExceeded) {
			t.Errorf("got %v, want deadline exceeded", err)
		}
	case <-time.After(2 * time.Second):
		t.Error("a silent till is still connected after 2 seconds")
	}
}
END
echo "Broken. Go to $d and run: go test"
