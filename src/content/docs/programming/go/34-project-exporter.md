---
title: "Project: metrics exporter"
description: Build a service that asks a machine you may not change, and tells Prometheus how it is. With tests, limits, settings and a clean end.
sidebar:
  label: "Project: metrics exporter"
  order: 34
---

*Tested with Go 1.27.5 and client_golang 1.25 on Linux (x86-64). Time: about two evenings.*

```story
The coffee machine in the harbour cost as much as a small car. It has a network socket, a web page from 2014 and no idea of Prometheus. On its page stands: `temp=91.5`. Yesterday it was 40 for two hours, and the harbour sold only tea.
You may not install anything on it. "Then you lose the guarantee," says the man from the manufacturer.
So you need an interpreter. Somebody who understands the machine and speaks the language of Prometheus. In this trade, it's called an **exporter**, and there are hundreds: for databases, switches, power supplies, solar panels. Yours will be the first one for espresso.
```

```guess
? The machine is switched off. What should your exporter answer when Prometheus asks?
- Status 500
- The last known values
+ Status 200, and a metric that says "0, not reachable"
! Your exporter works: it has found out that the machine is off. That is a result. If it failed itself, you couldn't tell "machine broken" from "exporter broken". And old values would be a lie.
```

## What you build

```mermaid
flowchart LR
  P["Prometheus"] -->|"GET /probe?target=harbour"| E["your exporter"]
  E -->|"GET /status"| M1["machine: harbour"]
  E -->|"GET /status"| M2["machine: market"]
  P -->|"GET /metrics"| E
```

- `/probe?target=harbour` asks **this** machine **now** and translates.
- `/metrics` tells how the exporter itself is doing.
- One exporter for all machines. Prometheus decides whom to ask, and how often.

```cards
terminal | From lesson 27 | options, exit codes, `run(ctx, args, out, errOut)`
file | From lesson 28 | strict settings in YAML
internet | From lesson 29 | a client with limits, tested with `httptest`
server | From lesson 30 | a server with limits, a clean end
chart | From lesson 33 | metrics, names, few labels
```

:::tip[How to work]
Try to write each step yourself first, from its description. Then compare. Whoever types along learns the typing. Whoever compares learns Go.
:::

## Prerequisites

- [Metrics and traces](/programming/go/33-metrics-and-traces/)
- [HTTP clients](/programming/go/29-http-clients/) and [HTTP servers](/programming/go/30-http-servers/)
- [Files, JSON and YAML](/programming/go/28-files-and-json/)

## Step 0: a machine for practising

You don't have a car-priced coffee machine at home. So you need one that pretends. It can also break down on command:

```bash
mkdir -p ~/code/coffee && cd ~/code/coffee
go mod init example.com/coffee
mkdir -p machine espresso cmd/coffee_exporter
cat > machine/main.go <<'END'
// Command machine pretends to be a coffee machine from 2014.
package main

import (
	"flag"
	"fmt"
	"log"
	"net/http"
	"sync/atomic"
	"time"
)

func main() {
	addr := flag.String("addr", "127.0.0.1:18081", "address")
	mood := flag.String("mood", "good", "good, slow or broken")
	flag.Parse()
	var cups atomic.Int64
	cups.Store(48210)
	http.HandleFunc("GET /status", func(w http.ResponseWriter, r *http.Request) {
		switch *mood {
		case "slow":
			time.Sleep(10 * time.Second)
		case "broken":
			http.Error(w, "E17", http.StatusInternalServerError)
			return
		}
		fmt.Fprintf(w, "** BARISTA 3000 **\nmodel=B3000;fw=1.2\ntemp=91.5\nbeans=%d\ncups=%d\ndoor=closed\n",
			37, cups.Add(1))
	})
	log.Fatal(http.ListenAndServe(*addr, nil))
}
END
go build -o /tmp/machine ./machine
/tmp/machine & sleep 0.4
curl -s http://127.0.0.1:18081/status
kill $!
```

```text
go: creating new go.mod: module example.com/coffee
** BARISTA 3000 **
model=B3000;fw=1.2
temp=91.5
beans=37
cups=48211
door=closed
```

