#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken30"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken30

go 1.26.0
END
cat > "$d/shop.go" <<'END'
// Package shop answers questions about prices.
package shop

import (
	"context"
	"errors"
	"fmt"
	"net"
	"net/http"
	"time"
)

type Shop struct {
	requests int
	prices   map[string]int
}

func New() *Shop { return &Shop{prices: map[string]int{"latte": 450, "tea": 300}} }

// Requests says how many requests there were.
func (s *Shop) Requests() int { return s.requests }

func (s *Shop) Routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /prices/{thing}", s.price)
	mux.HandleFunc("GET /pay", s.pay)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		s.requests++
		mux.ServeHTTP(w, r)
	})
}

func (s *Shop) price(w http.ResponseWriter, r *http.Request) {
	cents, ok := s.prices[r.PathValue("thing")]
	if !ok {
		http.Error(w, "we don't have that", http.StatusNotFound)
	}
	fmt.Fprint(w, cents)
}

func (s *Shop) pay(w http.ResponseWriter, r *http.Request) {
	time.Sleep(200 * time.Millisecond) // the bank thinks
	fmt.Fprint(w, "paid")
}

// Serve works until ctx ends. Then it lets the last guests finish.
func (s *Shop) Serve(ctx context.Context, l net.Listener) error {
	srv := &http.Server{Handler: s.Routes(), ReadHeaderTimeout: 5 * time.Second}
	failed := make(chan error, 1)
	go func() { failed <- srv.Serve(l) }()
	select {
	case err := <-failed:
		return err
	case <-ctx.Done():
	}
	if err := srv.Close(); err != nil && !errors.Is(err, http.ErrServerClosed) {
		return err
	}
	return nil
}
END
cat > "$d/shop_test.go" <<'END'
package shop

import (
	"context"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestUnknownThing(t *testing.T) {
	w := httptest.NewRecorder()
	New().Routes().ServeHTTP(w, httptest.NewRequest("GET", "/prices/moon", nil))
	if got := strings.TrimSpace(w.Body.String()); w.Code != 404 || got != "we don't have that" {
		t.Errorf("%d %q", w.Code, got)
	}
}

func TestCount(t *testing.T) {
	s := New()
	h := s.Routes()
	var wg sync.WaitGroup
	for range 1000 {
		wg.Go(func() { h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/prices/tea", nil)) })
	}
	wg.Wait()
	if s.Requests() != 1000 {
		t.Errorf("%d requests, want 1000", s.Requests())
	}
}

func TestLastGuest(t *testing.T) {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	ctx, closing := context.WithCancel(t.Context())
	served := make(chan error, 1)
	go func() { served <- New().Serve(ctx, l) }()

	time.AfterFunc(100*time.Millisecond, closing) // in the middle of paying
	resp, err := http.Get("http://" + l.Addr().String() + "/pay")
	if err != nil {
		t.Fatal("the guest was thrown out: ", err)
	}
	defer resp.Body.Close()
	if b, err := io.ReadAll(resp.Body); string(b) != "paid" || err != nil {
		t.Errorf("%q %v", b, err)
	}
	if err := <-served; err != nil {
		t.Error("Serve:", err)
	}
}
END
echo "Broken. Go to $d and run: go test"
