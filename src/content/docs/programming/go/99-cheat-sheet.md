---
title: Go cheat sheet
description: The most useful lines of all Go pages, by task. Commands, language, concurrency, services, performance and cloud native tools.
sidebar:
  label: Cheat sheet
  order: 99
---

*For Go 1.27. Each heading links to the page that explains it.*

## Every day

```text
go run .                          start the program in this directory
go build -o NAME .                build it
go test ./...                     test everything
go test -race -count 1 ./...      with the race detector, without the memory of old results
go test -run 'TestX/case' -v .    only this one
go vet ./...                      look for typical faults
gofmt -l .                        which files are not tidy?
go mod tidy                       put go.mod and go.sum in order
go doc strings.Cut                read the documentation here
```

## [Modules](/programming/go/13-packages-and-modules/)

| Task | Command |
| --- | --- |
| Begin | `go mod init example.com/shop` |
| Fetch a certain version | `go get MODULE@v1.2.3` |
| What is out of date? | `go list -m -u all` |
| Why is it here? | `go mod why -m MODULE` |
| Try out a change next door | `go work init . ../other` |
| Private modules | `GOPRIVATE=git.example.com/*` |
| Known holes that concern us | `govulncheck ./...` |
| What is in the finished program? | `go version -m PROGRAM` |

## [Values](/programming/go/02-values-and-types/) and [printing](/programming/go/02-values-and-types/#print-with-a-pattern-printf)

| Pattern | Shows |
| --- | --- |
| `%v`, `%+v`, `%#v` | the value, with field names, as Go code |
| `%T` | the type |
| `%q` | text in quotes, with signs that one can't see |
| `%d`, `%x`, `%08b` | number, hexadecimal, 8 bits |
| `%.2f`, `%8.2f` | two places, 8 wide |
| `%-10s` | 10 wide, to the left |
| `%w` | an error, only in `fmt.Errorf` |

## [Slices](/programming/go/05-slices/) and [maps](/programming/go/06-maps/)

| Task | Code |
| --- | --- |
| Reserve space | `make([]T, 0, n)` |
| Append | `s = append(s, x)` |
| A separate copy | `slices.Clone(s)`, `maps.Clone(m)` |
| Cut without a shared rest | `s[:n:n]` |
| Sort by a field | `slices.SortFunc(s, func(a, b T) int { return cmp.Compare(a.N, b.N) })` |
| Several criteria | `cmp.Or(cmp.Compare(...), cmp.Compare(...))` |
| Search, contains | `slices.Index(s, x)`, `slices.Contains(s, x)` |
| Delete by a rule | `s = slices.DeleteFunc(s, func(x T) bool {...})` |
| Is it in the map? | `v, ok := m[k]` |
| Keys in order | `slices.Sorted(maps.Keys(m))` |
| A set | `map[string]bool` |

## [Text](/programming/go/07-strings/)

| Task | Code |
| --- | --- |
| Cut at the first sign | `before, after, ok := strings.Cut(s, "=")` |
| Words | `strings.Fields(s)` |
| Build | `var b strings.Builder; b.WriteString(...)` |
| Number from text and back | `strconv.Atoi(s)`, `strconv.Itoa(n)` |
| Letters, not bytes | `for _, r := range s`, `utf8.RuneCountInString(s)` |
| Expression, only once | `var re = regexp.MustCompile(...)` as a package variable |

## [Errors](/programming/go/11-errors/)

```go norun
if err != nil {
	return fmt.Errorf("read %s: %w", name, err)
}
if errors.Is(err, fs.ErrNotExist) { /* this one */ }
if e, ok := errors.AsType[*fs.PathError](err); ok { /* e.Path */ }
err = errors.Join(err1, err2)
```

## [Interfaces](/programming/go/10-interfaces/), [generics](/programming/go/12-generics/), [iterators](/programming/go/14-iterators/)

| Task | Code |
| --- | --- |
| Look inside | `t, ok := x.(T)`, `switch t := x.(type)` |
| Does it fit? (when building) | `var _ io.Reader = (*T)(nil)` |
| Function for several types | `func Max[T cmp.Ordered](a, b T) T` |
| Only what can be compared | `[K comparable, V any]` |
| Sequence | `func(yield func(T) bool)`, type `iter.Seq[T]` |

## [Tests](/programming/go/16-testing/) and [measuring](/programming/go/17-benchmarks-and-fuzzing/)

