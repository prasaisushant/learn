---
title: HTTP servers
description: Routes, middleware, limits against slow and greedy guests, tests, and closing the shop without throwing anybody out.
sidebar:
  label: HTTP servers
  order: 30
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 120 minutes with the exercises.*

```story
Each time you install a new version of the web shop, two or three guests write to Lena: "I had just pressed Buy. Then an error came. Did I pay or not?"
You look into it: on each new version, the old program is ended. At once, in the middle of the sentence. Most people don't notice. But at noon, there is always somebody who is just paying.
A café doesn't close like that. It locks the door for new guests, and those who are inside finish their cake.
```

```guess
? How many requests can a Go server handle at the same time, if you program nothing for it?
- One
- As many as there are processor cores
+ Thousands
! For each connection, the server starts its own goroutine. So your code may calmly wait for the database, and nobody else has to wait. The price: two requests may touch the same variable at the same time.
```

## The basics first

```bash
mkdir -p ~/code/shop30 && cd ~/code/shop30
cat > main.go <<'END'
package main

import (
	"encoding/json"
	"log"
	"net/http"
)

var menu = map[string]int{"latte": 450, "tea": 300}

func price(w http.ResponseWriter, r *http.Request) {
	cents, ok := menu[r.PathValue("thing")]
	if !ok {
		http.Error(w, "we don't have that", http.StatusNotFound)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(map[string]int{"cents": cents})
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /prices/{thing}", price)
	log.Fatal(http.ListenAndServe("127.0.0.1:18030", mux))
}
END
go build -o shop main.go
./shop 2> log.txt &
sleep 0.5
curl -i -s http://127.0.0.1:18030/prices/latte | grep -v Date
echo "---"
curl -s -w '%{http_code}\n' http://127.0.0.1:18030/prices/moon
curl -s -w '%{http_code}\n' -X DELETE http://127.0.0.1:18030/prices/latte
kill $!
```

```text
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 14

{"cents":450}
---
we don't have that
404
Method Not Allowed
405
```

What happened:

1. **A handler** is a function with two parameters. `r` is the question. Into `w`, you write the answer.
2. **The `ServeMux`** decides which handler gets which question. The pattern consists of method and path. `{thing}` matches one part of the path, and `r.PathValue("thing")` gives it to you.
3. **`http.ListenAndServe`** opens the door and stays there. It returns only if something goes wrong.
4. A wrong method is answered by the mux itself, with 405.

The order when answering is fixed: **first headers, then the status, then the body.** As soon as the first byte of the body is written, the head is already on its way. If you don't set a status, it is 200.

Set the `Content-Type` yourself. If it is missing, Go guesses from the first 512 bytes, and JSON becomes `text/plain; charset=utf-8`. And what if `json.NewEncoder(w).Encode(v)` returns an error? If the value can't become JSON, nothing has been sent yet, and a 500 is still possible. Any other error means that the guest has gone. Then only write it into the log.

```scene
title One guest, one goroutine
a person 0,0 "guest A" ""
b person 0,0.9 "guest B" ""
d server 40,0.45 "server" ":18030"
g1 run 72,0 "goroutine A" "waits"
g2 run 72,0.9 "goroutine B" "answers"
m db 100,0.45 "data" "shared!"
step Two questions come at the same moment. Each one gets its own goroutine. | a>d "GET /orders" blue; b>d "GET /prices" green; d>g1 "go" blue; d>g2 "go" green | hi d
step A waits for the database. B does not notice that. | g1>m "query" orange; g2>b "450" green | hi g1
step But both use the same data. A map that somebody writes to needs a lock. | g1>m "read" blue; g2>m "write" red | hi m
```