`beans` are percent, `cups` since the day it was built, `temp` in degrees Celsius. This is what the manual says, page 214.

## Step 1: understand what it says

Reading and translating are two things. First only reading: text in, struct out. No network, no Prometheus. So it's quickly tested.

What will go wrong one day? A field is missing. A number is no number. The machine sends its start page. An update brings a new line. **Decide for each of them:** unknown lines are skipped, missing or wrong ones are errors.

```bash
cd ~/code/coffee
cat > espresso/status.go <<'END'
// Package espresso reads the status page of a Barista 3000 and turns it into metrics.
package espresso

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"strconv"
	"strings"
)

// Status is what the machine says about itself.
type Status struct {
	Model, Firmware string
	Celsius         float64
	Beans           float64 // 0 to 1
	Cups            float64
	DoorOpen        bool
}

// Parse reads the page. Unknown lines are skipped, missing values are errors.
func Parse(r io.Reader) (*Status, error) {
	values := map[string]string{}
	s := bufio.NewScanner(r)
	for s.Scan() {
		for part := range strings.SplitSeq(s.Text(), ";") {
			if k, v, ok := strings.Cut(part, "="); ok {
				values[strings.TrimSpace(k)] = strings.TrimSpace(v)
			}
		}
	}
	if err := s.Err(); err != nil {
		return nil, err
	}

	var errs []error
	number := func(key string) float64 {
		v, ok := values[key]
		if !ok {
			errs = append(errs, fmt.Errorf("%s is missing", key))
			return 0
		}
		f, err := strconv.ParseFloat(v, 64)
		if err != nil {
			errs = append(errs, fmt.Errorf("%s: %q is not a number", key, v))
		}
		return f
	}
	st := &Status{
		Model:    values["model"],
		Firmware: values["fw"],
		Celsius:  number("temp"),
		Beans:    number("beans") / 100,
		Cups:     number("cups"),
		DoorOpen: values["door"] == "open",
	}
	if err := errors.Join(errs...); err != nil {
		return nil, fmt.Errorf("status page: %w", err)
	}
	return st, nil
}
END
cat > espresso/status_test.go <<'END'
package espresso

import (
	"strings"
	"testing"
)

const page = "** BARISTA 3000 **\nmodel=B3000;fw=1.2\ntemp=91.5\nbeans=37\ncups=48210\ndoor=open\nnew=thing\n"

func TestParse(t *testing.T) {
	st, err := Parse(strings.NewReader(page))
	if err != nil {
		t.Fatal(err)
	}
	want := Status{Model: "B3000", Firmware: "1.2", Celsius: 91.5, Beans: 0.37, Cups: 48210, DoorOpen: true}
	if *st != want {
		t.Errorf("got  %+v\nwant %+v", *st, want)
	}
}

func TestParseBad(t *testing.T) {
	for name, tt := range map[string]struct{ page, message string }{
		"missing":   {strings.Replace(page, "cups", "tassen", 1), "cups is missing"},
		"no number": {strings.Replace(page, "91.5", "hot", 1), `temp: "hot" is not a number`},
		"html":      {"<html><body>Login</body></html>", "temp is missing"},
		"empty":     {"", "beans is missing"},
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := Parse(strings.NewReader(tt.page)); err == nil || !strings.Contains(err.Error(), tt.message) {
				t.Errorf("got %v, want %q", err, tt.message)
			}
		})
	}
}

func FuzzParse(f *testing.F) {
	f.Add(page)
	f.Fuzz(func(t *testing.T, s string) { Parse(strings.NewReader(s)) }) // must not panic
}
END
go test ./espresso && go test -fuzz=FuzzParse -fuzztime=3s ./espresso | tail -2
```

```text title="Example run"
ok  	example.com/coffee/espresso	0.003s
PASS
ok  	example.com/coffee/espresso	4.010s
```

The input comes from a foreign machine. So the [fuzz test](/programming/go/17-benchmarks-and-fuzzing/) is not a luxury here.

## Step 2: ask the machine

A function that gets the page. All that you know from [HTTP clients](/programming/go/29-http-clients/): context, status, limit, close.

