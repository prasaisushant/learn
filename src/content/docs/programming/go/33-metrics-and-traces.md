---
title: Metrics and traces
description: Let your program say how it is. Counters, gauges and histograms for Prometheus, traces with OpenTelemetry, and the way from an alarm to the guilty line.
sidebar:
  label: Metrics and traces
  order: 33
---

*Tested with Go 1.27.5, client_golang 1.25 and OpenTelemetry for Go 1.48 on Linux (x86-64). Time: about 100 minutes with the exercises.*

```story
"The shop feels slow," writes Mira. You ask Lena: "No, runs fine." You try it yourself: 80 ms. So who is right?
Both. For 97 of 100 guests, the page comes in 80 ms. For three, it takes four seconds. Mira is one of the three, because she has 11,000 old orders in her account.
The average says 200 ms. Everything green. An average is like a doctor who takes the temperature of the whole waiting room and is satisfied.
```

```guess
? 99 answers take 10 ms, one takes 10 seconds. What does the average say?
- 10 ms
+ About 110 ms
- 5 seconds
! Nobody has experienced 110 ms. It is a number that belongs to no guest at all. Ask instead: how long did the slowest one of a hundred take? That is called the 99th percentile, p99.
```

## The basics first

**A metric** is a number with a name that your program keeps up to date. **Prometheus** comes every 15 seconds, reads all numbers and writes them down with the time. Your program only needs one page, `/metrics`:

```bash
mkdir -p ~/code/meter && cd ~/code/meter
go mod init example.com/meter
mkdir -p first && cat > first/main.go <<'END'
package main

import (
	"fmt"
	"log"
	"math/rand/v2"
	"net/http"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promauto"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

var (
	orders = promauto.NewCounterVec(prometheus.CounterOpts{
		Name: "shop_orders_total",
		Help: "Orders since the start.",
	}, []string{"result"})

	guests = promauto.NewGauge(prometheus.GaugeOpts{
		Name: "shop_guests",
		Help: "Guests who are in the shop right now.",
	})

	duration = promauto.NewHistogram(prometheus.HistogramOpts{
		Name:    "shop_order_duration_seconds",
		Help:    "How long an order takes.",
		Buckets: []float64{0.01, 0.05, 0.1, 0.5, 1},
	})
)

func order(w http.ResponseWriter, r *http.Request) {
	guests.Inc()
	defer guests.Dec()
	start := time.Now()
	defer func() { duration.Observe(time.Since(start).Seconds()) }()

	time.Sleep(time.Duration(5+rand.IntN(4)) * time.Millisecond)
	if r.FormValue("thing") == "moon" {
		orders.WithLabelValues("sold_out").Inc()
		http.Error(w, "sold out", http.StatusConflict)
		return
	}
	orders.WithLabelValues("ok").Inc()
	fmt.Fprintln(w, "thank you")
}

func main() {
	http.HandleFunc("POST /order", order)
	http.Handle("GET /metrics", promhttp.Handler())
	log.Fatal(http.ListenAndServe("127.0.0.1:18033", nil))
}
END
go mod tidy 2>/dev/null; go build -o shop ./first
./shop 2> log.txt & p=$!
sleep 0.5
for i in 1 2 3 4 5; do curl -s -o /dev/null -d thing=latte http://127.0.0.1:18033/order; done
curl -s -o /dev/null -d thing=moon http://127.0.0.1:18033/order
curl -s http://127.0.0.1:18033/metrics | grep shop_ | grep -v _sum
kill $p
```

```text
go: creating new go.mod: module example.com/meter
# HELP shop_guests Guests who are in the shop right now.
# TYPE shop_guests gauge
shop_guests 0
# HELP shop_order_duration_seconds How long an order takes.
# TYPE shop_order_duration_seconds histogram
shop_order_duration_seconds_bucket{le="0.01"} 6
shop_order_duration_seconds_bucket{le="0.05"} 6
shop_order_duration_seconds_bucket{le="0.1"} 6
shop_order_duration_seconds_bucket{le="0.5"} 6
shop_order_duration_seconds_bucket{le="1"} 6
shop_order_duration_seconds_bucket{le="+Inf"} 6
shop_order_duration_seconds_count 6
# HELP shop_orders_total Orders since the start.
# TYPE shop_orders_total counter
shop_orders_total{result="ok"} 5
shop_orders_total{result="sold_out"} 1
```