:::tip[First visit?]
Take two things with you: [the server with limits](#a-server-with-limits) and [closing cleanly](#close-without-throwing-anybody-out). Both are short, and both are missing in most first servers.
:::

## Why this matters

Go is the language of services. You don't need a framework: the library carries real load, and half of the cloud runs on it. But the short form `http.ListenAndServe(...)` has no limits. One single laptop can block it with slow connections. And it dies without a goodbye.

## Objectives

After this page you can:

- build routes with methods, path parts and priorities
- read input strictly and answer with clean errors
- put middleware around handlers: log, panic, request number, login
- set limits for time, size and number
- end a service without losing a request
- test handlers without a network

## Prerequisites

- [HTTP clients](/programming/go/29-http-clients/)
- [Context](/programming/go/23-context/) with `signal.NotifyContext`
- [Shared memory](/programming/go/22-shared-memory/)

## Mental model

```mermaid
flowchart LR
  L["Listener: the door"] --> S["http.Server: limits"]
  S --> M1["middleware: log"]
  M1 --> M2["middleware: panic"]
  M2 --> X["ServeMux: which handler?"]
  X --> H1["GET /prices/{thing}"]
  X --> H2["POST /orders"]
```

Everything behind the server is the **same interface**: `http.Handler`, with one method, `ServeHTTP(w, r)`. The mux is a handler. A middleware is a handler that calls another one. So you can put them together like building blocks.

## In depth

### Patterns of the mux

```go title="mux/main.go"
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
)

func main() {
	mux := http.NewServeMux()
	for _, p := range []string{
		"GET /orders/{id}",
		"GET /orders/latest",
		"POST /orders",
		"GET /files/{path...}",
		"GET /{$}",
		"/api/",
	} {
		mux.HandleFunc(p, func(w http.ResponseWriter, r *http.Request) {
			fmt.Fprintf(w, "%-22s id=%q path=%q", r.Pattern, r.PathValue("id"), r.PathValue("path"))
		})
	}
	for _, q := range [][2]string{
		{"GET", "/orders/17"}, {"GET", "/orders/latest"}, {"HEAD", "/orders/17"},
		{"GET", "/orders"}, {"GET", "/files/a/b.txt"}, {"GET", "/"}, {"GET", "/api/v1/x"}, {"GET", "/nothing"},
	} {
		w := httptest.NewRecorder()
		mux.ServeHTTP(w, httptest.NewRequest(q[0], q[1], nil))
		fmt.Printf("%-4s %-15s %d %s\n", q[0], q[1], w.Code, strings.TrimSpace(w.Body.String()))
	}
}
```

```text
GET  /orders/17      200 GET /orders/{id}       id="17" path=""
GET  /orders/latest  200 GET /orders/latest     id="" path=""
HEAD /orders/17      200 GET /orders/{id}       id="17" path=""
GET  /orders         405 Method Not Allowed
GET  /files/a/b.txt  200 GET /files/{path...}   id="" path="a/b.txt"
GET  /               200 GET /{$}               id="" path=""
GET  /api/v1/x       200 /api/                  id="" path=""
GET  /nothing        404 404 page not found
```

| Pattern | Matches |
| --- | --- |
| `/orders/{id}` | exactly one part after `/orders/` |
| `/files/{path...}` | everything that is left, with slashes |
| `/api/` (slash at the end) | everything below `/api/` |
| `/{$}` | only `/` itself |
| `GET ...` | GET and HEAD |
| without a method | each method |

**The more exact pattern wins**, not the first one: `/orders/latest` before `/orders/{id}`. If two patterns contradict each other so that nobody can decide, the program panics at the start. That is good: better at the start than for a guest.

### Read input, and don't believe it

Everything that comes from outside may be too large, wrong or evil. A small pair of functions for the whole service:

```go title="orders30/main.go"
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
)

type order struct {
	Table int    `json:"table"`
	Thing string `json:"thing"`
}

func (o order) check() error {
	if o.Table < 1 || o.Table > 40 {
		return errors.New("table must be 1 to 40")
	}
	if o.Thing == "" {
		return errors.New("thing is missing")
	}
	return nil
}

func reply(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(v)
}

func fail(w http.ResponseWriter, status int, message string) {
	reply(w, status, map[string]string{"error": message})
}

func postOrder(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 1000)
	d := json.NewDecoder(r.Body)
	d.DisallowUnknownFields()
	var o order
	if err := d.Decode(&o); err != nil {
		if _, ok := errors.AsType[*http.MaxBytesError](err); ok {
			fail(w, http.StatusRequestEntityTooLarge, "at most 1000 bytes, please")
			return
		}
		fail(w, http.StatusBadRequest, err.Error())
		return
	}
	if err := o.check(); err != nil {
		fail(w, http.StatusUnprocessableEntity, err.Error())
		return
	}
	reply(w, http.StatusCreated, o)
}

func main() {
	for _, body := range []string{
		`{"table":4,"thing":"latte"}`,
		`{"table":4,"thin":"latte"}`,
		`{"table":400,"thing":"latte"}`,
		`{"thing":"` + strings.Repeat("a", 5000) + `"}`,
		``,
	} {
		w := httptest.NewRecorder()
		postOrder(w, httptest.NewRequest("POST", "/orders", strings.NewReader(body)))
		fmt.Print(w.Code, " ", w.Body)
	}
}
```

```text
201 {"table":4,"thing":"latte"}
400 {"error":"json: unknown field \"thin\""}
422 {"error":"table must be 1 to 40"}
413 {"error":"at most 1000 bytes, please"}
400 {"error":"EOF"}
```

- **`http.MaxBytesReader`** stops reading at the limit and closes the connection. Without it, one request may fill your memory.
- **Status codes are a language.** 4xx says: the mistake is yours, don't come back with the same thing. 5xx says: the mistake is ours, perhaps later. Clients [decide on retries](/programming/go/29-http-clients/#retry-but-only-where-it-is-allowed) because of it.
- **Inner errors don't go outside.** `pq: password authentication failed for user "shop"` belongs in your log. The guest gets "something went wrong" and the request number.

**Do you have to `return` after `fail`?** Yes! `http.Error` and `fail` only write. The function goes on afterwards. A forgotten `return` is the most frequent mistake in handlers.

### Give the handlers what they need

Handlers need the database, the logger, settings. No global variables: put it in a struct, and the handlers are methods. Or a function that **returns** a handler:

```go norun
type server struct {
	db  *sql.DB
	log *slog.Logger
}

func (s *server) routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /orders/{id}", s.getOrder)
	mux.HandleFunc("GET /healthz", healthz)
	mux.Handle("GET /readyz", readyz(s.db))
	return s.withLog(mux)
}
```

(`s.getOrder` without brackets is a [method value](/programming/go/09-structs-and-methods/#a-method-without-its-brackets): a function in which `s` is already fixed. So it has exactly the two parameters that `HandleFunc` wants. All requests share this one `s`.)

The list of all routes in one place is the best map of a service. In a foreign program, look for it first.

### Middleware

Something that must happen for all requests: a function that takes a handler and returns a new one.

```go title="middle/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"time"
	"uuid"
)

type middleware func(http.Handler) http.Handler

// chain puts them around h. The first one is the outermost.
func chain(h http.Handler, ms ...middleware) http.Handler {
	for i := len(ms) - 1; i >= 0; i-- {
		h = ms[i](h)
	}
	return h
}

type idKey struct{}

func withID(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		id := r.Header.Get("X-Request-ID")
		if id == "" || len(id) > 64 {
			id = uuid.New().String()
		}
		w.Header().Set("X-Request-ID", id)
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), idKey{}, id)))
	})
}

// recorder remembers the status, because w does not tell it.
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

func (r *recorder) Write(b []byte) (int, error) {
	if r.status == 0 {
		r.status = http.StatusOK
	}
	return r.ResponseWriter.Write(b)
}

// Unwrap lets http.NewResponseController find the real writer.
func (r *recorder) Unwrap() http.ResponseWriter { return r.ResponseWriter }

func withLog(log *slog.Logger) middleware {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			start := time.Now()
			rec := &recorder{ResponseWriter: w}
			next.ServeHTTP(rec, r)
			log.Info("request", "id", r.Context().Value(idKey{}), "method", r.Method,
				"path", r.URL.Path, "status", rec.status, "slow", time.Since(start) > time.Second)
		})
	}
}

func withRecover(log *slog.Logger) middleware {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			defer func() {
				p := recover()
				if p == nil {
					return
				}
				if err, ok := p.(error); ok && errors.Is(err, http.ErrAbortHandler) {
					panic(p) // on purpose: a handler breaks off a half-sent answer in this way
				}
				log.Error("panic", "id", r.Context().Value(idKey{}), "value", p)
				http.Error(w, "something went wrong", http.StatusInternalServerError)
			}()
			next.ServeHTTP(w, r)
		})
	}
}

func main() {
	log := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{
		ReplaceAttr: func(_ []string, a slog.Attr) slog.Attr {
			if a.Key == "time" {
				return slog.Attr{}
			}
			return a
		},
	}))
	mux := http.NewServeMux()
	mux.HandleFunc("GET /ok", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "hello") })
	mux.HandleFunc("GET /boom", func(w http.ResponseWriter, r *http.Request) {
		var m map[string]int
		m["x"] = 1
	})
	h := chain(mux, withID, withLog(log), withRecover(log))

	for _, p := range []string{"/ok", "/boom", "/nothing"} {
		r := httptest.NewRequest("GET", p, nil)
		r.Header.Set("X-Request-ID", "r-1")
		h.ServeHTTP(httptest.NewRecorder(), r)
	}
}
```

```text
level=INFO msg=request id=r-1 method=GET path=/ok status=200 slow=false
level=ERROR msg=panic id=r-1 value="assignment to entry in nil map"
level=INFO msg=request id=r-1 method=GET path=/boom status=500 slow=false
level=INFO msg=request id=r-1 method=GET path=/nothing status=404 slow=false
```

A **UUID** is a random number with 128 bits, written as text, such as `f47ac10b-58cc-4372-a567-0e02b2c3d479`. It's so large that nobody ever gets the same one twice. The package `uuid` belongs to the standard library since Go 1.27.

- **The order counts.** The ID comes outermost, so that everybody else can use it. The log is outside `recover`, so it sees the 500.
- The server itself also catches a panic in a handler: only this connection dies, not the program. But it writes no answer. **A panic in a goroutine that you have started yourself is caught by nobody.** It ends the whole server.
- **`recorder`** embeds the real `ResponseWriter` and looks over its shoulder. `Unwrap` is needed, so that flushing and other abilities are not lost.

  Which abilities? `http.Flusher` (send what is there now) and `http.Hijacker` (take over the connection, for WebSockets). Embedding only lifts up the three methods of `ResponseWriter`. So `w.(http.Flusher)` fails on the recorder. `http.NewResponseController(w).Flush()` calls `Unwrap` and finds the real one. For older libraries that still ask directly, write the methods `Flush` and `Hijack` and pass them on.

### Passwords, tokens and sessions

Sooner or later, somebody must log in. Three rules, and in Go each of them is one line.

**1. Random numbers for secrets come from `crypto/rand`.** `math/rand` is made for games: whoever has seen a few numbers can calculate the next ones. `rand.Text()` from **`crypto/rand`** gives a text of 26 letters and digits that nobody guesses.

**2. Never store a password, only its hash, and a slow one.** If the table gets stolen, the thief must try out passwords. With `sha256`, they manage billions per second. **bcrypt** is slow on purpose:

```bash
mkdir -p ~/code/login && cd ~/code/login
go mod init example.com/login 2> /dev/null
cat > main.go <<'END'
package main

import (
	"crypto/rand"
	"crypto/sha256"
	"fmt"
	"time"

	"golang.org/x/crypto/bcrypt"
)

func main() {
	hash, err := bcrypt.GenerateFromPassword([]byte("latte123"), 12)
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println("stored:  ", string(hash))

	start := time.Now()
	fmt.Println("right:   ", bcrypt.CompareHashAndPassword(hash, []byte("latte123")))
	fmt.Println("wrong:   ", bcrypt.CompareHashAndPassword(hash, []byte("latte124")))
	fmt.Println("for each:", (time.Since(start) / 2).Round(10*time.Millisecond))

	token := rand.Text() // from crypto/rand
	fmt.Printf("session:  %d signs, stored as %x\n", len(token), sha256.Sum256([]byte(token)))
}
END
go mod tidy 2> /dev/null
go run .
```

```text title="Example run"
stored:   $2a$12$RPmWpbpcVJoP/zJ5iqElyOICgtQ73fnp9WyOnOIlsRBGu65ckzMQi
right:    <nil>
wrong:    crypto/bcrypt: hashedPassword is not the hash of the given password
for each: 250ms
session:  26 signs, stored as e09c46969e5bcee97da1c50c3f2e85a5651a5656e68a4f71a4ec9f7408bdc5c8
```

The hash contains the method, the effort (`12`: each step more doubles the time) and a random part, the **salt**. So two people with the same password have different hashes. bcrypt takes 72 bytes at most. Newer and even harder for attackers with graphics cards: `golang.org/x/crypto/argon2`.

**3. After the login, a session.** A **new** random token at each login, in a cookie with `HttpOnly`, `Secure` and `SameSite=Lax`. In the database stands only its check sum, with an end date. Here, `sha256` is enough, because nobody can try out 26 random signs.

And a trap: if the user doesn't exist, your program answers after 1 ms, and otherwise after 200. So the time gives away who is a customer. Compare with a hash made in advance in that case, and always say the same: "name or password wrong".

`SameSite=Lax` means: the browser sends the cookie along if somebody follows a normal link to you, but not if a foreign page sends a form or loads a picture. So a `GET` must never change anything. The second net is one line around everything: `http.NewCrossOriginProtection().Handler(mux)`. It answers 403 if a changing request comes from a foreign page.

### Files, web pages, and messages with a seal

Three things that nearly every service needs one day. All in one program:

```go title="counter/main.go"
package main

import (
	"bytes"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"html/template"
	"io"
	"mime/multipart"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
)

// 1. A page. The template knows where it stands and makes foreign text harmless.
var page = template.Must(template.New("search").Parse(
	`<h1>Results for {{.Word}}</h1>{{range .Cakes}}<li>{{.}}</li>{{end}}` + "\n"))

func search(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	page.Execute(w, map[string]any{"Word": r.URL.Query().Get("q"), "Cakes": []string{"carrot", "cheese"}})
}

// 2. A file from a form.
func upload(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 1<<20) // THIS is the limit
	if err := r.ParseMultipartForm(64 << 10); err != nil {
		http.Error(w, "too large, or no form", http.StatusBadRequest)
		return
	}
	file, head, err := r.FormFile("picture")
	if err != nil {
		http.Error(w, "picture is missing", http.StatusBadRequest)
		return
	}
	defer file.Close()
	n, err := io.Copy(io.Discard, file) // in real life: into a file with a name of OUR choice
	fmt.Fprintln(w, n, "bytes, the guest calls it", head.Filename, err)
}

// 3. A message with a seal: only who knows the secret can make it.
var secret = []byte("beans")

func seal(body []byte) string {
	m := hmac.New(sha256.New, secret)
	m.Write(body)
	return hex.EncodeToString(m.Sum(nil))
}

func webhook(w http.ResponseWriter, r *http.Request) {
	body, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 1<<20))
	if err != nil {
		http.Error(w, "too large", http.StatusRequestEntityTooLarge)
		return
	}
	got, err := hex.DecodeString(r.Header.Get("X-Signature"))
	want, _ := hex.DecodeString(seal(body))
	if err != nil || !hmac.Equal(got, want) {
		http.Error(w, "wrong seal", http.StatusUnauthorized)
		return
	}
	fmt.Fprintln(w, "thank you")
}

func ask(h http.HandlerFunc, r *http.Request) {
	w := httptest.NewRecorder()
	h(w, r)
	fmt.Print(w.Code, " ", w.Body)
}

func main() {
	ask(search, httptest.NewRequest("GET", "/?q="+url.QueryEscape("<script>steal()</script>"), nil))

	var form bytes.Buffer
	mw := multipart.NewWriter(&form)
	part, _ := mw.CreateFormFile("picture", "cake.jpg")
	part.Write(make([]byte, 5000))
	mw.Close()
	r := httptest.NewRequest("POST", "/", &form)
	r.Header.Set("Content-Type", mw.FormDataContentType())
	ask(upload, r)

	for _, body := range []string{`{"paid":true}`, `{"paid":false}`} {
		r := httptest.NewRequest("POST", "/", strings.NewReader(body))
		r.Header.Set("X-Signature", seal([]byte(`{"paid":true}`)))
		ask(webhook, r)
	}
}
```

```text
200 <h1>Results for &lt;script&gt;steal()&lt;/script&gt;</h1><li>carrot</li><li>cheese</li>
200 5000 bytes, the guest calls it cake.jpg <nil>
200 thank you
401 wrong seal
```

**1. The page.** `<` became `&lt;`, so the browser shows the word and doesn't run it. `text/template` has the same signs, but escapes **nothing**. For HTML, only `html/template`. `template.Must` panics if the template itself is wrong, at the start, where one sees it.

**2. The file.** The number in `ParseMultipartForm` is **no limit**. It only says how much may stay in memory; the rest goes into temporary files, until the disk is full. The limit is `MaxBytesReader`, one line above. And never use `head.Filename` as the name of your file. Go cuts off directories in it, but the guest still chooses the rest: the name of a file that belongs to somebody else, or `page.html` with a program inside. Make up a name of your own.

**3. The seal.** GitHub, payment services and many others call an address of yours when something happens (a **webhook**). Anybody could do that. So both sides know a secret, and the sender puts a check sum of body **and** secret into a header. This is called **HMAC**. The second message had another body, so the seal didn't fit. Two details: calculate over the body **exactly as it came**, before you read the JSON. And compare with `hmac.Equal`, not with `==`, or the time gives away how many letters were right.

### A server with limits

`http.ListenAndServe` waits patiently for a guest who sends one letter per minute. A few thousand such connections, and no file is left for the others. This attack is called **Slowloris**, and it needs only one laptop.

```go norun
srv := &http.Server{
	Addr:              ":8080",
	Handler:           s.routes(),
	ReadHeaderTimeout: 5 * time.Second,
	ReadTimeout:       15 * time.Second,
	WriteTimeout:      30 * time.Second,
	IdleTimeout:       2 * time.Minute,
	MaxHeaderBytes:    64 << 10,
	ErrorLog:          slog.NewLogLogger(log.Handler(), slog.LevelWarn),
}
```

| Setting | Limits | If missing |
| --- | --- | --- |
| `ReadHeaderTimeout` | until the head has arrived | Slowloris |
| `ReadTimeout` | head and body together | slow uploads block |
| `WriteTimeout` | from the end of the head until the answer is out | slow readers block |
| `IdleTimeout` | pause between two questions on one connection | `ReadTimeout` counts, or nothing |
| `MaxHeaderBytes` | size of the head | 1 MB |

**Watch out with `WriteTimeout`:** if the time is over, the guest gets no friendly message. The connection is simply cut. For the message, use `http.TimeoutHandler`, or a context with a limit in the handler, shorter than `WriteTimeout`.

Single handlers with downloads or streams need more time. They set their own: `http.NewResponseController(w).SetWriteDeadline(time.Now().Add(time.Hour))`.

Against too many at the same time, a [semaphore](/programming/go/24-patterns/#semaphore-at-most-n-at-once) as middleware helps: if it is full, answer 503 with `Retry-After` at once. A quick no is kinder than a long wait.

### Close without throwing anybody out

`srv.Shutdown(ctx)` does exactly what a café does: close the door, let idle connections go, wait for those who are still eating.

```bash
mkdir -p ~/code/closing && cd ~/code/closing
cat > main.go <<'END'
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	if err := run(ctx, "127.0.0.1:18031"); err != nil {
		slog.Error("shop", "err", err)
		os.Exit(1)
	}
}

func run(ctx context.Context, addr string) error {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /pay", func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(time.Second) // the bank thinks
		fmt.Fprintln(w, "paid, thank you")
	})
	srv := &http.Server{Handler: mux, ReadHeaderTimeout: 5 * time.Second}

	l, err := net.Listen("tcp", addr)
	if err != nil {
		return err // port already taken: say so at once
	}
	fmt.Println("open")

	failed := make(chan error, 1)
	go func() { failed <- srv.Serve(l) }()

	select {
	case err := <-failed:
		return err
	case <-ctx.Done():
	}

	fmt.Println("closing, no new guests")
	end, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	if err := srv.Shutdown(end); err != nil {
		return errors.Join(fmt.Errorf("some guests were still there: %w", err), srv.Close())
	}
	fmt.Println("all gone, lights out")
	return nil
}
END
go build -o closing main.go
./closing & p=$!
sleep 0.3
curl -s http://127.0.0.1:18031/pay & c=$!
sleep 0.3
kill -TERM $p
sleep 0.1
curl -s http://127.0.0.1:18031/pay || echo "new guest: door is closed"
wait $c; wait $p; echo "exit code $?"
```

```text
open
closing, no new guests
new guest: door is closed
paid, thank you
all gone, lights out
exit code 0
```

The guest who was just paying got his answer. **Three traps:**

1. **`Serve` returns at once** with `http.ErrServerClosed` when `Shutdown` begins. If `main` ends at this moment, all are thrown out after all. So wait for `Shutdown`, not for `Serve`.
2. **`Shutdown` needs a fresh context.** The old one is already cancelled.
3. **It does not know about WebSockets and goroutines** that you have started yourself. For those, take a `WaitGroup` of your own, and close them at `srv.RegisterOnShutdown` or after it.

**In Kubernetes, one more thing is missing.** On deletion, the pod gets `SIGTERM`, and *at the same time* the others are told not to send any more requests. This news needs a moment. If you close the door immediately, late guests run into it. So first wait a few seconds with the door open, and answer the readiness question with "no":

```mermaid
sequenceDiagram
  participant K as Kubernetes
  participant S as your service
  participant G as late guest
  K->>S: SIGTERM
  Note over S: /readyz says 503, door still open
  G->>S: GET /prices
  S-->>G: 200
  Note over S: 5 seconds later: Shutdown
  Note over S: finish the open requests
  S-->>K: exit code 0, before 30 s are over
```

In code, this is a switch and a pause:

```go norun
var closing atomic.Bool

mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, r *http.Request) {
	if closing.Load() {
		http.Error(w, "closing", http.StatusServiceUnavailable)
		return
	}
	fmt.Fprintln(w, "ready")
})

// and in main:
<-ctx.Done()
closing.Store(true)         // "please send nobody any more"
time.Sleep(5 * time.Second) // until the news has reached everybody
srv.Shutdown(last)
```

### Healthy, and ready

Two questions that are often confused:

- **`/healthz` (alive?)**: "Do I need a restart?" It should say yes as long as the program answers at all. **Don't ask the database here.** Otherwise, when the database is away for a moment, all your servers are restarted at the same time, and nothing gets better by that.
- **`/readyz` (ready?)**: "May I get guests?" No while starting, no while closing, no if something is missing without which nothing works.

### Send pieces: streams

A long list, a log that keeps growing, news: send what you have, then `Flush`. The browser understands the simple format "Server-Sent Events":

```go title="stream/main.go"
package main

import (
	"bufio"
	"fmt"
	"net/http"
	"net/http/httptest"
	"time"
)

func news(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "text/event-stream")
	rc := http.NewResponseController(w)
	for i := 1; ; i++ {
		select {
		case <-r.Context().Done():
			return
		case <-time.After(20 * time.Millisecond):
		}
		fmt.Fprintf(w, "data: table %d is free\n\n", i)
		if err := rc.Flush(); err != nil {
			return
		}
	}
}

func main() {
	srv := httptest.NewServer(http.HandlerFunc(news))
	defer srv.Close()
	resp, err := http.Get(srv.URL)
	if err != nil {
		fmt.Println(err)
		return
	}
	s := bufio.NewScanner(resp.Body)
	for n := 0; n < 3 && s.Scan(); {
		if s.Text() != "" {
			fmt.Println(s.Text())
			n++
		}
	}
	resp.Body.Close()
}
```

```text
data: table 1 is free
data: table 2 is free
data: table 3 is free
```

### Test handlers

`httptest.NewRecorder()` plays the guest's side, without a network. You have already seen it above. And if the whole chain counts, including cancelling and headers, take a real little server. Since Go 1.27, there is one whose network lives in memory, so it works in a [`synctest` bubble](/programming/go/25-concurrency-faults/) with a clock of its own:

```bash
mkdir -p ~/code/slowtest && cd ~/code/slowtest
go mod init example.com/slowtest
cat > slow_test.go <<'END'
package slowtest

import (
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"testing/synctest"
	"time"
)

func report(w http.ResponseWriter, r *http.Request) {
	time.Sleep(10 * time.Minute) // a very long calculation
	io.WriteString(w, "done")
}

func TestTooSlow(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		h := http.TimeoutHandler(http.HandlerFunc(report), time.Minute, "too slow")
		srv := httptest.NewTestServer(t, h)
		start := time.Now()
		resp, err := srv.Client().Get(srv.URL)
		if err != nil {
			t.Fatal(err)
		}
		defer resp.Body.Close()
		b, _ := io.ReadAll(resp.Body)
		if resp.StatusCode != 503 || string(b) != "too slow" {
			t.Errorf("%d %q", resp.StatusCode, b)
		}
		if d := time.Since(start); d != time.Minute {
			t.Error(d)
		}
		time.Sleep(time.Hour) // let the calculation end
	})
}
END
go test -v 2>&1 | grep -v '^go:'
```

```text title="Example run"
go: creating new go.mod: module example.com/slowtest
=== RUN   TestTooSlow
--- PASS: TestTooSlow (0.00s)
PASS
ok  	example.com/slowtest	0.005s
```

A whole minute of waiting, exactly measured, in a few milliseconds.

## Worked example: "Buy" pressed twice

A guest presses "Buy". Nothing happens. They press again. **Two orders?** Let's think it through.

**Step 1: what is the second request?** Exactly the same, only a second later. The server cannot know whether it is a second wish or the same one. **Step 2: who knows it?** The page. So it gives each order a number, when it is opened, and sends it as `Idempotency-Key`. **Step 3: the server remembers** key and answer. **Step 4: and if both arrive at the same time?** Then the second must wait for the first. That is what a lock per key is for.

```go title="idem/main.go"
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"sync"
)

type answer struct {
	once   sync.Once
	status int
	body   string
}

type shop struct {
	mu     sync.Mutex
	orders int
	seen   map[string]*answer
}

func (s *shop) buy(w http.ResponseWriter, r *http.Request) {
	key := r.Header.Get("Idempotency-Key")
	if key == "" {
		http.Error(w, "Idempotency-Key is missing", http.StatusBadRequest)
		return
	}
	s.mu.Lock()
	a, ok := s.seen[key]
	if !ok {
		a = &answer{}
		s.seen[key] = a
	}
	s.mu.Unlock()

	a.once.Do(func() { // the second one waits here for the first
		s.mu.Lock()
		s.orders++
		n := s.orders
		s.mu.Unlock()
		a.status, a.body = http.StatusCreated, fmt.Sprintf("order %d", n)
	})
	w.WriteHeader(a.status)
	fmt.Fprint(w, a.body)
}

func main() {
	s := &shop{seen: map[string]*answer{}}
	press := func(key string) string {
		r := httptest.NewRequest("POST", "/buy", nil)
		r.Header.Set("Idempotency-Key", key)
		w := httptest.NewRecorder()
		s.buy(w, r)
		return w.Body.String()
	}
	var wg sync.WaitGroup
	for range 10 {
		wg.Go(func() { press("page-1") })
	}
	wg.Wait()
	fmt.Println(press("page-1"), "|", press("page-2"), "| orders:", s.orders)
}
```

```text
order 1 | order 2 | orders: 2
```

**Step 5: what is still missing for production?** The list grows forever and is lost on a restart, and with three servers, each has its own. So it belongs in the [database](/programming/go/32-databases/), in the same transaction as the order, and old keys are deleted after a day.

## Demo lab: one letter per second

Time: 20 minutes. You attack your own server, with 200 slow guests, and then protect it.

1. Server and attacker in one program. The server may have only 100 files, so that you don't have to wait long:

   ```bash
   mkdir -p ~/code/loris && cd ~/code/loris
   cat > main.go <<'END'
   package main

   import (
   	"flag"
   	"fmt"
   	"io"
   	"log"
   	"net"
   	"net/http"
   	"os"
   	"syscall"
   	"time"
   )

   func server(limit time.Duration) {
   	files := syscall.Rlimit{Cur: 100, Max: 100} // like ulimit -n 100: at most 100 open files
   	syscall.Setrlimit(syscall.RLIMIT_NOFILE, &files)
   	srv := &http.Server{
   		Addr:              "127.0.0.1:18032",
   		ReadHeaderTimeout: limit,
   		ErrorLog:          log.New(io.Discard, "", 0),
   		Handler:           http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "hello") }),
   	}
   	fmt.Fprintln(os.Stderr, srv.ListenAndServe())
   }

   func main() {
   	serve := flag.Bool("serve", false, "be the server")
   	limit := flag.Duration("limit", 0, "ReadHeaderTimeout")
   	flag.Parse()
   	if *serve {
   		server(*limit)
   		return
   	}
   	for range 200 {
   		c, err := net.Dial("tcp", "127.0.0.1:18032")
   		if err != nil {
   			fmt.Println(err)
   			return
   		}
   		fmt.Fprint(c, "GET / HTTP/1.1\r\nHo") // and then silence
   	}
   	guest := &http.Client{Timeout: 2 * time.Second}
   	resp, err := guest.Get("http://127.0.0.1:18032/")
   	if err != nil {
   		fmt.Println("honest guest: no answer")
   		return
   	}
   	fmt.Println("honest guest:", resp.Status)
   }
   END
   go build -o loris main.go
   for limit in 0 500ms; do
     ./loris -serve -limit $limit & p=$!
     sleep 0.3
     echo "ReadHeaderTimeout $limit"
     ./loris
     kill $p; wait $p 2>/dev/null
   done
   ```

   ```text
   ReadHeaderTimeout 0
   honest guest: no answer
   ReadHeaderTimeout 500ms
   honest guest: 200 OK
   ```

2. 200 connections with 20 letters each have closed a shop. How many bytes did the attacker send in total? About 4 KB.

3. With the limit, slow guests are thrown out after half a second, and the honest one gets a place. In reality, take 5 to 10 seconds: a phone in a train is slow too, and no attacker.

## Exercises

**Recall**

1. In which order do you write headers, body and status?
2. What does `Shutdown` do, what does `Close` do?
3. Which question does `/healthz` answer, which one `/readyz`?

**Apply**

4. Write a middleware that refuses requests without the right token (`Authorization: Bearer ...`), and compares it safely. (`==` stops at the first wrong letter, so the time gives away how many were right. `subtle.ConstantTimeCompare` from `crypto/subtle` doesn't. It returns 1 if both are equal.)
5. Write a middleware that lets at most 100 requests in at the same time and answers the others with 503.
6. Deliver the files of a directory under `/static/`, with `http.FileServerFS(fsys)`. It looks for exactly the path of the request, so `http.StripPrefix("/static/", handler)` must cut the beginning off first.

**Troubleshoot**

7. In the log: `http: superfluous response.WriteHeader call from main.price`. What has happened?
8. After each new version, some guests see `connection reset`. `Shutdown` is called. What do you check?
9. `fatal error: concurrent map writes`, the whole server is gone, although there is a `recover` middleware. Why?

**Design**

10. Where does login belong: in middleware or in each handler? And the question "may **this** guest see **this** order"?
11. Do you need a framework (Gin, Echo, Chi)?
12. A report takes 4 minutes to calculate. How do you offer it?

<details>
<summary>Solutions</summary>

1. Headers, status, body. After the first byte of the body, headers and status can't be changed any more.
2. `Shutdown` waits for running requests, `Close` cuts everything off at once.
3. "Must I be restarted?" and "may I get requests?"
4. Cut off the prefix with `strings.CutPrefix(r.Header.Get("Authorization"), "Bearer ")`, then `subtle.ConstantTimeCompare([]byte(got), []byte(want)) == 1` from `crypto/subtle`. For texts of the same length, it always takes the same time, so the time doesn't give away how many letters are right. (If the lengths differ, it returns at once. To hide the length too, compare the `sha256.Sum256` of both.) Otherwise 401.
5. `slots := make(chan struct{}, 100)`, in the handler `select { case slots <- struct{}{}: defer func() { <-slots }(); next.ServeHTTP(w, r); default: w.Header().Set("Retry-After", "1"); http.Error(w, "busy", 503) }`.
6. `mux.Handle("GET /static/", http.StripPrefix("/static/", http.FileServerFS(os.DirFS("static"))))`. It also shows a list of the directory if there is no `index.html`.
7. The status was set twice. Usually a `return` is missing after `http.Error`.
8. Does `main` wait for `Shutdown`? Does it get a fresh context? Is it longer than the longest request? In Kubernetes: is there a pause between `SIGTERM` and `Shutdown`? Is the program process 1, or does a shell in front of it swallow the signal?
9. It is not a panic but a `fatal error`. It can't be caught. Protect the map with a lock.
10. "Who are you?" in middleware, for all. "May you do this?" in the handler or in the logic below, because only there it is known which order it is. Forgetting this second question is one of the most common security holes.
11. Rarely. Since Go 1.22, the mux knows methods and path parts. A framework is a matter of taste of the team. Chi stays closest to `http.Handler`.
12. `POST /reports` answers at once with 202 and an address `/reports/17`. A worker calculates. `GET /reports/17` says "not ready yet" or delivers. Nobody keeps a connection open for 4 minutes.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/30-http-servers/break.sh`. It makes `~/code/broken30`. Test it with `go test -race`.

**What Lena reports:** "If somebody asks for a cake we don't have, they get an error **and** a price of 0. The counter on the wall sometimes shows fewer requests than there were. And at closing time, the last guest is always thrown out."

All tests must be green, also with `go test -race -count=20`.

<details>
<summary>Solution</summary>

1. In `price`, the `return` after `http.Error` is missing. So the price is written behind the error.
2. `s.requests++` is done by many goroutines at the same time. Make it an `atomic.Int64`, `Add(1)` and `Load()`.
3. `Serve` calls `srv.Close()` when the context ends. That cuts everything. Use `Shutdown`, with a fresh context with a limit: the old one is already cancelled, with it `Shutdown` gives up at once.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which method does the interface `http.Handler` have? Type its name.
= ServeHTTP
! With the parameters `w` and `r`.

? `GET /orders/{id}` and `GET /orders/latest` are registered. Which one gets `/orders/latest`?
- The one that was registered first
+ The more exact one, `/orders/latest`
- The program doesn't start
! The order does not matter.

? You call `http.Error(w, ...)`. What must almost always follow? Type the keyword.
= return
! The function doesn't stop by itself.

? Which limit protects against guests who send one letter per minute? Type the field.
= ReadHeaderTimeout
! The attack is called Slowloris.

? What does `srv.Shutdown(ctx)` do?
+ No new connections, wait for the running requests
- It ends everything at once
- It restarts the server
! `Close` ends everything at once.

? Should `/healthz` ask the database?
- Yes, always
+ No, or a sick database restarts all servers
- Only on Mondays
! That belongs to `/readyz`, if at all.

? With what do you limit the size of a request body?
- `io.ReadAll`
+ `http.MaxBytesReader`
- `MaxHeaderBytes`
! The last one is for the head only.

? The input is well-formed, but the table is number 400. Which kind of status fits?
- 5xx
+ 4xx
- 2xx
! The mistake is on the side of the client, for example 422 or 400.

? A goroutine that you started in a handler panics. What happens?
- Only this request ends
+ The whole program ends
- The `recover` middleware catches it
! `recover` works only in its own goroutine.

? What does `httptest.NewRecorder()` give you?
+ A `ResponseWriter` that remembers status and body
- A real server
- A log file
! So you can test handlers without a network.
```

## Common mistakes

- **`http.ListenAndServe` in production.** No limits, no clean end.
- **The default mux** (`http.HandleFunc` without your own mux). Each package can register something there, `net/http/pprof` for example. Then your inner values are open to all.
- **Heavy work after the answer in the handler.** The connection stays occupied. Give it to a worker.
- **`r.Context()` for work that goes on after the answer.** It ends with the request.
- **`fmt.Fprintf(w, "<h1>"+name)`.** A guest called `<script>` runs a program in the browsers of the others. For HTML, always `html/template`, it escapes.

## In production

- **Listen inside, encrypt outside.** Usually a load balancer or Ingress speaks TLS with the world. If your server does it itself: `srv.ListenAndServeTLS(cert, key)`.
- **The address of the client** (`r.RemoteAddr`) is then that of the load balancer. `X-Forwarded-For` helps, but it's a **list**, and everybody on the way appends at the **end**. So the first entries are what the guest claims. Suppose they send `1.2.3.4` themselves: then your balancer makes `1.2.3.4, 203.0.113.9` out of it, and only the last one is true. Read it from **right to left**: with one balancer of your own, take the last entry, with two in a row, the second from the right. And only if `r.RemoteAddr` really is your balancer. Whoever takes the first entry lets everybody walk around the limit per address.
- **`IdleTimeout` longer than that of the load balancer.** Otherwise you close just when it sends the next question, and it reports rare, puzzling 502s.
- **`CrossOriginProtection`** (since 1.25) protects forms against foreign pages that press buttons in the name of your guest (CSRF).
- **Pprof on a door of its own**, on `127.0.0.1`.

## The same idea in other languages

- **[Python](/programming/python/36-web-services/):** FastAPI or Django, behind Uvicorn or Gunicorn as a server. There, the server is a program of its own, and several processes share the work.
- **[Rust](/programming/rust/38-web-services/):** `axum`, built on Tokio and Tower. Tower's layers are the middleware, and `with_graceful_shutdown` is the `Shutdown`.
- **Node.js:** Express with `app.use(...)` as middleware. One slow calculation blocks all guests, because there is only one thread.

## Oral questions

1. *What happens inside the server when a request arrives?* Strong answer: accept, goroutine per connection, read head, middleware, mux, handler, keep the connection. ([Basics](#the-basics-first))
2. *How do you end a service without errors for the users?* Strong answer: signal, readiness off, pause, `Shutdown` with limit, wait, then close the database. ([Close](#close-without-throwing-anybody-out))
3. *Which limits does your server have, and why?* Strong answer: header, read, write, idle, body size, number at once, Slowloris. ([Limits](#a-server-with-limits))
4. *What is middleware?* Strong answer: function from handler to handler, order, log, recover, request number. ([Middleware](#middleware))
5. *How do you prevent double orders?* Strong answer: idempotency key from the client, stored with the answer, in the same transaction. ([Pressed twice](#worked-example-buy-pressed-twice))

## Cheat sheet

| Task | Code |
| --- | --- |
| Route | `mux.HandleFunc("GET /orders/{id}", h)` |
| Part of the path | `r.PathValue("id")` |
| Parameter | `r.URL.Query().Get("q")` |
| All values of `?tag=a&tag=b` | `r.URL.Query()["tag"]`. `Has("tag")` tells an empty one from a missing one. `+` means a space, a real plus is `%2B` |
| JSON answer | header, `w.WriteHeader(201)`, `json.NewEncoder(w).Encode(v)` |
| Limit the body | `r.Body = http.MaxBytesReader(w, r.Body, 1<<20)` |
| Middleware | `func(next http.Handler) http.Handler` |
| Server | `&http.Server{Handler:, ReadHeaderTimeout:, ReadTimeout:, WriteTimeout:, IdleTimeout:}` |
| End | `srv.Shutdown(freshCtx)` |
| Ended as wanted | `errors.Is(err, http.ErrServerClosed)` |
| Flush | `http.NewResponseController(w).Flush()` |
| Test | `w := httptest.NewRecorder(); h.ServeHTTP(w, httptest.NewRequest(...))` |

## Primary sources

- [Package `net/http`](https://pkg.go.dev/net/http), above all `Server` and `ServeMux`
- [The Go blog: Routing enhancements for Go 1.22](https://go.dev/blog/routing-enhancements)
- [Package `net/http/httptest`](https://pkg.go.dev/net/http/httptest)
- [Kubernetes: Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)

```next
Friday, 12:30. You install a new version, right in the middle of the lunch rush. Nobody writes to Lena. For the first time.
Your shop speaks JSON with the world, and everybody can read along. But between your own programs, there are now 40,000 calls per minute, and last week somebody renamed the field `table` to `tableNo`. Only on one side. What if both sides had signed the same contract, and a program checked it?
/programming/go/31-grpc/ | gRPC
```