```bash
cd ~/code/coffee
cat > espresso/fetch.go <<'END'
package espresso

import (
	"context"
	"fmt"
	"io"
	"net/http"
)

// Fetch asks the machine at base, for example "http://10.0.0.7".
func Fetch(ctx context.Context, c *http.Client, base string) (*Status, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, base+"/status", nil)
	if err != nil {
		return nil, err
	}
	resp, err := c.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("%s: status %d", req.URL, resp.StatusCode)
	}
	return Parse(io.LimitReader(resp.Body, 64<<10))
}
END
go vet ./...
```

**No retries?** No. Prometheus comes again in 15 seconds. And a machine that answers only at the third attempt has a problem that you want to see.

## Step 3: the collector

Until now, you counted while something happened. Here, the values already exist, inside the machine. You only want to pass them on at the moment when somebody asks. For this, there is the interface `prometheus.Collector`:

```go norun
type Collector interface {
	Describe(chan<- *Desc) // which metrics can come?
	Collect(chan<- Metric) // here they are, now
}
```

```bash
cd ~/code/coffee
cat > espresso/collector.go <<'END'
package espresso

import (
	"context"
	"log/slog"
	"net/http"
	"time"

	"github.com/prometheus/client_golang/prometheus"
)

func desc(name, help string, labels ...string) *prometheus.Desc {
	return prometheus.NewDesc("coffee_"+name, help, labels, nil)
}

var (
	up       = desc("up", "1 if the machine has answered properly.")
	took     = desc("scrape_duration_seconds", "How long the machine needed to answer.")
	info     = desc("machine_info", "Model and firmware, always 1.", "model", "firmware")
	celsius  = desc("boiler_temperature_celsius", "Temperature of the boiler.")
	beans    = desc("beans_ratio", "How full the bean container is, 0 to 1.")
	cups     = desc("cups_total", "Cups since the machine was built.")
	doorOpen = desc("door_open", "1 if the service door is open.")
)

// Collector asks one machine each time it is collected.
type Collector struct {
	Ctx     context.Context // that of the request: one collector lives for one request
	Client  *http.Client
	Address string
	Log     *slog.Logger
}

func (c *Collector) Describe(ch chan<- *prometheus.Desc) {
	for _, d := range []*prometheus.Desc{up, took, info, celsius, beans, cups, doorOpen} {
		ch <- d
	}
}

func (c *Collector) Collect(ch chan<- prometheus.Metric) {
	gauge := func(d *prometheus.Desc, v float64, labels ...string) {
		ch <- prometheus.MustNewConstMetric(d, prometheus.GaugeValue, v, labels...)
	}
	start := time.Now()
	st, err := Fetch(c.Ctx, c.Client, c.Address)
	gauge(took, time.Since(start).Seconds())
	if err != nil {
		c.Log.Warn("machine does not answer", "address", c.Address, "err", err)
		gauge(up, 0)
		return // no other values: nothing is better than something old
	}
	gauge(up, 1)
	gauge(info, 1, st.Model, st.Firmware)
	gauge(celsius, st.Celsius)
	gauge(beans, st.Beans)
	gauge(doorOpen, number(st.DoorOpen))
	ch <- prometheus.MustNewConstMetric(cups, prometheus.CounterValue, st.Cups)
}

func number(b bool) float64 {
	if b {
		return 1
	}
	return 0
}
END
cat > espresso/collector_test.go <<'END'
package espresso

import (
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/prometheus/client_golang/prometheus/testutil"
)

func TestCollector(t *testing.T) {
	status, body := 200, page
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(status)
		io.WriteString(w, body)
	}))
	defer srv.Close()
	c := &Collector{Ctx: t.Context(), Client: srv.Client(), Address: srv.URL, Log: slog.New(slog.DiscardHandler)}

	want := `
