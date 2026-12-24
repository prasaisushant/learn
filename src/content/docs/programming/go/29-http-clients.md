---
title: HTTP clients
description: Ask other services without hanging, without leaking connections and without making their bad day worse. Timeouts, connections, retries and tests.
sidebar:
  label: HTTP clients
  order: 29
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 100 minutes with the exercises.*

```story
On Friday at noon, the web shop stands still. No error in the log. No load. The program just sits there.
You look at the [goroutines](/programming/go/25-concurrency-faults/): 412 of them, all at the same place, all waiting for the supplier's server. That one has accepted each connection, kindly, and then said nothing more. Since 11:52.
How long does Go wait for an answer if you don't say anything about it? You look it up. You read the sentence twice.
```

```guess
? `http.Get(url)`: the server accepts the connection and never answers. After how long does Go give up?
- After 30 seconds
- After 2 minutes
+ Never
! The normal client has no time limit at all. "A Timeout of zero means no timeout," says the documentation. It is the most expensive default in the whole library.
```

## The basics first

```go title="ask29/main.go"
package main

import (
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"time"
)

func main() {
	// A small server for trying things out, inside the program.
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/price/latte" {
			http.Error(w, "no such thing", http.StatusNotFound)
			return
		}
		fmt.Fprint(w, "450")
	}))
	defer srv.Close()

	client := &http.Client{Timeout: 5 * time.Second}

	for _, path := range []string{"/price/latte", "/price/moon"} {
		resp, err := client.Get(srv.URL + path)
		if err != nil {
			fmt.Println("no answer:", err)
			continue
		}
		body, err := io.ReadAll(resp.Body)
		resp.Body.Close()
		fmt.Printf("%d %q %v\n", resp.StatusCode, body, err)
	}
}
```

```text
200 "450" <nil>
404 "no such thing\n" <nil>
```

