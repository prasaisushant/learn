#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken33"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken33

go 1.26.0
END
cat > "$d/shop.go" <<'END'
// Package shop has guests and orders, and measures both.
package shop

import (
	"fmt"
	"net/http"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promauto"
)

func Handler(reg prometheus.Registerer) http.Handler {
	f := promauto.With(reg)
	guests := f.NewGauge(prometheus.GaugeOpts{
		Name: "shop_guests", Help: "Guests in the shop right now.",
	})
	duration := f.NewHistogramVec(prometheus.HistogramOpts{
		Name: "shop_request_duration_seconds", Help: "Duration of requests.",
		Buckets: []float64{0.01, 0.1, 1},
	}, []string{"path"})

	mux := http.NewServeMux()
	mux.HandleFunc("GET /orders/{id}", func(w http.ResponseWriter, r *http.Request) {
		guests.Inc()
		if r.PathValue("id") == "0" {
			http.Error(w, "no such order", http.StatusNotFound)
			return
		}
		time.Sleep(2 * time.Millisecond)
		fmt.Fprintln(w, "order", r.PathValue("id"))
		guests.Dec()
	})
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		mux.ServeHTTP(w, r)
		took := time.Since(start)
		duration.WithLabelValues(r.URL.Path).Observe(float64(took) / float64(time.Millisecond))
	})
}
END
cat > "$d/shop_test.go" <<'END'
package shop

import (
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promhttp"
	"github.com/prometheus/client_golang/prometheus/testutil"
)

func visit(t *testing.T) (*prometheus.Registry, string) {
	t.Helper()
	reg := prometheus.NewRegistry()
	h := Handler(reg)
	for i := range 50 {
		h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", fmt.Sprintf("/orders/%d", i), nil))
	}
	w := httptest.NewRecorder()
	promhttp.HandlerFor(reg, promhttp.HandlerOpts{}).ServeHTTP(w, httptest.NewRequest("GET", "/metrics", nil))
	return reg, w.Body.String()
}

func TestFewSeries(t *testing.T) {
	reg, _ := visit(t)
	if n, err := testutil.GatherAndCount(reg, "shop_request_duration_seconds"); n > 2 || err != nil {
		t.Errorf("%d series after 50 requests: %v", n, err)
	}
}

func TestNobodyLeft(t *testing.T) {
	_, page := visit(t)
	if !strings.Contains(page, "shop_guests 0\n") {
		t.Error("all guests have left, but the gauge is not 0")
	}
}

func TestDuration(t *testing.T) {
	_, page := visit(t)
	for line := range strings.Lines(page) {
		if strings.Contains(line, `le="0.1"`) && strings.HasSuffix(line, " 0\n") {
			t.Fatal("no request under 0.1 s: ", line)
		}
	}
}
END
echo "Broken. Go to $d and run: go mod tidy && go test"