# HELP coffee_beans_ratio How full the bean container is, 0 to 1.
# TYPE coffee_beans_ratio gauge
coffee_beans_ratio 0.37
# HELP coffee_cups_total Cups since the machine was built.
# TYPE coffee_cups_total counter
coffee_cups_total 48210
# HELP coffee_up 1 if the machine has answered properly.
# TYPE coffee_up gauge
coffee_up 1
`
	if err := testutil.CollectAndCompare(c, strings.NewReader(want), "coffee_beans_ratio", "coffee_cups_total", "coffee_up"); err != nil {
		t.Error(err)
	}
	if p, err := testutil.CollectAndLint(c); err != nil || len(p) > 0 {
		t.Error(p, err)
	}

	status, body = 500, "E17"
	if n := testutil.CollectAndCount(c); n != 2 { // up and scrape_duration
		t.Errorf("%d metrics from a broken machine, want 2", n)
	}
}
END
go mod tidy 2>/dev/null; go vet ./... && go test -cover ./espresso
```

```text title="Example run"
ok  	example.com/coffee/espresso	0.008s	coverage: 92.5% of statements
```

Two calls carry this program:

- **`prometheus.NewDesc(name, help, labels, constLabels)`** describes a metric: its name, the help text, the names of labels whose values come later, and labels with a **fixed** value. The last one is `nil` here. With `prometheus.Labels{"branch": "harbour"}`, the metric would always carry `branch="harbour"`.
- **`prometheus.MustNewConstMetric(desc, kind, value, labelValues...)`** makes one value for this one reading. "Const" means: nobody goes on counting with it, the next reading makes a new one. The label values stand in the order of the names in `NewDesc`. If their number doesn't fit, `Must` ends it with a panic.

Look again at some decisions:

- **`beans` is a ratio from 0 to 1**, not percent. That's the custom, like seconds instead of milliseconds.
- **`cups` is a counter**, because it only goes up, even though the machine counts and not you.
- **`info` with value 1** carries texts as labels. There are only a few models, so no explosion.
- **On an error, everything is missing except `up` and the duration.** In the graph, there is a gap. A gap is honest.

## Step 4: settings

Which machines exist? In a file, read strictly:

```bash
cd ~/code/coffee
cat > espresso/config.go <<'END'
package espresso

import (
	"errors"
	"fmt"
	"io"
	"net/url"

	"go.yaml.in/yaml/v3"
)

// Config names the machines that may be asked.
type Config struct {
	Machines map[string]string `yaml:"machines"` // name to address
}

// ReadConfig reads strictly and reports all mistakes at once.
func ReadConfig(r io.Reader) (*Config, error) {
	d := yaml.NewDecoder(r)
	d.KnownFields(true)
	c := &Config{}
	if err := d.Decode(c); err != nil {
		return nil, err
	}
	var errs []error
	if len(c.Machines) == 0 {
		errs = append(errs, errors.New("machines: at least one, please"))
	}
	for name, a := range c.Machines {
		if u, err := url.Parse(a); err != nil || u.Host == "" || (u.Scheme != "http" && u.Scheme != "https") {
			errs = append(errs, fmt.Errorf("machines.%s: %q is not an address like http://10.0.0.7", name, a))
		}
	}
	return c, errors.Join(errs...)
}
END
cat > machines.yaml <<'END'
machines:
  harbour: http://127.0.0.1:18081
  market: http://127.0.0.1:18082
END
go mod tidy 2>/dev/null; go vet ./...
```