(The small server is one function. It's called for each request: `r` is the question, and what you write into `w` is the answer. The [next lesson](/programming/go/30-http-servers/) is about it. Here, look at the lower half.)

Four rules are in these few lines:

1. **Make your own client with a `Timeout`.** Never `http.Get`, which uses the client without a limit.
2. **`err` only says: no answer came.** A 404 or 500 **is** an answer, `err` is `nil`. You must look at `resp.StatusCode` yourself.
3. **`resp.Body` is a stream.** The answer is not yet there completely when `Get` returns. It comes while you read, and that can fail too.
4. **Close the body, always.** Otherwise the connection remains occupied.

```scene
title One question
y laptop 0,0.5 "your client" "Timeout 5 s"
d book 40,0 "DNS" "name to address"
s server 100,0.5 "supplier" ":443"
step First, the name: which address does the supplier have? | y>d "name?" gray; d>y "address" gray | hi d
step Then the connection, and the encryption on top. Several trips back and forth. | y>s "connect, TLS" orange | hi s
step Now the question. The server thinks. | y>s "GET /price" blue | hi s
step First comes the head with the status, then the body in pieces. The 5 seconds are for everything together. | s>y "200, body..." green | hi y
```

:::tip[First visit?]
The four rules are the most important thing. Then read [the well-behaved client](#worked-example-a-client-for-the-supplier): you can copy it for almost every API.
:::

## Why this matters

Your service depends on others, and one of them always has a bad day. How you ask decides whether that is **their** bad day or yours too. No limit: you hang with them. Retrying without thinking: you give them the rest. A forgotten `Close`: at some point, you have 28,000 open connections and a "too many open files".

## Objectives

After this page you can:

- set time limits for each part of a request
- send JSON, headers and parameters, and read answers safely
- use connections again and see whether it works
- retry only where it is allowed, and politely
- write a client for an API that others like to use, with tests
- talk to servers with a company certificate or through a proxy

## Prerequisites

- [Context](/programming/go/23-context/)
- [Files, JSON and YAML](/programming/go/28-files-and-json/)
- [Patterns](/programming/go/24-patterns/): retry with backoff

## Mental model

```mermaid
flowchart LR
  A["your code"] --> C["http.Client: timeout, redirects, cookies"]
  C --> R["http.RoundTripper: one question, one answer"]
  R --> P["pool of open connections"]
  P --> S1["supplier"]
  P --> S2["bank"]
```

The **Client** is the friendly front. Behind it stands the **Transport**, which is a `RoundTripper`. It keeps open connections for the next question. Therefore: **one client for the whole program**, made at the start. It may be used by all goroutines at the same time. The connections belong to the Transport: a new Transport for each request throws the open connections away each time. (Clients without a `Transport` field all share `http.DefaultTransport`.)

## In depth

### Build a request

```go title="build/main.go"
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"time"
)

func main() {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		fmt.Fprintf(w, "%s %s\n%s\n%s", r.Method, r.URL, r.Header.Get("Content-Type"), body)
	}))
	defer srv.Close()

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	q := url.Values{}
	q.Set("branch", "harbour & market")
	q.Set("fast", "yes")
	body, err := json.Marshal(map[string]int{"latte": 2})
	if err != nil {
		fmt.Println(err)
		return
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, srv.URL+"/orders?"+q.Encode(), bytes.NewReader(body))
	if err != nil {
		fmt.Println(err)
		return
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Accept", "application/json")

	client := &http.Client{Timeout: 5 * time.Second}
	resp, err := client.Do(req)
	if err != nil {
		fmt.Println(err)
		return
	}
	defer resp.Body.Close()
	answer, err := io.ReadAll(resp.Body)
	fmt.Println(string(answer), err)
}
```

```text
POST /orders?branch=harbour+%26+market&fast=yes
application/json
{"latte":2} <nil>
```

- **`url.Values` with `Encode()`** makes sure that a `&` in a name does not become a new parameter. Never glue parameters together with `+`. For a part of the **path**, take `url.JoinPath` or `url.PathEscape`. (It also sorts them by name.)

**Two ways to add a path, and one surprises:**

```go title="paths/main.go"
package main

import (
	"fmt"
	"net/http"
	"net/url"
)

func main() {
	for _, s := range []string{"https://api.example.com/v2", "https://api.example.com/v2/"} {
		base, _ := url.Parse(s)
		link, _ := base.Parse("users") // like a link on a web page
		fmt.Println(link, "|", base.JoinPath("users"))
	}

	h := http.Header{}
	h.Set("x-request-id", "7f3a")
	h.Add("Accept", "application/json")
	h.Add("Accept", "text/plain")
	fmt.Println(h.Get("X-REQUEST-ID"), h.Values("accept"), h.Get("accept"))
	fmt.Println(h)
	fmt.Println(h["x-request-id"] == nil)
}
```

```text
https://api.example.com/users | https://api.example.com/v2/users
https://api.example.com/v2/users | https://api.example.com/v2/users
7f3a [application/json text/plain] application/json
map[Accept:[application/json text/plain] X-Request-Id:[7f3a]]
true
```

- `base.Parse` works like a browser: without a `/` at the end, `v2` counts as a file name and is **replaced**. `JoinPath` always appends. For interfaces, take `JoinPath`.
- **Headers:** `Set` replaces, `Add` puts one more beside it, `Get` gives the first (or `""`), `Values` all. These methods don't care about large and small letters, because they always translate into the same form: `X-Request-Id`. If you reach directly into the map with `h["x-request-id"]`, you find nothing.
- **`NewRequestWithContext`**: if [the guest leaves](/programming/go/23-context/), the request ends too.

### Limits for each part

One big limit for everything is good. But a download of 2 GB needs an hour, and yet a dead server should be noticed after 3 seconds. For that, each part has a limit of its own:

```boxes
title Which limit covers which part?
row parts
seg connect | | blue | 2
seg TLS | | purple | 2
seg server thinks | | orange | 3
seg read the body | | green | 5
row Transport: Dialer.Timeout, TLSHandshakeTimeout, ResponseHeaderTimeout
seg Dialer | | blue | 2
seg TLS | | purple | 2
seg ResponseHeader | | orange | 3
seg nothing | | gray | 5
row Client.Timeout or the context
seg everything together, also reading the body | | red | 12
```

```go title="limits/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"time"
)

func newTransport() *http.Transport {
	t := http.DefaultTransport.(*http.Transport).Clone()
	t.DialContext = (&net.Dialer{Timeout: 2 * time.Second}).DialContext
	t.TLSHandshakeTimeout = 3 * time.Second
	t.ResponseHeaderTimeout = 100 * time.Millisecond
	t.MaxIdleConnsPerHost = 20
	return t
}

func main() {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/thinks" {
			time.Sleep(300 * time.Millisecond)
			return
		}
		fmt.Fprint(w, "first half, ")
		w.(http.Flusher).Flush()
		time.Sleep(300 * time.Millisecond)
		fmt.Fprint(w, "second half")
	}))
	defer srv.Close()

	get := func(c *http.Client, path string) {
		resp, err := c.Get(srv.URL + path)
		if err != nil {
			var nerr net.Error
			fmt.Println("no head:", errors.As(err, &nerr) && nerr.Timeout())
			return
		}
		defer resp.Body.Close()
		b, err := io.ReadAll(resp.Body)
		fmt.Printf("%q %v\n", b, errors.Is(err, context.DeadlineExceeded))
	}
	get(&http.Client{Transport: newTransport()}, "/thinks")
	get(&http.Client{Transport: newTransport()}, "/slow-body")
	get(&http.Client{Transport: newTransport(), Timeout: 150 * time.Millisecond}, "/slow-body")
}
```

```text
no head: true
"first half, second half" false
"first half, " true
```

Look at the third case: the head came, `err` was `nil`, and only **reading** ran into the limit. You have half an answer. So the error of `io.ReadAll` or of the decoder must be checked as well.

- **`Flush()`** in the server sends the head and the first half at once. Without it, a server collects small answers until the end. (`w.(http.Flusher)` asks: can this writer do that?)
- **`Clone()` of the normal transport** keeps its good settings (HTTP/2, proxy from the environment) and changes only yours. An empty `&http.Transport{}` has nearly no limits.
- **`net.Error` with `Timeout()`** tells you: it was the time, wherever it ran out.

- **`MaxConnsPerHost`** (not set above) limits the connections to one host. Further requests wait until one is free.
- **Redirects** are followed by the client itself, up to 10. After 301, 302 and 303, a `POST` becomes a `GET` without a body, after 307 and 308, it stays what it was. If you want to see the redirect yourself: `CheckRedirect: func(req *http.Request, via []*http.Request) error { return http.ErrUseLastResponse }`, a field of `http.Client`. (`req` is the next request, `via` the ones before.)
- **TLS:** the client accepts 1.2 and 1.3. Stricter: `TLSClientConfig: &tls.Config{MinVersion: tls.VersionTLS13}`.

### Use connections again

Opening an encrypted connection costs several trips. To a server 100 ms away, that is 300 ms before the first question. So the transport keeps connections open. How well does that work? Count it:

```go title="reuse/main.go"
package main

import (
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"sync"
	"sync/atomic"
)

func measure(perHost, rounds, atOnce int) int64 {
	var opened atomic.Int64
	srv := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, "450")
	}))
	srv.Config.ConnState = func(_ net.Conn, s http.ConnState) {
		if s == http.StateNew {
			opened.Add(1)
		}
	}
	srv.Start()
	defer srv.Close()

	t := http.DefaultTransport.(*http.Transport).Clone()
	t.MaxIdleConnsPerHost = perHost
	c := &http.Client{Transport: t}
	for range rounds {
		var wg sync.WaitGroup
		for range atOnce {
			wg.Go(func() {
				resp, err := c.Get(srv.URL)
				if err != nil {
					return
				}
				io.Copy(io.Discard, resp.Body)
				resp.Body.Close()
			})
		}
		wg.Wait()
	}
	return opened.Load()
}

func main() {
	fmt.Println("one after the other:      ", measure(0, 100, 1), "connections")
	fmt.Println("50 at once, default:      ", measure(0, 100, 50), "connections")
	fmt.Println("50 at once, room for 50:  ", measure(50, 100, 50), "connections")
}
```

```text title="Example run"
one after the other:       1 connections
50 at once, default:       4344 connections
50 at once, room for 50:   50 connections
```

How the example counts: the server calls `ConnState` at each change of a connection, and `StateNew` means "just opened". This must be set before the start, hence `NewUnstartedServer`. And `measure(0, ...)` means "take the default".

The default is **2 idle connections per server** (`DefaultMaxIdleConnsPerHost`). If 50 goroutines ask the same service, 48 connections are closed again after each round, and opened again for the next. Under load, you see thousands of sockets in the state `TIME_WAIT`. **If your program talks a lot to a few services, raise `MaxIdleConnsPerHost`** to about the number of goroutines that ask at the same time. There is a second limit, `MaxIdleConns`, for all servers **together**. In the normal transport and its clone, it is 100. If you go above that for one server, raise both, or the rest is closed again. (0 means "no limit" here.)

And **read the body to the end**. A connection can only be used again if the old answer is through. Since Go 1.27, `Close` reads a small rest for you with HTTP/1. A large rest still costs the connection. Older programs do it by hand: `io.Copy(io.Discard, resp.Body)`.

### Look inside: where does the time go?

"The supplier is slow." Is it the name, the way or the server? `httptrace` calls you at each station:

```go title="trace29/main.go"
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"net/http/httptrace"
	"time"
)

func main() {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(50 * time.Millisecond)
	}))
	defer srv.Close()

	for range 2 {
		start := time.Now()
		var sent time.Duration
		trace := &httptrace.ClientTrace{
			GotConn:      func(i httptrace.GotConnInfo) { fmt.Println("connection used again:", i.Reused) },
			WroteRequest: func(httptrace.WroteRequestInfo) { sent = time.Since(start) },
			GotFirstResponseByte: func() {
				fmt.Println("server thought for", (time.Since(start) - sent).Round(10*time.Millisecond))
			},
		}
		req, err := http.NewRequest(http.MethodGet, srv.URL, nil)
		if err != nil {
			fmt.Println(err)
			return
		}
		req = req.WithContext(httptrace.WithClientTrace(req.Context(), trace))
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			fmt.Println(err)
			return
		}
		resp.Body.Close()
	}
}
```

```text
connection used again: false
server thought for 50ms
connection used again: true
server thought for 50ms
```

There are also `DNSStart`, `DNSDone`, `ConnectStart`, `TLSHandshakeDone` and others. From the shell, `curl -w` shows the same numbers.

### Retry, but only where it is allowed

You know [retry with backoff](/programming/go/24-patterns/#try-again-but-politely). With HTTP, one question comes first: **may I ask again at all?** If the answer to "order 50 kg of beans" is lost on the way back, was the order made?

| Case | Again? |
| --- | --- |
| `GET`, `HEAD`, `PUT`, `DELETE` | yes: doing it twice has the same effect as once (**idempotent**) |
| `POST` | only with a key that the server uses to recognise the second one |
| 429 Too Many Requests, 503 Service Unavailable | yes, later. Look at the header `Retry-After` |
| 500, 502, 504 | yes, if idempotent |
| 400, 401, 403, 404, 422 | no. The answer will be the same |
| connection refused | yes: the request never arrived |
| timeout | nobody knows whether it was done |

For `POST`, many APIs accept a header such as `Idempotency-Key` with a random value. You choose the key **once per order**, not once per attempt. How the server deals with it, you will build in [A message queue](/programming/go/42-message-queue/).

### Things that all requests need: your own `RoundTripper`

Login token, request number, log, metrics: don't write it into 30 functions. A `RoundTripper` is an interface with one method. Wrap the real one:

```go title="wrap/main.go"
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"time"
)

type roundTripper func(*http.Request) (*http.Response, error)

func (f roundTripper) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }

func withToken(next http.RoundTripper, token string) http.RoundTripper {
	return roundTripper(func(r *http.Request) (*http.Response, error) {
		r = r.Clone(r.Context()) // the request belongs to the caller, don't change it
		r.Header.Set("Authorization", "Bearer "+token)
		return next.RoundTrip(r)
	})
}

func withLog(next http.RoundTripper) http.RoundTripper {
	return roundTripper(func(r *http.Request) (*http.Response, error) {
		start := time.Now()
		resp, err := next.RoundTrip(r)
		status := 0
		if err == nil {
			status = resp.StatusCode
		}
		fmt.Fprintln(os.Stdout, r.Method, r.URL.Path, status, time.Since(start) < time.Second)
		return resp, err
	})
}

func main() {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer beans" {
			w.WriteHeader(http.StatusUnauthorized)
		}
	}))
	defer srv.Close()

	c := &http.Client{Transport: withLog(withToken(http.DefaultTransport, "beans"))}
	for _, p := range []string{"/stock", "/prices"} {
		if resp, err := c.Get(srv.URL + p); err == nil {
			resp.Body.Close()
		}
	}
}
```

```text
GET /stock 200 true
GET /prices 200 true
```

The parts are put into each other like the readers in the last lesson. In production, the parts for metrics and [traces](/programming/go/33-metrics-and-traces/) are added in the same way.

One danger: this puts the token on **every** request of the client, also if a redirect leads to a foreign server. The normal client drops `Authorization` when it is redirected to another domain. Your wrapper does not. So check `r.URL.Host` before you give away the token.

### Certificates and proxies

- **A proxy** is taken from the variables `HTTPS_PROXY`, `HTTP_PROXY` and `NO_PROXY`, if you use the normal transport or its clone.
- **A certificate authority of your own company**: read its file and add it. This is how a message like `x509: certificate signed by unknown authority` is really solved:

```go title="ca/main.go"
package main

import (
	"crypto/tls"
	"crypto/x509"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/httptest"
)

func main() {
	log.SetOutput(io.Discard) // the server logs that we refused it
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {}))
	defer srv.Close()

	_, err := http.Get(srv.URL)
	var unknown x509.UnknownAuthorityError
	fmt.Println("unknown authority:", errors.As(err, &unknown))

	pool, err := x509.SystemCertPool()
	if err != nil {
		fmt.Println(err)
		return
	}
	pool.AddCert(srv.Certificate()) // from a file: ok := pool.AppendCertsFromPEM(data)
	t := http.DefaultTransport.(*http.Transport).Clone()
	t.TLSClientConfig = &tls.Config{RootCAs: pool}
	resp, err := (&http.Client{Transport: t}).Get(srv.URL)
	if err != nil {
		fmt.Println(err)
		return
	}
	resp.Body.Close()
	fmt.Println("now:", resp.StatusCode)
}
```

```text
unknown authority: true
now: 200
```

`AppendCertsFromPEM` returns only a `bool`. `false` means: there was no usable certificate in the file. If you don't look, your program starts with an empty list, and every call fails with `signed by unknown authority`.

(Without the first line, the small server complains as well: `remote error: tls: bad certificate`. That is what the refusal looks like from the other side.)

**Never `InsecureSkipVerify: true`.** Then the connection is encrypted, but you don't know with whom. It is the envelope without looking at who takes it.

Go also reads `SSL_CERT_FILE` and `SSL_CERT_DIR`. In a container without certificates (an empty image, for example), this mistake appears too: then the whole list is missing.

## Worked example: a client for the supplier

Now everything together, the way you would write it for each API. **Which decisions are in it?**

```bash
mkdir -p ~/code/supplier && cd ~/code/supplier
go mod init example.com/supplier
cat > supplier.go <<'END'
// Package supplier talks to the API of the bean supplier.
package supplier

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math/rand/v2"
	"net/http"
	"net/url"
	"strconv"
	"time"
)

// ErrNotFound means that the supplier does not know this thing.
var ErrNotFound = errors.New("supplier: not found")

// StatusError is any other bad answer.
type StatusError struct {
	Code       int
	Body       string        // the beginning, for the log
	RetryAfter time.Duration // 0 if not given
}

func (e *StatusError) Error() string { return fmt.Sprintf("supplier: status %d: %q", e.Code, e.Body) }

type Client struct {
	Base     *url.URL
	HTTP     *http.Client
	Attempts int
	Pause    time.Duration
}

// New returns a client with sensible limits. base is, for example, "https://api.example.com/v1".
func New(base string) (*Client, error) {
	u, err := url.Parse(base)
	if err != nil {
		return nil, err
	}
	t := http.DefaultTransport.(*http.Transport).Clone()
	t.MaxIdleConnsPerHost = 20
	t.ResponseHeaderTimeout = 5 * time.Second
	return &Client{
		Base: u, Attempts: 3, Pause: 200 * time.Millisecond,
		HTTP: &http.Client{Transport: t, Timeout: 10 * time.Second},
	}, nil
}

type Price struct {
	Thing string `json:"thing"`
	Cents int    `json:"cents"`
}

// Price asks for the price of one thing.
func (c *Client) Price(ctx context.Context, thing string) (Price, error) {
	var p Price
	err := c.get(ctx, &p, "prices", thing)
	return p, err
}

// get asks with retries. That is allowed because GET changes nothing.
func (c *Client) get(ctx context.Context, into any, path ...string) error {
	for i := range path {
		path[i] = url.PathEscape(path[i])
	}
	u := c.Base.JoinPath(path...).String()
	pause := c.Pause
	for n := 1; ; n++ {
		err := c.once(ctx, u, into)
		if err == nil || n >= c.Attempts || !again(err) || ctx.Err() != nil {
			return err
		}
		wait := pause/2 + rand.N(pause) // half to one and a half times
		var se *StatusError
		if errors.As(err, &se) && se.RetryAfter > wait {
			if wait = se.RetryAfter; wait > 30*time.Second {
				return err // too long to wait here: the caller decides
			}
		}
		select {
		case <-time.After(wait):
		case <-ctx.Done():
			return errors.Join(ctx.Err(), err)
		}
		pause *= 2
	}
}

func again(err error) bool {
	if se, ok := errors.AsType[*StatusError](err); ok {
		return se.Code == http.StatusTooManyRequests || se.Code >= 500
	}
	return !errors.Is(err, ErrNotFound)
}

func (c *Client) once(ctx context.Context, u string, into any) error {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, u, nil)
	if err != nil {
		return err
	}
	req.Header.Set("Accept", "application/json")
	req.Header.Set("User-Agent", "blue-cup-shop/1.0")
	resp, err := c.HTTP.Do(req)
	if err != nil {
		return err // it already names method and address
	}
	defer resp.Body.Close()

	switch {
	case resp.StatusCode == http.StatusNotFound:
		return ErrNotFound
	case resp.StatusCode != http.StatusOK:
		b, _ := io.ReadAll(io.LimitReader(resp.Body, 200))
		sec, _ := strconv.Atoi(resp.Header.Get("Retry-After"))
		return &StatusError{Code: resp.StatusCode, Body: string(b), RetryAfter: time.Duration(sec) * time.Second}
	}
	if err := json.NewDecoder(io.LimitReader(resp.Body, 1<<20)).Decode(into); err != nil {
		return fmt.Errorf("supplier: read answer of %s: %w", u, err)
	}
	return nil
}
END
cat > supplier_test.go <<'END'
package supplier

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

// serve answers with the given statuses one after the other, and counts.
func serve(t *testing.T, calls *int, answers ...int) *Client {
	t.Helper()
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		code := answers[min(*calls, len(answers)-1)]
		*calls++
		w.WriteHeader(code)
		if code == 200 {
			fmt.Fprintf(w, `{"thing":%q,"cents":450,"new":"field"}`, r.URL.Path)
		}
	}))
	t.Cleanup(srv.Close)
	c, err := New(srv.URL + "/v1")
	if err != nil {
		t.Fatal(err)
	}
	c.Pause = time.Millisecond
	return c
}

func TestPrice(t *testing.T) {
	tests := []struct {
		name    string
		answers []int
		calls   int
		check   func(Price, error) bool
	}{
		{"works", []int{200}, 1, func(p Price, err error) bool { return err == nil && p.Cents == 450 }},
		{"works the third time", []int{503, 500, 200}, 3, func(p Price, err error) bool { return err == nil && p.Cents == 450 }},
		{"gives up", []int{500}, 3, func(_ Price, err error) bool {
			se, ok := errors.AsType[*StatusError](err)
			return ok && se.Code == 500
		}},
		{"not found is final", []int{404}, 1, func(_ Price, err error) bool { return errors.Is(err, ErrNotFound) }},
		{"our mistake is final", []int{400}, 1, func(_ Price, err error) bool { return err != nil }},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			calls := 0
			c := serve(t, &calls, tt.answers...)
			p, err := c.Price(t.Context(), "dark roast/1kg")
			if !tt.check(p, err) || calls != tt.calls {
				t.Errorf("%+v, %v after %d calls", p, err, calls)
			}
		})
	}
}

func TestStopsWithContext(t *testing.T) {
	calls := 0
	c := serve(t, &calls, 500)
	c.Pause = time.Hour
	ctx, cancel := context.WithTimeout(t.Context(), 50*time.Millisecond)
	defer cancel()
	_, err := c.Price(ctx, "latte")
	if !errors.Is(err, context.DeadlineExceeded) {
		t.Error(err)
	}
}
END
go vet . && go test -race -cover
```

```text title="Example run"
go: creating new go.mod: module example.com/supplier
PASS
coverage: 85.1% of statements
ok  	example.com/supplier	1.087s
```

**What a user of this package notices:**

- It gets errors it can work with: `ErrNotFound`, `*StatusError`. Nobody has to compare texts.
- Strange names like `dark roast/1kg` are escaped and don't become a new path. Three exceptions: an empty name, `.` and `..` stay as they are, and `JoinPath` removes them. If names come from outside, refuse these three first.
- Unknown fields in the answer don't matter. The supplier may grow.
- Everything that is read has an upper limit. A wild answer does not fill the memory.
- `HTTP`, `Attempts` and `Pause` are open, so tests and special cases can change them.
- `User-Agent` says who is asking. If you ever do nonsense, the other side can call you instead of locking you out.

## Demo lab: the friendly silent server

Time: 20 minutes. You rebuild Friday noon.

1. A server that accepts everything and says nothing. For that, you don't even need HTTP:

   ```bash
   mkdir -p ~/code/silent && cd ~/code/silent
   cat > main.go <<'END'
   package main

   import (
   	"flag"
   	"fmt"
   	"net"
   	"net/http"
   	"sync"
   	"time"
   )

   func main() {
   	limit := flag.Duration("limit", 0, "timeout of the client, 0 means none")
   	flag.Parse()

   	l, err := net.Listen("tcp", "127.0.0.1:0")
   	if err != nil {
   		fmt.Println(err)
   		return
   	}
   	go func() {
   		for {
   			if _, err := l.Accept(); err != nil { // and never a word
   				return
   			}
   		}
   	}()

   	c := &http.Client{Timeout: *limit}
   	var wg sync.WaitGroup
   	start := time.Now()
   	for i := range 3 {
   		wg.Go(func() {
   			_, err := c.Get("http://" + l.Addr().String())
   			if i == 0 {
   				fmt.Println(time.Since(start).Round(100*time.Millisecond), err != nil)
   			}
   		})
   	}
   	done := make(chan struct{})
   	go func() { wg.Wait(); close(done) }()
   	select {
   	case <-done:
   		fmt.Println("all ended")
   	case <-time.After(2 * time.Second):
   		fmt.Println("after 2 s, they are still waiting. And they will tomorrow.")
   	}
   }
   END
   go build -o silent main.go
   ./silent
   ./silent -limit 300ms
   ```

   ```text
   after 2 s, they are still waiting. And they will tomorrow.
   300ms true
   all ended
   ```

2. Print the error itself (`err` instead of `err != nil`) and read it. Which part ran out of time? In this case, the message says `(Client.Timeout exceeded while awaiting headers)`.

3. Search your own programs for `http.Get(`, `http.Post(` and `http.DefaultClient`:

   ```bash
   grep -rn 'http\.Get(\|http\.Post(\|http\.DefaultClient' ~/code --include='*.go' | wc -l
   ```

   In the examples of a course, that is fine. In a service, each hit is a future Friday.

## Exercises

**Recall**

1. The server answers 500. What is `err`?
2. How long does `http.Get` wait at most?
3. Why one client for the whole program?

**Apply**

4. Write a function that downloads a file of any size to the disk, with little memory and with a check of the status.
5. Ask three addresses at the same time and take the first good answer. The others should be stopped.
6. Extend the client by a method `Order` with `POST` and an `Idempotency-Key`.

**Troubleshoot**

7. `ss -tan | grep TIME-WAIT | wc -l` says 27,000 on the machine of your service. What do you suspect?
8. In a container: `x509: certificate signed by unknown authority`, on your laptop all is well. Why?
9. After some hours: `too many open files`. The code: `resp, err := c.Get(u); if resp.StatusCode != 200 { return errBad }; defer resp.Body.Close()`. Find two mistakes.

**Design**

10. Your service has 2 seconds in total and asks three others, one after the other. How do you spread the time and the retries?
11. All 20 instances of your service retry three times. What happens to the supplier when it is overloaded?
12. When do you take a finished library of the provider, when do you write the client yourself?

<details>
<summary>Solutions</summary>

1. `nil`. The status is in `resp.StatusCode`.
2. Without limit.
3. Its transport keeps the connections open for the next question. A new transport begins from zero.
4. `GET`, check the status, then `io.Copy(f, resp.Body)` into a temporary file, compare the number of bytes with `resp.ContentLength` if it is not -1, `Close`, `Rename`. No `Client.Timeout`, but `ResponseHeaderTimeout` and a context.
5. A context with `cancel`, a channel with room for three, three goroutines. Take the first result without an error, then `cancel()`. All three failed: return the errors joined.
6. The method takes the key as a parameter, or makes it once with `uuid.New()` before the loop, and sets the same header in each attempt. The body must be made new for each attempt: `bytes.NewReader(data)`.
7. Connections are not used again: `MaxIdleConnsPerHost` is 2 with many goroutines, a new transport per request, or bodies that are closed without being read.
8. In the image, the list of authorities is missing (package `ca-certificates`), or your company authority is only installed on your laptop.
9. `err` is not checked: if it is set, `resp` is `nil` and the program panics. And with a bad status, it returns **before** the `defer`, the body stays open.
10. A context of 2 s for all. In it, for example, 600 ms per question, and a retry only if enough time is left. Retry in one place only, not in each layer.
11. Up to four times the load, exactly when it is weakest (one try and three retries). Longer pauses with chance, a circuit breaker, a budget for retries, and respect `Retry-After`.
12. The library if it is maintained and you need much of it: login, signatures and pages are laborious. Your own if you need two calls and the library would bring 80 modules.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/29-http-clients/break.sh`. It makes `~/code/broken29`. Start it with `go run .` The suppliers in it are built into the program. Don't change `suppliers.go`.

**What Lena reports:** "The price check asks four suppliers. One of them sometimes hangs, and then we wait for ages. And for tea, it shows the price 0. We sold 40 pots for nothing."

It should end in less than a second and print:

```text
latte: 450
tea: status 500
cake: 520
mocha: no answer in time
```

<details>
<summary>Solution</summary>

1. `http.Get` has no limit. Make one client for all with `Timeout: 300 * time.Millisecond`, or a context.
2. The status is never looked at. For tea, a 500 comes with an error page in JSON (`{"error":"..."}`), the decoder finds no `cents`, and the result is 0. Check `resp.StatusCode` first.
3. They are asked one after the other. With a limit, this is already fast enough, but four goroutines (or `errgroup`) would be better.
4. `resp.Body` is never closed.
5. `main` says "no answer in time" for every error. Print `err` itself, and the friendly sentence only if `errors.As(err, &nerr) && nerr.Timeout()`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `client.Get` returns `err == nil`. What do you know?
- The status is 200
+ A head of an answer has arrived
- The whole body has arrived
! Status and body you must check yourself.

? What is the default timeout of `http.Get`?
- 30 seconds
+ There is none
- 2 minutes
! Make your own client with `Timeout`.

? Which field of the transport decides how many idle connections are kept per server? Type it.
= MaxIdleConnsPerHost
! The default is 2.

? Which method is **not** safe to repeat without thinking?
- GET
- PUT
+ POST
! It may create the order a second time.

? Status 429 comes with `Retry-After: 30`. What do you do?
- Ask again at once
+ Wait 30 seconds
- Never ask again
! The server tells you when it will be ready.

? What belongs after each successful request? Type the call.
= resp.Body.Close()
! With `defer`, directly after checking `err`.

? What makes `harbour & market` safe in an address?
+ `url.Values` with `Encode`
- Double quotes
- `strings.TrimSpace`
! It becomes `harbour+%26+market`.

? How do you add a token to all requests?
+ With an own `RoundTripper`
- With a global variable
- In the `Timeout`
! It is an interface with one method.

? What is wrong with `InsecureSkipVerify: true`?
- The connection is not encrypted
+ You don't know who is on the other side
- It is slower
! Add the right authority to the pool instead.

? With what do you test a client without the real server?
- With a `time.Sleep`
+ With `httptest.NewServer`
- Not at all
! A real little server on your own computer.
```

## Common mistakes

- **No timeout.** The classic.
- **`defer resp.Body.Close()` before the check of `err`.** If there is no answer, `resp` is `nil`: panic.
- **A new `http.Transport` for each request**, or a client with one. Each transport keeps its own connections, and they pile up.
- **`Client.Timeout` for long downloads.** It cuts them off in the middle. There, limit the head and watch the progress: `stuck := time.AfterFunc(30*time.Second, cancel)`, and after each `Read` that brought something, `stuck.Reset(30*time.Second)`.
- **Retry on every layer.** Three layers with three attempts each make 27 requests.

## In production

- **Metrics for each neighbour:** number, errors, duration, by service. Then you know in one minute whose bad day it is.
- **Log method, address without secrets, status, duration and attempt.** Be careful: tokens are often in the address.
- **Addresses from users are dangerous.** If a guest may give an address that **your server** then opens, they reach your inner network (SSRF). Check the resolved address in the `Control` function of the `net.Dialer`. It runs right before connecting, with the real IP address: allow it only if `ip.IsGlobalUnicast() && !ip.IsPrivate()`. (Lists of forbidden ones easily miss something: `0.0.0.0` looks harmless, but on Linux it leads to your own computer.) If you only check the name beforehand, the DNS may give a different answer the second time.
- **DNS changes.** Open connections go on to the old address. `IdleConnTimeout` (90 s by default) and closing now and then with `CloseIdleConnections` help after a move.

- **The rare `EOF` or `connection reset`** on a connection that lay idle for a while: the other side closed it at the same moment. For a `GET`, Go repeats the request by itself on a new connection. For a `POST`, it can't know whether it had arrived (unless you send an `Idempotency-Key`). The cure: your `IdleConnTimeout` must be **shorter** than the idle time of the server.

## The same idea in other languages

- **[Python](/programming/python/25-http-and-apis/):** `requests` also waits forever without `timeout=`. `httpx` has 5 seconds by default. A `Session` keeps the connections.
- **[Rust](/programming/rust/37-http-clients/):** `reqwest::Client`, also made once and shared. `error_for_status()` turns a 500 into an error.
- **JavaScript:** `fetch` does not regard 404 as an error either. Look at `response.ok`.

## Oral questions

1. *What do you set up in an HTTP client for production?* Strong answer: timeouts, one client, idle connections, status, limit of the body, retries. ([Limits](#limits-for-each-part))
2. *Why must the body be closed and read?* Strong answer: connection back into the pool, otherwise leak of sockets and goroutines. ([Connections](#use-connections-again))
3. *When may you retry?* Strong answer: idempotent, 429 and 5xx, `Retry-After`, backoff with chance, budget, key for POST. ([Retry](#retry-but-only-where-it-is-allowed))
4. *How do you find out why a request is slow?* Strong answer: `httptrace` or `curl -w`, DNS, connect, TLS, first byte, body, reuse. ([Look inside](#look-inside-where-does-the-time-go))
5. *How do you test a client?* Strong answer: `httptest`, sequence of statuses, count the calls, context. ([The client](#worked-example-a-client-for-the-supplier))

## Cheat sheet

| Task | Code |
| --- | --- |
| Client | `&http.Client{Timeout: 10*time.Second, Transport: t}` |
| Transport | `t := http.DefaultTransport.(*http.Transport).Clone()` |
| Request | `http.NewRequestWithContext(ctx, http.MethodGet, u, nil)` |
| Parameters | `q := url.Values{}; q.Set(k, v); q.Encode()` |
| Path | `base.JoinPath("prices", url.PathEscape(x))` |
| Header | `req.Header.Set("Accept", "application/json")` |
| Status | `if resp.StatusCode != http.StatusOK` |
| Read with a limit | `io.LimitReader(resp.Body, 1<<20)` |
| Was it the time? | `errors.As(err, &nerr) && nerr.Timeout()` |
| Test server | `srv := httptest.NewServer(h); defer srv.Close()` |

## Primary sources

- [Package `net/http`](https://pkg.go.dev/net/http): Client and Transport
- [Package `net/http/httptrace`](https://pkg.go.dev/net/http/httptrace)
- [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110), section 9.2.2 on idempotent methods
- [RFC 6585: status 429](https://www.rfc-editor.org/rfc/rfc6585)

```next
Next Friday at noon: the supplier is silent again. Your shop writes one line into the log, shows yesterday's prices and goes on selling.
Up to now, you were always the guest. Now change sides: the door opens, and you are the one who is asked. By friendly people, by impatient ones, and by a programme that sends one letter per minute to see how long you can stand it.
/programming/go/30-http-servers/ | HTTP servers
```
