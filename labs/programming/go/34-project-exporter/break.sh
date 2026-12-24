#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken34"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken34

go 1.26.0
END
cat > "$d/fridge.go" <<'END'
// Package fridge translates fridges for Prometheus.
package fridge

import (
	"fmt"
	"net/http"
	"sync"

	"github.com/prometheus/client_golang/prometheus"
)

type Collector struct {
	address     string
	up, celsius *prometheus.Desc

	mu   sync.Mutex
	last float64
}

// New makes a collector for one fridge.
func New(name, address string) *Collector {
	return &Collector{
		address: address,
		up:      prometheus.NewDesc("fridge_up", "1 if the fridge has answered.", nil, nil),
		celsius: prometheus.NewDesc("fridge_temperature_celsius", "Temperature inside.", nil, nil),
	}
}

func (c *Collector) Describe(ch chan<- *prometheus.Desc) {
	ch <- c.up
	ch <- c.celsius
}

func (c *Collector) ask() (float64, error) {
	resp, err := http.Get(c.address)
	if err != nil {
		return 0, err
	}
	defer resp.Body.Close()
	var t float64
	_, err = fmt.Fscanf(resp.Body, "temp=%f", &t)
	return t, err
}

func (c *Collector) Collect(ch chan<- prometheus.Metric) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if t, err := c.ask(); err == nil {
		c.last = t
	}
	ch <- prometheus.MustNewConstMetric(c.up, prometheus.GaugeValue, 1)
	ch <- prometheus.MustNewConstMetric(c.celsius, prometheus.GaugeValue, c.last)
}
END
cat > "$d/fridge_test.go" <<'END'
package fridge

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/testutil"
)

func fridge(t *testing.T) *httptest.Server {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		io.WriteString(w, "temp=4.5\n")
	}))
	t.Cleanup(srv.Close)
	return srv
}

func TestUnplugged(t *testing.T) {
	srv := fridge(t)
	c := New("market", srv.URL)
	if n := testutil.CollectAndCount(c); n != 2 {
		t.Fatalf("%d metrics from a good fridge, want 2", n)
	}
	srv.Close()
	if n := testutil.CollectAndCount(c, "fridge_temperature_celsius"); n != 0 {
		t.Error("the fridge is unplugged, but there is still a temperature")
	}
	if n := testutil.CollectAndCount(c, "fridge_up"); n != 1 {
		t.Error("fridge_up is missing")
	}
}

func TestTwoFridges(t *testing.T) {
	reg := prometheus.NewRegistry()
	for _, name := range []string{"market", "harbour"} {
		if err := reg.Register(New(name, fridge(t).URL)); err != nil {
			t.Fatal(name, ": ", err)
		}
	}
	want := `
# HELP fridge_up 1 if the fridge has answered.
# TYPE fridge_up gauge
fridge_up{fridge="harbour"} 1
fridge_up{fridge="market"} 1
`
	if err := testutil.GatherAndCompare(reg, strings.NewReader(want), "fridge_up"); err != nil {
		t.Error(err)
	}
}

func TestSilentFridge(t *testing.T) {
	release := make(chan struct{})
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case <-release:
		case <-r.Context().Done():
		}
	}))
	defer srv.Close()
	defer close(release)
	done := make(chan struct{})
	go func() { testutil.CollectAndCount(New("market", srv.URL)); close(done) }()
	select {
	case <-done:
	case <-time.After(4 * time.Second):
		t.Fatal("waits for a silent fridge for more than 4 seconds")
	}
}
END
echo "Broken. Go to $d and run: go mod tidy && go test"