**Why not simply `/probe?target=http://10.0.0.7`?** Because then everybody who reaches your exporter could make it ask any address in your network. You know this from [HTTP clients](/programming/go/29-http-clients/#in-production): SSRF. With names from a list, only what you allow is possible.

## Step 5: the service

Now the program around it:

```bash
cd ~/code/coffee
cat > cmd/coffee_exporter/main.go <<'END'
// Command coffee_exporter translates coffee machines for Prometheus.
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"syscall"
	"time"

	"example.com/coffee/espresso"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/collectors"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	err := run(ctx, os.Args[1:], os.Stderr)
	if err != nil && !errors.Is(err, flag.ErrHelp) {
		fmt.Fprintln(os.Stderr, "coffee_exporter:", err)
		os.Exit(1)
	}
}

func run(ctx context.Context, args []string, errOut io.Writer) error {
	fl := flag.NewFlagSet("coffee_exporter", flag.ContinueOnError)
	fl.SetOutput(errOut)
	addr := fl.String("listen", "127.0.0.1:9777", "address of this exporter")
	file := fl.String("config", "machines.yaml", "file with the machines")
	timeout := fl.Duration("timeout", 5*time.Second, "patience with a machine")
	check := fl.Bool("check", false, "only check the file with the machines")
	if err := fl.Parse(args); err != nil {
		return err
	}
	f, err := os.Open(*file)
	if err != nil {
		return err
	}
	cfg, err := espresso.ReadConfig(f)
	f.Close()
	if err != nil {
		return fmt.Errorf("%s: %w", *file, err)
	}
	if *check {
		fmt.Fprintln(errOut, *file, "is fine")
		return nil
	}
	log := slog.New(slog.NewTextHandler(errOut, nil))

	l, err := net.Listen("tcp", *addr)
	if err != nil {
		return err
	}
	srv := &http.Server{
		Handler:           routes(cfg, *timeout, log),
		ReadHeaderTimeout: 5 * time.Second,
		WriteTimeout:      *timeout + 10*time.Second,
		IdleTimeout:       2 * time.Minute,
	}
	log.Info("ready", "address", l.Addr().String(), "machines", len(cfg.Machines))
	failed := make(chan error, 1)
	go func() { failed <- srv.Serve(l) }()
	select {
	case err := <-failed:
		return err
	case <-ctx.Done():
	}
	log.Info("closing")
	end, cancel := context.WithTimeout(context.Background(), *timeout+time.Second)
	defer cancel()
	return srv.Shutdown(end)
}

func routes(cfg *espresso.Config, timeout time.Duration, log *slog.Logger) http.Handler {
	own := prometheus.NewRegistry()
	own.MustRegister(collectors.NewGoCollector(), collectors.NewProcessCollector(collectors.ProcessCollectorOpts{}))
	client := &http.Client{} // the limit comes from the context

	mux := http.NewServeMux()
	mux.Handle("GET /metrics", promhttp.HandlerFor(own, promhttp.HandlerOpts{}))
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintln(w, "ok") })
	mux.HandleFunc("GET /probe", func(w http.ResponseWriter, r *http.Request) {
		target := r.URL.Query().Get("target")
		address, ok := cfg.Machines[target]
		if !ok {
			http.Error(w, "unknown target", http.StatusBadRequest)
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), patience(r, timeout))
		defer cancel()
		reg := prometheus.NewRegistry() // fresh for each request
		reg.MustRegister(&espresso.Collector{Ctx: ctx, Client: client, Address: address, Log: log})
		promhttp.HandlerFor(reg, promhttp.HandlerOpts{}).ServeHTTP(w, r)
	})
	return mux
}

// patience is a bit shorter than what Prometheus is ready to wait, so that our answer still arrives.
func patience(r *http.Request, limit time.Duration) time.Duration {
	s, err := strconv.ParseFloat(r.Header.Get("X-Prometheus-Scrape-Timeout-Seconds"), 64)
	if err != nil || s <= 0 {
		return limit
	}
	return min(limit, time.Duration(s*0.9*float64(time.Second)))
}
END
go vet ./... && go build -o exporter ./cmd/coffee_exporter && ./exporter -check
```

```text
machines.yaml is fine
```

**The best line in it is `patience`.** Prometheus tells in a header how long it will wait. If you wait longer for the machine than Prometheus waits for you, `coffee_up 0` arrives nowhere. Then the graph only says "exporter does not answer", and you search in the wrong place.

## Step 6: try it out, also in bad moods

One machine is well, one is slow, and the exporter is asked for one that doesn't exist:

```bash
cd ~/code/coffee
/tmp/machine & a=$!
/tmp/machine -addr 127.0.0.1:18082 -mood slow & b=$!
./exporter -timeout 500ms 2> log.txt & e=$!
sleep 0.5
curl -s 'http://127.0.0.1:9777/probe?target=harbour' | grep -v '^#' | grep -v duration
echo "--- market"
curl -s 'http://127.0.0.1:9777/probe?target=market' | grep -v '^#' | grep -v duration
echo "--- moon"
curl -s 'http://127.0.0.1:9777/probe?target=moon'
echo "--- the exporter itself"
curl -s http://127.0.0.1:9777/metrics | grep '^process_open_fds'
kill -TERM $e; wait $e; echo "exit code $?"
kill $a $b
cut -d' ' -f2- log.txt | sed 's/127.0.0.1:/HOST:/g'
```

```text title="Example run"
coffee_beans_ratio 0.37
coffee_boiler_temperature_celsius 91.5
coffee_cups_total 48211
coffee_door_open 0
coffee_machine_info{firmware="1.2",model="B3000"} 1
coffee_up 1
--- market
coffee_up 0
--- moon
unknown target
--- the exporter itself
process_open_fds 10
exit code 0
level=INFO msg=ready address=HOST:9777 machines=2
level=WARN msg="machine does not answer" address=http://HOST:18082 err="Get \"http://HOST:18082/status\": context deadline exceeded"
level=INFO msg=closing
```

## Step 7: test the whole

The routes are a normal `http.Handler`. So the test can use everything together, without a port and without a process:

```bash
cd ~/code/coffee
cat > cmd/coffee_exporter/main_test.go <<'END'
package main

import (
	"context"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"example.com/coffee/espresso"
)

func TestProbe(t *testing.T) {
	good := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		io.WriteString(w, "model=B3000;fw=1.2\ntemp=91.5\nbeans=37\ncups=5\n")
	}))
	defer good.Close()
	slow := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { <-r.Context().Done() }))
	defer slow.Close()

	h := routes(&espresso.Config{Machines: map[string]string{"good": good.URL, "slow": slow.URL}},
		time.Minute, slog.New(slog.DiscardHandler))
	for _, tt := range []struct {
		target string
		code   int
		has    string
	}{
		{"good", 200, "coffee_up 1\n"},
		{"slow", 200, "coffee_up 0\n"},
		{"moon", 400, "unknown target"},
		{"", 400, "unknown target"},
		{good.URL, 400, "unknown target"},
	} {
		r := httptest.NewRequest("GET", "/probe", nil)
		r.URL.RawQuery = "target=" + tt.target
		r.Header.Set("X-Prometheus-Scrape-Timeout-Seconds", "0.1")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != tt.code || !strings.Contains(w.Body.String(), tt.has) {
			t.Errorf("%q: %d %s", tt.target, w.Code, w.Body)
		}
	}
}

func TestRun(t *testing.T) {
	file := filepath.Join(t.TempDir(), "m.yaml")
	write := func(s string) {
		if err := os.WriteFile(file, []byte(s), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	ctx, cancel := context.WithCancel(t.Context())
	cancel() // like Ctrl+C, directly after the start

	write("machines: {harbour: 'http://localhost:1'}")
	if err := run(ctx, []string{"-config", file, "-listen", "127.0.0.1:0"}, io.Discard); err != nil {
		t.Error("clean end:", err)
	}
	for _, bad := range []string{"machine: {}", "machines: {}", "machines: {a: 'ftp://x'}", "machines: {a: 10.0.0.7}"} {
		write(bad)
		if err := run(ctx, []string{"-config", file, "-check"}, io.Discard); err == nil {
			t.Errorf("%q was accepted", bad)
		}
	}
}
END
go vet ./... && go test -race -cover ./cmd/... ./espresso
```

```text title="Example run"
ok  	example.com/coffee/cmd/coffee_exporter	1.124s	coverage: 77.4% of statements
ok  	example.com/coffee/espresso	1.026s	coverage: 75.4% of statements
```

## Step 8: connect it

The part for Prometheus. The names of the machines are the targets, and by relabelling, the question goes to your exporter instead:

```yaml
scrape_configs:
  - job_name: coffee
    metrics_path: /probe
    scrape_interval: 30s
    scrape_timeout: 10s
    static_configs:
      - targets: [harbour, market]
    relabel_configs:
      - source_labels: [__address__]   # "harbour" becomes ?target=harbour
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance         # and stays visible as the name
      - target_label: __address__      # but the one that is asked is the exporter
        replacement: 127.0.0.1:9777
```

Follow one target through the three steps. A label with two underscores at the beginning is internal: it steers the question and disappears afterwards.

| Step | `__address__` (whom to ask) | `__param_target` (what follows the `?`) | `instance` (the name in the graph) |
| --- | --- | --- | --- |
| Start: the name from the list | `harbour` | | |
| 1. Copy it into the question | `harbour` | `harbour` | |
| 2. Keep it as the name | `harbour` | `harbour` | `harbour` |
| 3. Ask the exporter instead | `127.0.0.1:9777` | `harbour` | `harbour` |

So Prometheus asks `http://127.0.0.1:9777/probe?target=harbour`, every 30 seconds (`scrape_interval`), and gives up after 10 (`scrape_timeout`).

And what it was all for: the alarms. They stand in a second file, and `prometheus.yml` names it: `rule_files: [coffee.rules.yml]`. In each rule, **`expr`** is the question. Everything that it finds is an alarm. **`for`** says how long it must stay true before somebody is woken. **`annotations`** are texts for people, and `{{ $labels.instance }}` puts in the name of the machine.

```yaml
groups:
  - name: coffee
    rules:
      - alert: CoffeeMachineDown
        expr: coffee_up == 0
        for: 3m
        annotations:
          summary: "{{ $labels.instance }}: no answer for 3 minutes"
      - alert: CoffeeCold
        expr: coffee_boiler_temperature_celsius < 80
        for: 10m
      - alert: BeansEmptySoon
        expr: predict_linear(coffee_beans_ratio[2h], 3600) < 0
        annotations:
          summary: "{{ $labels.instance }}: out of beans in an hour"
```

Check both files before you use them: `promtool check config prometheus.yml`, `promtool check rules coffee.rules.yml`.

`predict_linear` draws the line of the last two hours further, by an hour. The alarm comes **before** the beans are gone. Yesterday's two hours with only tea are history.

## What you have learned

- **Read, ask, translate, serve:** four small parts, each with a test of its own. None knows more than it needs.
- **An error of the machine is a result of the exporter.**
- **The one who asks knows best how long they will wait.** Use that.
- **Names from a list instead of addresses from outside.**

## Extend it

1. **Too many questions:** two Prometheus servers ask at the same time, the old machine can't stand that. Remember the answer for 5 seconds, and let simultaneous questions share one (`golang.org/x/sync/singleflight`). How old may a value be?
2. **Read the settings again** on `SIGHUP`, without a restart. A mistake in the new file must not hurt. Tip: `atomic.Pointer[espresso.Config]`.
3. **Metrics about yourself:** a counter for failed questions by reason (`timeout`, `status`, `parse`).
4. **A container** with your exporter, under 20 MB. The way there is in [Building and releasing](/programming/go/46-releasing/).

<details>
<summary>Hints</summary>

1. A `map[string]entry` with a lock, `entry` holds `*Status` and time. `g.Do(address, func() (any, error) {...})` lets the second one wait for the result of the first. The age must be well below the interval of Prometheus. Think of the context: whose is it if two share the question? A fresh one with your own limit.
2. `signal.Notify(ch, syscall.SIGHUP)` in a goroutine. Read, check, and only then `cfg.Store(new)`. The handler reads `cfg.Load()`. On an error: log it, keep the old one, and a metric `coffee_config_last_reload_successful`.
3. In `routes`: `failures := promauto.With(own).NewCounterVec(...)`, and a function `reason(err)` with `errors.Is(err, context.DeadlineExceeded)` and your own error types.
4. `CGO_ENABLED=0 go build`, then `FROM scratch` or a distroless image.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/34-project-exporter/break.sh`. It makes `~/code/broken34`, a small exporter for the fridges. Run the tests as it says.

**What Lena reports:** "The fridge in the market was unplugged, for two days! The graph showed 4 degrees the whole time. And since we have a second fridge, the exporter doesn't start any more."

All tests must be green.

<details>
<summary>Solution</summary>

1. `Collect` remembers the last value and sends it if the fridge does not answer. Remove that. On an error, only `fridge_up 0`.
2. `Describe` and `Collect` don't know which fridge they belong to: both register the same metrics, and `MustRegister` panics (`duplicate metrics collector registration attempted`). Give `NewDesc` the name as a constant label: `prometheus.Labels{"fridge": name}` as the last argument.
3. `Collect` asks with `http.Get`, without a limit. If a fridge hangs, the whole page hangs. A client with a timeout.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is an exporter?
- A program that copies Prometheus
+ An interpreter between a foreign system and Prometheus
- A kind of database
! It asks in the language of the machine and answers in that of Prometheus.

? The machine is off. Which status does `/probe` have?
+ 200, with `coffee_up 0`
- 500
- 404
! The exporter itself has worked.

? Which two methods does a `prometheus.Collector` have? Type the one that delivers the values.
= Collect
! The other one is `Describe`.

? Why is there a fresh registry for each `/probe`?
- It is faster
+ So that only the values of this one machine are on the page
- Go demands it
! And nothing old is left over.

? In which unit do you deliver "37 percent full"?
- 37
+ 0.37
- "37%"
! A ratio from 0 to 1, as the name `_ratio` says.

? Why may `target` only be a name from the list?
+ Otherwise everybody could make the exporter ask any address
- Because addresses are too long
- Because of the graph
! Called SSRF.

? Prometheus waits 10 seconds. How long should you wait for the machine at most?
+ A bit less than 10 seconds
- 30 seconds
- Exactly 10 seconds
! Otherwise your "not reachable" does not arrive.

? With which value kind do you pass on the cups since the machine was built? Type it: `prometheus.` ...
= CounterValue
! It only goes up.

? What happens to unknown lines on the status page?
- They lead to an error
+ They are skipped
- They become labels
! Then a new firmware does no harm.

? With what do you compare the complete output of a collector in a test? Type the function of `testutil`.
= CollectAndCompare
! `CollectAndLint` checks names and helps.
```

## Oral questions

1. *How is your exporter built, and why like this?* Strong answer: parse, fetch, collector, service, each tested alone, one per request. ([What you have learned](#what-you-have-learned))
2. *What do you report if the target does not answer?* Strong answer: 200 with `up 0`, no old values, gap in the graph, alarm on it. ([Step 3](#step-3-the-collector))
3. *When do you ask the machine: in the background or at the scrape?* Strong answer: at the scrape as a rule, fresh and simple. In the background or with a memory if asking is slow or expensive, then with the age as a metric. ([Extend it](#extend-it))
4. *What dangers does a parameter `target` have?* Strong answer: SSRF, inner network, list of names, exporter not open to the world. ([Step 4](#step-4-settings))
5. *How do you make sure that a slow machine doesn't block everything?* Strong answer: context with limit, header of Prometheus, one request each, independent. ([Step 5](#step-5-the-service))

## Cheat sheet

| Task | Code |
| --- | --- |
| Describe a metric | `prometheus.NewDesc("coffee_up", "help", labels, constLabels)` |
| A value now | `prometheus.MustNewConstMetric(desc, prometheus.GaugeValue, v)` |
| Own registry | `reg := prometheus.NewRegistry(); reg.MustRegister(c)` |
| Page | `promhttp.HandlerFor(reg, promhttp.HandlerOpts{})` |
| Compare | `testutil.CollectAndCompare(c, strings.NewReader(want), names...)` |
| Patience of Prometheus | header `X-Prometheus-Scrape-Timeout-Seconds` |

## Primary sources

- [Prometheus: Writing exporters](https://prometheus.io/docs/instrumenting/writing_exporters/)
- [Prometheus: the multi-target exporter pattern](https://prometheus.io/docs/guides/multi-target-exporter/)
- [client_golang: Collector](https://pkg.go.dev/github.com/prometheus/client_golang/prometheus#Collector)

```next
Thursday, 14:05. A message: "harbour: out of beans in an hour." Lena brings beans. The harbour sells coffee, and nobody there knows that something almost went wrong. That is the best kind of work.
You can now build tools and services that others rely on. And yet, there is a black box in the middle of all of it. You write `go`, and somebody runs it. You write `make`, and somebody cleans up later. Who? On how many processors? And why does your service sometimes hold its breath for a millisecond? Let's lift the floor.
/programming/go/35-scheduler/ | The scheduler
```