| Task | How |
| --- | --- |
| Cases | `t.Run(c.name, func(t *testing.T) {...})` |
| Help function | `t.Helper()` in its first line |
| Tidy up | `t.Cleanup(f)`, `t.TempDir()`, `t.Context()` |
| Artificial clock | `synctest.Test(t, func(t *testing.T) {...})` |
| HTTP without a network | `httptest.NewRecorder()`, `httptest.NewServer(h)` |
| Coverage | `go test -coverprofile=c.out ./... && go tool cover -html=c.out` |
| Benchmark | `for b.Loop() {...}`, `go test -bench . -benchmem -count 10` |
| Compare | `benchstat old.txt new.txt` |
| Fuzzing | `go test -fuzz FuzzX -fuzztime 30s` |
| Is it unreliable? | `go test -race -count 200 -run TestX` |

## [Finding faults](/programming/go/19-debugging/)

| Task | How |
| --- | --- |
| Debugger | `dlv debug`, `dlv test`, `dlv attach PID` |
| In it | `break main.go:42`, `continue`, `next`, `step`, `print x`, `bt`, `goroutines` |
| All stacks now | `kill -QUIT PID` (ends the program) |
| Since when? | `git bisect run go test ./...` |

## [Goroutines](/programming/go/20-goroutines/), [channels](/programming/go/21-channels/), [locks](/programming/go/22-shared-memory/)

```go norun
var wg sync.WaitGroup
for _, x := range all {
	wg.Go(func() { work(x) })
}
wg.Wait()

g, ctx := errgroup.WithContext(ctx)
g.SetLimit(10)
g.Go(func() error { return fetch(ctx, url) })
err := g.Wait()

select {
case v := <-ch:
case <-time.After(time.Second):
case <-ctx.Done():
}
```

| Channel is | Send | Receive | Close |
| --- | --- | --- | --- |
| open | waits if full | waits if empty | fine |
| closed | panic | first the rest of the buffer, then at once zero value, `ok` false | panic |
| nil | waits forever | waits forever | panic |

| Task | Code |
| --- | --- |
| State for several | `mu.Lock(); defer mu.Unlock()` |
| A counter | `atomic.Int64`, `Add`, `Load` |
| Only once | `sync.OnceValue(f)` |
| Room for one, against leaks | `make(chan T, 1)` |

## [Context](/programming/go/23-context/)

| Task | Code |
| --- | --- |
| Time limit | `ctx, cancel := context.WithTimeout(ctx, 2*time.Second); defer cancel()` |
| Ctrl+C and SIGTERM | `signal.NotifyContext(ctx, os.Interrupt, syscall.SIGTERM)` |
| Why was it stopped? | `context.Cause(ctx)` |
| Must go on all the same | `context.WithoutCancel(ctx)` |

## [Files and JSON](/programming/go/28-files-and-json/)

| Task | Code |
| --- | --- |
| Small file | `os.ReadFile`, `os.WriteFile` |
| Line by line | `sc := bufio.NewScanner(f); for sc.Scan() {...}; sc.Err()` |
| Never half | temporary file, `Sync`, `Close`, `os.Rename` |
| Names from outside | `root, err := os.OpenRoot(dir)`, `root.Open(name)` |
| JSON as a stream | `json.NewDecoder(r)`, `DisallowUnknownFields()` |
| Tags | `json:"name,omitzero"`, `json:"-"` |

## [HTTP client](/programming/go/29-http-clients/) and [server](/programming/go/30-http-servers/)

```go norun
client := &http.Client{Timeout: 10 * time.Second} // once, for all
req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
resp, err := client.Do(req)
if err != nil {
	return err
}
defer resp.Body.Close()
if resp.StatusCode != http.StatusOK {
	return fmt.Errorf("%s: %s", url, resp.Status)
}

mux.HandleFunc("GET /orders/{id}", func(w http.ResponseWriter, r *http.Request) {
	id := r.PathValue("id")
	fmt.Fprintln(w, id)
})
srv := &http.Server{Addr: ":8080", Handler: mux, ReadHeaderTimeout: 5 * time.Second}
```

## [Databases](/programming/go/32-databases/)