There are three kinds, and more you don't need:

```cards
chart | Counter | Only goes up: orders, errors, bytes. You ask for the speed: `rate(shop_orders_total[5m])`. After a restart, it begins at 0, and Prometheus takes that into account.
clock | Gauge | Goes up and down: guests, queue, temperature, free memory. You ask for the value now.
list | Histogram | Counts into drawers: how many were faster than 10 ms, 50 ms, 100 ms? From that, one calculates percentiles.
```

:::tip[First visit?]
The example above is already a good beginning. Take [the middleware](#a-middleware-for-everything) into your service, and look at [labels](#labels-and-the-explosion), before you create the first own ones. Traces can wait until you have several services.
:::

## Why this matters

Logs tell **single stories**. Metrics tell **how it is overall**, and since when. Traces tell **where in a chain the time stays**. When the phone rings, you go exactly this way: the metric shows that something is wrong and since when. The trace shows where. The log shows why. Whoever has only logs begins at the end.

```boxes
title Three questions, three tools
row Metric
seg How many? How fast? Since when? | cheap, all requests, numbers only | blue
row Trace
seg Where in the chain does the time stay? | medium, a sample of the requests | orange
row Log
seg What exactly happened there? | expensive, single events with details | green
```

## Objectives

After this page you can:

- choose between counter, gauge and histogram, and name them well
- measure all requests with one middleware
- avoid labels that kill your Prometheus
- calculate percentiles and choose the drawers of a histogram
- follow a request with OpenTelemetry through several services
- connect logs, metrics and traces

## Prerequisites

- [HTTP servers](/programming/go/30-http-servers/): middleware
- [Context](/programming/go/23-context/): values that belong to a request
- [Debugging](/programming/go/19-debugging/): `log/slog`

## Mental model

```mermaid
flowchart LR
  S["your service"] -->|"/metrics, every 15 s"| P["Prometheus"]
  S -->|"spans, in packets"| C["OpenTelemetry Collector"]
  S -->|"stdout, JSON"| L["log store"]
  C --> T["trace store"]
  P --> G["Grafana"]
  T --> G
  L --> G
```

Your program **offers** the metrics, Prometheus **fetches** them. So the program needs to know nothing about Prometheus. And if the fetching fails, that is already the first alarm: `up == 0`.

## In depth

### Good names

`shop_order_duration_seconds`: who, what, unit.

- **Basic units:** seconds and bytes, no milliseconds, no megabytes. Then all graphs fit together.
- **`_total`** at the end of counters.
- **Never use a gauge for something that you can count.** "Orders in the last minute" as a gauge loses everything that happens between two visits. A counter loses nothing.
- **Errors and successes in one metric**, with a label. Then "errors divided by all" is one simple question.

### Labels, and the explosion

Labels split a metric: `result="ok"`, `result="sold_out"`. **Each combination of values is a time series of its own**, which Prometheus keeps in memory.

Calculate: 5 methods × 20 paths × 10 statuses × 12 drawers = 12,000 series. That's fine. Now somebody takes the real path instead of the pattern: `/orders/17`, `/orders/18`, ... With 500,000 orders, this becomes millions. Prometheus runs out of memory, **and the monitoring for the whole company is gone**. By a well-meant label.

| Good | Bad |
| --- | --- |
| method, status, pattern of the route | user, e-mail, order number, IP |
| result: `ok`, `sold_out` | the text of the error |
| name of the neighbour service | full address with parameters |

The rule: **the values must fit on a sheet of paper**, and it must be you who determines them, never the guest. Single cases belong into logs and traces.

### A middleware for everything

Three numbers describe a service quite well, abbreviated **RED**: **R**ate (requests per second), **E**rrors, **D**uration. One histogram gives you all three, because its `_count` is a counter:

```bash
cd ~/code/meter && mkdir -p red
cat > red/red.go <<'END'
// Package red measures all requests: rate, errors, duration.
package red

import (
	"net/http"
	"strconv"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promauto"
)

type recorder struct {
	http.ResponseWriter
	status int
}

func (r *recorder) WriteHeader(code int) {
	if r.status == 0 {
		r.status = code
	}
	r.ResponseWriter.WriteHeader(code)
}

func (r *recorder) Unwrap() http.ResponseWriter { return r.ResponseWriter }

// Measure puts a measurement around h. The mux behind it sets r.Pattern.
func Measure(reg prometheus.Registerer, h http.Handler) http.Handler {
	f := promauto.With(reg)
	duration := f.NewHistogramVec(prometheus.HistogramOpts{
		Name:    "http_request_duration_seconds",
		Help:    "Duration of HTTP requests.",
		Buckets: []float64{.005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10},
	}, []string{"route", "status"})
	running := f.NewGauge(prometheus.GaugeOpts{
		Name: "http_requests_in_flight",
		Help: "Requests that are being worked on right now.",
	})
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		running.Inc()
		defer running.Dec()
		rec := &recorder{ResponseWriter: w}
		start := time.Now()
		h.ServeHTTP(rec, r)

		route := r.Pattern // "GET /orders/{id}", not "/orders/17"
		if route == "" {
			route = "none"
		}
		status := rec.status
		if status == 0 {
			status = http.StatusOK
		}
		duration.WithLabelValues(route, strconv.Itoa(status)).Observe(time.Since(start).Seconds())
	})
}
END
cat > red/red_test.go <<'END'
package red

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/testutil"
)

func TestMeasure(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /orders/{id}", func(w http.ResponseWriter, r *http.Request) {
		if r.PathValue("id") == "0" {
			w.WriteHeader(http.StatusNotFound)
		}
	})
	reg := prometheus.NewRegistry()
	h := Measure(reg, mux)
	for i := range 100 {
		h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", fmt.Sprintf("/orders/%d", i), nil))
	}
	h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/wp-login.php", nil))

	n, err := testutil.GatherAndCount(reg, "http_request_duration_seconds")
	if err != nil || n != 3 {
		t.Errorf("%d series, want 3: %v", n, err)
	}
	if problems, err := testutil.GatherAndLint(reg); err != nil || len(problems) > 0 {
		t.Error(problems, err)
	}
}
END
go mod tidy 2>/dev/null; go test ./red
```

```text title="Example run"
ok  	example.com/meter/red	0.005s
```

101 requests to 101 different paths, and only three series. That is the test which protects your Prometheus. `GatherAndLint` also grumbles about bad names.

`reg` is a parameter here. The global registry (`promauto.New...` without `With`) is convenient, but in tests, two calls would register the same name twice: panic.

### Histograms, and where p99 comes from

The histogram does not store single values. It only counts in drawers. "99 percent were faster than ...?" is then estimated:

```promql
histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```

Read it from the inside out: how fast do the drawers fill (`rate`), put together over all servers (`sum by (le)`), and where in there is the limit of 99 percent?

**The drawers decide how exact this is.** If your limits are 0.5 and 1, and the answer lies in between, Prometheus only knows "somewhere between". It draws a straight line, and may be off by half a second. So: put drawers **where your promise lies**. If you promise "95 percent under 300 ms", then 0.3 must be a limit.

Never calculate an average of percentiles. The p99 of three servers is not the average of three p99. Therefore the sum over the drawers **first**, then the quantile.

Newer Prometheus versions know **native histograms**, which choose their drawers themselves, fine and cheap: `NativeHistogramBucketFactor: 1.1` in the options. The old drawers may be sent beside them for a while.

### What you get for free

The normal registry already contains collectors for Go and the process:

| Metric | Says |
| --- | --- |
| `go_goroutines` | rises forever? [A leak](/programming/go/25-concurrency-faults/) |
| `go_memstats_heap_inuse_bytes` | memory in use |
| `go_gc_duration_seconds` | pauses of the garbage collector |
| `process_open_fds`, `process_max_fds` | open files, and how many are allowed |
| `process_resident_memory_bytes` | memory from the point of view of the system |
| `process_cpu_seconds_total` | CPU |

If you use your own registry: `reg.MustRegister(collectors.NewGoCollector(), collectors.NewProcessCollector(collectors.ProcessCollectorOpts{}))`. And for the [pool of the database](/programming/go/32-databases/#the-pool): `collectors.NewDBStatsCollector(db, "shop")`.

Add a metric `shop_build_info{version="1.4.0"} 1`. With it, each graph shows when a new version came. Half of all disturbances begin exactly there.

### Traces: the way of one request

A **trace** is the story of one single request through all services. It consists of **spans**: "from here to there, I did this". Each span knows its parent. So a tree arises:

```boxes
title One order, 480 ms
row shop: POST /order
seg 480 ms | | blue | 48
row shop: check login
seg 20 | | green | 2
seg  | | gray | 46
row kitchen: Cook
seg | | gray | 3
seg 440 ms | | orange | 44
seg | | gray | 1
row kitchen: SELECT FROM orders
seg | | gray | 5
seg 410 ms. There it is. | | red | 41
seg | | gray | 2
```

No log could have shown you this so quickly. **OpenTelemetry** (short: OTel) is the common standard for it, in all languages:

```bash
cd ~/code/meter && mkdir -p trace
cat > trace/main.go <<'END'
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"time"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/codes"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/trace"
)

var tracer = otel.Tracer("example.com/meter/shop")

func order(ctx context.Context, table int) error {
	ctx, span := tracer.Start(ctx, "order", trace.WithAttributes(attribute.Int("shop.table", table)))
	defer span.End()

	if err := cook(ctx); err != nil {
		span.RecordError(err)
		span.SetStatus(codes.Error, "cooking failed")
		return err
	}
	return nil
}

func cook(ctx context.Context) error {
	_, span := tracer.Start(ctx, "cook")
	defer span.End()
	time.Sleep(20 * time.Millisecond)
	return errors.New("milk is empty")
}

// printer is a tiny exporter. In reality, it's otlptracegrpc or otlptracehttp.
type printer struct{}

func (printer) Shutdown(context.Context) error { return nil }
func (printer) ExportSpans(_ context.Context, spans []sdktrace.ReadOnlySpan) error {
	for _, s := range spans {
		fmt.Printf("%-6s has parent: %-5v over 20 ms: %-5v status: %v %v\n", s.Name(), s.Parent().IsValid(),
			s.EndTime().Sub(s.StartTime()) >= 20*time.Millisecond, s.Status().Code, s.Attributes())
	}
	return nil
}

func main() {
	tp := sdktrace.NewTracerProvider(sdktrace.WithBatcher(printer{}))
	otel.SetTracerProvider(tp)
	defer func() {
		if err := tp.Shutdown(context.Background()); err != nil { // sends what is left
			log.Println(err)
		}
	}()
	fmt.Println(order(context.Background(), 4))
}
END
go mod tidy 2>/dev/null; go run ./trace
```

```text
milk is empty
cook   has parent: true  over 20 ms: true  status: Unset []
order  has parent: false over 20 ms: true  status: Error [{"shop.table":4}]
```

- **`tracer.Start(ctx, name)`** begins a span and puts it into a **new context**. Whoever gets this context becomes a child. So the tree arises all by itself, if you always hand on `ctx`.
- **`defer span.End()`**: without it, the span is never sent.
- **`tp.Shutdown` at the end**: the spans are collected and sent in packets. Without `Shutdown`, the last ones are lost, and those of a crash are the interesting ones.
- If no `TracerProvider` is set, all this does nothing and costs almost nothing. So libraries can contain it without harm.

### From one service to the next

How does the kitchen know that it belongs to the same trace? The shop sends a header along, `traceparent`:

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

Version, number of the trace, number of the parent span, and whether this trace is being recorded. You don't write this yourself. `otelhttp` puts it on and reads it, and measures at the same time:

```bash
cd ~/code/meter && mkdir -p two
cat > two/main.go <<'END'
package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"net/http/httptest"
	"slices"
	"time"

	"go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"
	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/propagation"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/sdk/trace/tracetest"
)

func main() {
	spans := tracetest.NewInMemoryExporter()
	tp := sdktrace.NewTracerProvider(sdktrace.WithSyncer(spans))
	otel.SetTracerProvider(tp)
	otel.SetTextMapPropagator(propagation.TraceContext{}) // without this line, no header

	name := otelhttp.WithSpanNameFormatter(func(service string, _ *http.Request) string { return service })
	kitchen := httptest.NewServer(otelhttp.NewHandler(http.HandlerFunc(
		func(w http.ResponseWriter, r *http.Request) { time.Sleep(30 * time.Millisecond) }), "kitchen", name))
	defer kitchen.Close()

	client := &http.Client{Transport: otelhttp.NewTransport(http.DefaultTransport), Timeout: 5 * time.Second}
	shop := httptest.NewServer(otelhttp.NewHandler(http.HandlerFunc(
		func(w http.ResponseWriter, r *http.Request) {
			req, err := http.NewRequestWithContext(r.Context(), http.MethodGet, kitchen.URL, nil)
			if err != nil {
				http.Error(w, err.Error(), http.StatusInternalServerError)
				return
			}
			resp, err := client.Do(req)
			if err != nil {
				http.Error(w, err.Error(), http.StatusBadGateway)
				return
			}
			resp.Body.Close()
		}), "shop", name))
	defer shop.Close()

	resp, err := http.Get(shop.URL)
	if err != nil {
		log.Fatal(err)
	}
	resp.Body.Close()
	time.Sleep(50 * time.Millisecond)
	if err := tp.ForceFlush(context.Background()); err != nil {
		log.Fatal(err)
	}

	all := spans.GetSpans()
	slices.SortFunc(all, func(a, b tracetest.SpanStub) int { return a.StartTime.Compare(b.StartTime) })
	names := map[string]string{}
	for _, s := range all {
		names[s.SpanContext.SpanID().String()] = s.Name
		fmt.Printf("%-8s %-7s child of %q, same trace: %v\n", s.Name, s.SpanKind, names[s.Parent.SpanID().String()],
			s.SpanContext.TraceID() == all[0].SpanContext.TraceID())
	}
}
END
go mod tidy 2>/dev/null; go run ./two
```

```text
shop     server  child of "", same trace: true
GET      client  child of "shop", same trace: true
kitchen  server  child of "GET", same trace: true
```

Three spans, one tree, two services: the shop (as a server), its question to the kitchen (as a client), and the kitchen (as a server). If in your trace view the second service always stands alone, look for one of these three: the propagator is missing, the client has no `otelhttp.NewTransport`, or somewhere `context.Background()` was used instead of `r.Context()`.

For gRPC, there is `otelgrpc`, for databases `otelsql` or the tracer of pgx. All spans of the three together give the picture above, without a single `tracer.Start` of your own.

**Not every request is recorded.** With 5000 per second, that would be too much. `sdktrace.ParentBased(sdktrace.TraceIDRatioBased(0.01))` takes one percent, and all services decide the same way. But the rare errors are then often missing. That is why the **collector** can decide at the end (tail sampling): all with errors, all slow ones, and one percent of the rest.

### Bring the three together

If a log line contains the number of the trace, you can jump from one to the other:

```go norun
sc := trace.SpanContextFromContext(ctx)
if sc.IsValid() {
	log = log.With("trace_id", sc.TraceID().String())
}
```

Better in one place: a small `slog.Handler` of your own that does this for each `InfoContext(ctx, ...)`. And metrics can carry an example (**exemplar**) with a trace number at a drawer: `obs.(prometheus.ExemplarObserver).ObserveWithExemplar(d, prometheus.Labels{"trace_id": id})`. Then you click in the graph on the point at 4 seconds and land in exactly this trace.

## Worked example: "it feels slow"

Mira's sentence, with your new tools. **Step 1: since when, and for whom?** p50, p95 and p99 of the last week, side by side:

| | Monday | Tuesday |
| --- | --- | --- |
| p50 | 78 ms | 80 ms |
| p95 | 140 ms | 150 ms |
| p99 | 420 ms | 4.1 s |

Most people notice nothing, the slowest percent suffers. Since Tuesday, 14:20.

**Step 2: what happened at 14:20?** `shop_build_info` changes from 1.8 to 1.9. **Step 3: where?** By `route`: only `GET /account/orders`. **Step 4: look at one of them.** The exemplar at 4 seconds leads to a trace: 11,000 spans called `SELECT FROM guests`, one behind the other. That's the [N+1 problem](/programming/go/32-databases/#one-question-instead-of-a-hundred). **Step 5: why only Mira?** Because the number of questions depends on the number of orders. With three orders, nobody notices it.

Five steps, ten minutes, not one `fmt.Println`. And in the end, a number: after the repair, p99 is back at 400 ms. "It feels better" is not a proof either.

## Demo lab: measure and count

Time: 25 minutes. You take a histogram apart by hand, and calculate p99 like Prometheus does.

1. A program that observes 1000 values and then calculates the percentile, once exactly, once from the drawers:

   ```bash
   cd ~/code/meter && mkdir -p quantile
   cat > quantile/main.go <<'END'
   package main

   import (
   	"fmt"
   	"math/rand/v2"
   	"slices"
   )

   // fromBuckets estimates the quantile q like Prometheus: a straight line inside the drawer.
   func fromBuckets(q float64, limits []float64, counts []int, total int) float64 {
   	rank := q * float64(total)
   	seen, low := 0, 0.0
   	for i, limit := range limits {
   		if float64(seen+counts[i]) >= rank {
   			return low + (limit-low)*(rank-float64(seen))/float64(counts[i])
   		}
   		seen += counts[i]
   		low = limit
   	}
   	return low // it lies in the drawer "+Inf": we only know "more than"
   }

   func main() {
   	r := rand.New(rand.NewPCG(1, 2))
   	values := make([]float64, 1000)
   	for i := range values {
   		values[i] = 0.05 + r.Float64()*0.05
   		if i%50 == 0 {
   			values[i] = 0.6 + r.Float64()*0.1 // 2 percent are slow
   		}
   	}
   	slices.Sort(values)
   	fmt.Printf("exact:        p50 %.3f  p99 %.3f\n", values[499], values[989])

   	for _, limits := range [][]float64{{0.01, 0.1, 1}, {0.06, 0.08, 0.1, 0.6, 0.7, 1}, {0.05, 0.1, 0.3}} {
   		counts := make([]int, len(limits))
   		for _, v := range values {
   			if i, _ := slices.BinarySearch(limits, v); i < len(limits) {
   				counts[i]++
   			}
   		}
   		fmt.Printf("%-30s p50 %.3f  p99 %.3f\n", fmt.Sprint(limits), fromBuckets(0.5, limits, counts, 1000), fromBuckets(0.99, limits, counts, 1000))
   	}
   }
   END
   go run ./quantile
   ```

   ```text
   exact:        p50 0.075  p99 0.643
   [0.01 0.1 1]                   p50 0.056  p99 0.550
   [0.06 0.08 0.1 0.6 0.7 1]      p50 0.075  p99 0.650
   [0.05 0.1 0.3]                 p50 0.076  p99 0.300
   ```

2. Compare the lines. With the rough drawers, p50 is noticeably wrong. With the third choice, p99 is 0.3: the highest limit. **If your graph shows a perfectly straight line at the top, the truth lies above it.** That is the most frequent misreading of all.

3. Choose limits yourself for a service that promises "99 percent under 250 ms".

## Exercises

**Recall**

1. Counter or gauge: open connections, sent mails, free disk space, errors?
2. Why does one ask for `rate(...)` with a counter, and not for its value?
3. What makes a span the child of another one?

**Apply**

4. Write a metric for the calls to the supplier: number and duration, by result.
5. Let a metric show the length of a queue, without changing a number yourself each time.
6. Write a test which proves that the counter for sold-out orders rises by 1.

**Troubleshoot**

7. Prometheus is killed for lack of memory. In the last week, a new service came. How do you find the culprit?
8. The graph of p99 is exactly 10 since noon, dead straight. What does that mean?
9. In the trace view, `shop` and `kitchen` are two separate traces. Name three possible causes.

**Design**

10. On what do you set an alarm: "CPU over 90 percent" or "more than 1 percent errors"?
11. A colleague wants the customer number as a label, "so that we can see who is affected". What do you offer them?
12. A job runs once per night for 40 seconds. How do its metrics come to Prometheus?

<details>
<summary>Solutions</summary>

1. Gauge, counter, gauge, counter.
2. The value only says how many since the start. Interesting is how fast it rises. `rate` also copes with restarts.
3. That `Start` gets a context in which the other span is.
4. `promauto.NewHistogramVec(prometheus.HistogramOpts{Name: "supplier_request_duration_seconds", ...}, []string{"result"})`, best in a [`RoundTripper`](/programming/go/29-http-clients/#things-that-all-requests-need-your-own-roundtripper). Results: `ok`, `timeout`, `error`, `status_5xx`.
5. `promauto.NewGaugeFunc(prometheus.GaugeOpts{...}, func() float64 { return float64(len(queue)) })`. The function is called with each visit.
6. `before := testutil.ToFloat64(orders.WithLabelValues("sold_out"))`, call the handler, then the difference is 1.
7. `topk(10, count by (__name__) ({__name__=~".+"}))` shows the metrics with the most series. Then look for the label with too many values. Quick help: drop it in Prometheus with `metric_relabel_configs`.
8. The highest limit is 10 seconds, and more than 1 percent lie above it. The true value is unknown and larger.
9. Propagator not set, client without `otelhttp.NewTransport`, context not handed on. Also possible: a proxy in between throws away the header.
10. On errors and slowness, on what guests feel. High CPU alone may be quite healthy. It helps when searching for the cause.
11. The number as an attribute in the trace and in the log. There, single cases can be searched for. As a metric at most "large customers" and "others".
12. Prometheus would miss it. Either push the values to the Pushgateway at the end (`push.New(...)`), or write them into a file for the node exporter's textfile collector. At least "last success" as a time: `job_last_success_timestamp_seconds`, with an alarm if it is too old.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/33-metrics-and-traces/break.sh`. It makes `~/code/broken33`. Run the tests as it says.

**What Tom reports:** "Since the new version, Prometheus needs 9 GB of memory. And the graph for guests in the shop only ever rises, now there are 41,000 supposedly. We have 30 chairs."

All tests must be green.

<details>
<summary>Solution</summary>

1. The label `path` gets `r.URL.Path`. Each order number makes a new series. Use `r.Pattern`, and read it **after** `ServeHTTP`, because only the mux sets it.
2. `guests.Dec()` is not reached if the handler returns early. Put `defer guests.Dec()` directly after `Inc()`.
3. The duration is measured in milliseconds, but the name says `_seconds`. So everything lies in the highest drawer. `time.Since(start).Seconds()`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which kind fits for "errors since the start"?
+ Counter
- Gauge
- Histogram
! It only goes up.

? Which kind do you need for p99? Type it.
= histogram
! It counts into drawers.

? Which label is dangerous?
- status
- method
+ order number
! Each value makes a new time series.

? In which unit does one measure durations for Prometheus?
- Milliseconds
+ Seconds
- Nanoseconds
! Always basic units: seconds and bytes.

? The three RED numbers are rate, errors and ...? Type it.
= duration
! They describe a service from the outside.

? Your p99 is a dead straight line at the value of the highest limit. What is true?
- Everything is fine
+ The true value is higher
- Prometheus is broken
! What lies in the last drawer has no upper limit.

? What must you never forget after `tracer.Start`? Type the call.
= span.End()
! With `defer`. Otherwise the span is never sent.

? How does the second service learn the number of the trace?
+ From the header `traceparent`
- From Prometheus
- From the clock
! It needs a propagator and the same context.

? Who fetches the metrics?
- The program sends them
+ Prometheus comes and reads `/metrics`
- Grafana
! If it can't, that's an alarm too.

? What is the right order when searching?
- Log, trace, metric
+ Metric, trace, log
- Always only the log
! That something is wrong, where, and why.
```

## Common mistakes

- **Looking at averages.**
- **Labels from outside.** Also the method: `GET`, `POST`, and somebody sends `FOOBAR17`. Translate unknown ones to `other`.
- **A gauge that is set in several places** and at some point no longer fits. Better `GaugeFunc` which asks for the truth.
- **A span for each small function.** Traces should show borders: network, database, large pieces of work.
- **`/metrics` open to the world.** It tells your routes, versions and numbers. Put it on an inner port.

## In production

- **Promise something (SLO):** "99 percent of orders in less than 500 ms, over 30 days." Then there is an honest answer to "is it slow?", and an alarm that is worth getting up for.
- **Set series to zero at the start:** `orders.WithLabelValues("sold_out")` without `Inc`. Otherwise the series does not exist before the first error, and `rate` misses the very first jump.
- **The exporter must not harm the service.** The batcher throws spans away if the collector is gone. Exactly right.
- **Attributes by standard names** (semantic conventions): `http.request.method`, `db.system.name`. Then finished views work.

## The same idea in other languages

- **[Python](/programming/python/21-logging/):** `prometheus_client` has the same three kinds, and OpenTelemetry can hook itself into FastAPI or Django without a change to the code.
- **[Rust](/programming/rust/40-observability/):** the crates `metrics` and `tracing`. There, `tracing` is log and span in one.
- **Java:** Micrometer, and an agent that instruments a running program from outside.

## Oral questions

1. *Counter, gauge, histogram: when which?* Strong answer: only up, up and down, distribution, `rate`, percentile, examples. ([Basics](#the-basics-first))
2. *What is cardinality, and why is it dangerous?* Strong answer: product of the label values, memory, never from outside, pattern instead of path. ([Labels](#labels-and-the-explosion))
3. *Why p99 and not the average?* Strong answer: hides the slow ones, nobody experiences it, drawers, no average of percentiles. ([Histograms](#histograms-and-where-p99-comes-from))
4. *How does a trace go through several services?* Strong answer: span in the context, `traceparent`, propagator, instrumented client and server, sampling. ([From one to the next](#from-one-service-to-the-next))
5. *An alarm comes. How do you go about it?* Strong answer: metric since when and for whom, version, route, trace, log, number afterwards. ([It feels slow](#worked-example-it-feels-slow))

## Cheat sheet

| Task | Code |
| --- | --- |
| Counter | `promauto.With(reg).NewCounterVec(opts, []string{"result"})` |
| Count | `c.WithLabelValues("ok").Inc()` |
| Gauge | `g.Set(3)`, `g.Inc()`, `g.Dec()`, `NewGaugeFunc` |
| Histogram | `h.Observe(time.Since(start).Seconds())` |
| Page | `mux.Handle("GET /metrics", promhttp.HandlerFor(reg, promhttp.HandlerOpts{}))` |
| p99 | `histogram_quantile(0.99, sum by (le) (rate(x_bucket[5m])))` |
| Error rate | `sum(rate(x_count{status=~"5.."}[5m])) / sum(rate(x_count[5m]))` |
| Span | `ctx, span := tracer.Start(ctx, "cook"); defer span.End()` |
| Error in a span | `span.RecordError(err); span.SetStatus(codes.Error, "...")` |
| Client, server | `otelhttp.NewTransport(t)`, `otelhttp.NewHandler(h, "shop")` |

## Primary sources

- [Prometheus: metric types](https://prometheus.io/docs/concepts/metric_types/), [naming](https://prometheus.io/docs/practices/naming/), [histograms](https://prometheus.io/docs/practices/histograms/)
- [client_golang](https://pkg.go.dev/github.com/prometheus/client_golang/prometheus)
- [OpenTelemetry for Go](https://opentelemetry.io/docs/languages/go/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [The RED method](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/)

```next
On Wednesday, Mira opens her account. 11,000 orders, 90 milliseconds. "Did you do something?" she writes. You send her a graph with a cliff in it.
The shop tells you now how it is. The coffee machine in the harbour tells nothing. It has a little web page from 2014 with some numbers, and yesterday it stood still for two hours before anybody noticed. How do you teach a machine to speak that you may not change?
/programming/go/34-project-exporter/ | Project: metrics exporter
```