| Task | Code |
| --- | --- |
| One row | `db.QueryRowContext(ctx, "... WHERE id = $1", id).Scan(&x)`, then `sql.ErrNoRows` |
| Several | `defer rows.Close()`, `for rows.Next()`, `rows.Err()` |
| All or nothing | `tx, err := db.BeginTx(ctx, nil); defer tx.Rollback(); ...; tx.Commit()` |
| Pool | `SetMaxOpenConns`, `SetMaxIdleConns`, `SetConnMaxLifetime`, `db.Stats()` |

## [Logs](/programming/go/19-debugging/), [metrics and traces](/programming/go/33-metrics-and-traces/)

| Question | Query |
| --- | --- |
| Requests per second | `sum(rate(http_request_duration_seconds_count[5m]))` |
| p99 | `histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))` |
| Leak? | `go_goroutines`, `go_memstats_heap_inuse_bytes` |

`slog.InfoContext(ctx, "order saved", "number", n)`: fixed text, the changing parts as fields.

## [Performance](/programming/go/38-profiling/)

| Question | How |
| --- | --- |
| What does the CPU do? | `go tool pprof -http :0 'http://localhost:6060/debug/pprof/profile?seconds=30'` |
| Who holds the memory? | `.../debug/pprof/heap`, compare two with `-diff_base` |
| Who allocates? | `go tool pprof -sample_index=alloc_space .../heap` |
| Where do they all stand? | `curl 'localhost:6060/debug/pprof/goroutine?debug=2'` |
| Who waits for locks? | `runtime.SetMutexProfileFraction(100)`, then `.../mutex` |
| Everything, to the microsecond | `curl -o t '.../debug/pprof/trace?seconds=5'`, `go tool trace t` |
| Why on the heap? | `go build -gcflags=-m .` |
| In the container | `GOMEMLIMIT` at 80 to 90% of the limit |
| Let the compiler learn | a CPU profile as `default.pgo` next to `main.go` |

## Complex systems: the sentences to remember

| Subject | Sentence |
| --- | --- |
| [Protocol](/programming/go/40-network-protocols/) | TCP has no messages: length in front, limit before `make`, `io.ReadFull` |
| [Storage](/programming/go/41-storage-engine/) | First the journal and `fsync`, then "ok" |
| [Queue](/programming/go/42-message-queue/) | Deliver at least once, process so that twice does no harm |
| [Balancer](/programming/go/43-load-balancer/) | Distribute, measure real errors, refuse in good time |
| [Consensus](/programming/go/44-consensus/) | Two majorities always overlap |
| [Scheduler](/programming/go/45-job-scheduler/) | A lease without a fencing number is a hope |
| [Controller](/programming/go/48-controllers/) | Compare states, don't believe events |
| [Provider](/programming/go/49-terraform-providers/) | Only a real 404 means "gone" |

## [Release](/programming/go/46-releasing/)

```text
CGO_ENABLED=0 go build -trimpath -ldflags="-s -w -X main.version=v1.2.3" -o shop .
GOOS=linux GOARCH=arm64 go build .
go tool dist list                 all systems that are possible
```

```dockerfile
FROM golang:1.27 AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -o /shop .

FROM gcr.io/distroless/static:nonroot
COPY --from=build /shop /shop
ENTRYPOINT ["/shop"]
```

## [Kubernetes](/programming/go/47-kubernetes-client/) and [controllers](/programming/go/48-controllers/)

| Task | Code |
| --- | --- |
| Conflict | `retry.RetryOnConflict(retry.DefaultRetry, func() error { /* Get, change, Update */ })` |
| Deleted is fine | `client.IgnoreNotFound(err)` |
| Make it so | `controllerutil.CreateOrUpdate(ctx, c, obj, func() error {...})` |
| Belongs to | `controllerutil.SetControllerReference(owner, obj, scheme)` |
| Look again later | `ctrl.Result{RequeueAfter: time.Minute}` |
| Real API server in the test | `envtest`, `setup-envtest use -p path` |

## [Reading foreign code](/programming/go/50-reading-large-projects/)

| Task | Command |
| --- | --- |
| From the message to the place | `grep -rn --include='*.go' 'fixed words' .` |
| Who calls it? | `gopls call_hierarchy FILE:LINE:COLUMN` |
| Who really calls it? | `dlv test PACKAGE -- -test.run NAME`, `break`, `bt` |
| Why is it like that? | `git log -S 'text'`, `git blame -L 10,20 FILE` |
