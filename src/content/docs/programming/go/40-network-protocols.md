---
title: Network protocols
description: Talk to a server without HTTP. TCP as a stream, messages with a length, your own binary protocol, a server that survives bad guests, and a client for a thousand callers.
sidebar:
  label: Network protocols
  order: 40
---

*Tested with Go 1.27.5 on Linux (x86-64), 4 cores. Time: about 3 hours.*

```story
Five tills, one stock of cakes. All of them ask the same small server: "How many slices are left?" On your laptop, it works perfectly. In the harbour, over the wireless network, the till sometimes shows `12`, sometimes `1`, and once `2latte=7`.
You look at the program: it sends `12`. You look at the till: it reads `1`. No error, no lost packet. TCP has done everything right.
"But I sent it in one piece," you say. TCP says nothing. It never promised you pieces.
```

```guess
? A program writes `"latte"` and then `"cake"` to a TCP connection. The other side calls `Read` once. What does it get?
- Always `latte`
- Always `lattecake`
+ Anything from `l` to `lattecake`
! TCP guarantees that all bytes arrive, and in the right order. It does **not** guarantee where one message ends. A connection is a pipe, not a letter box. Whoever wants messages must mark their borders. That is called **framing**, and it is the first question of every protocol.
```

## The basics first

A **protocol** is an agreement: who speaks first, in what form, and what happens when it goes wrong. HTTP is one, and [gRPC](/programming/go/31-grpc/) is built on another. Databases, queues and Kubernetes' memory (`etcd`) speak protocols too.

First see for yourself that TCP knows no messages:

```go title="stream/main.go"
package main

import (
	"fmt"
	"io"
	"net"
	"time"
)

func main() {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		fmt.Println(err)
		return
	}
	go func() {
		c, err := l.Accept() // wait for one guest
		if err != nil {
			return
		}
		defer c.Close()
		c.Write([]byte("latte=7;"))
		c.Write([]byte("cake=12;"))
		time.Sleep(50 * time.Millisecond) // the network has a hiccup
		c.Write([]byte("tea=3;"))
	}()

	c, err := net.Dial("tcp", l.Addr().String())
	if err != nil {
		fmt.Println(err)
		return
	}
	defer c.Close()
	time.Sleep(20 * time.Millisecond)
	buf := make([]byte, 10) // we take at most 10 bytes at once
	for {
		n, err := c.Read(buf)
		if n > 0 {
			fmt.Printf("%d bytes: %q\n", n, buf[:n])
		}
		if err == io.EOF {
			return
		}
		if err != nil {
			fmt.Println(err)
			return
		}
	}
}
```

```text
10 bytes: "latte=7;ca"
6 bytes: "ke=12;"
6 bytes: "tea=3;"
```

Three messages were sent, and three pieces arrived. But not the same ones.

```scene
title Written as messages, delivered as a stream
a phone 0,0.6 "till" "Write, Write"
p pipe 50,0.6 "TCP" "one long row of bytes"
b server 100,0.6 "server" "Read, Read"
step The till writes `latte=7;` and `cake=12;`. | a>p "latte=7" blue; a>p "cake=12" green | hi a
step In the pipe, there is only one row: latte=7;cake=12; The border is gone. | | hi p
step The server reads what is just there: `latte=7;ca`. Then the rest. | p>b "first 10 bytes" orange; p>b "the rest" orange | hi b
```

There are three ways to mark the borders:

| Way | Example | Good | Bad |
| --- | --- | --- | --- |
| **A sign at the end** | one line, `\n` | readable, you can type it by hand | the sign must not occur in the content |
| **The length first** | `5 latte` | any content, fast, no searching | not readable, a wrong length ruins everything |
| **Fixed size** | always 64 bytes | simplest of all | wasteful, never fits |

HTTP/1.1 uses the first for the headers and the second (`Content-Length`) for the body. HTTP/2, gRPC, PostgreSQL and Kafka use the second for everything.

:::tip[First visit?]
Read steps 1 to 3 and build them: framing, server, bad guests. After that you understand most protocols. Steps 4 and 5 make it fast, and can wait.
:::

## Why this matters

You will seldom invent a protocol. For a normal service, take HTTP or gRPC. But all that you operate **speaks** protocols, and their faults look like this: "connection reset by peer", "unexpected EOF", "broken pipe", "invalid frame length", half answers, connections that hang for hours. Whoever has built one knows what each of them means. And the next five lessons are about systems that need exactly this layer.

## Objectives

After this lesson you can:

- explain why TCP has no messages, and frame yours with a length
- write a TCP server that limits connections, sizes and patience, and stops cleanly
- use one connection for many callers at the same time
- test a protocol with torn data, evil data and random data
- name the typical error messages of a connection and their causes

## Prerequisites

- [Files and JSON](/programming/go/28-files-and-json/) (`io.Reader`), [Shared memory](/programming/go/22-shared-memory/), [Context](/programming/go/23-context/)
- [HTTP servers](/programming/go/30-http-servers/): timeouts and graceful stopping
- TCP basics, for example from the [networking course](/networking/)

## Mental model

```mermaid
flowchart TB
  A["Meaning: GET latte, answer 7"] --> B["Message: number, command, key, value"]
  B --> C["Frame: 4 bytes length + message"]
  C --> D["TCP: a stream of bytes, in order, or an error"]
```

Each layer has one job, and one package or function in your program. The server that you build is called **shelf**: it keeps values under names. In the [next lesson](/programming/go/41-storage-engine/), it learns not to forget them.

## Step 1: frames

```bash
mkdir -p ~/code/shelf/frame ~/code/shelf/wire ~/code/shelf/server ~/code/shelf/client && cd ~/code/shelf
go mod init example.com/shelf
```

```go title="shelf/frame/frame.go"
// Package frame cuts a stream of bytes into messages.
// Each frame is 4 bytes length (big endian), then the content.
package frame

import (
	"encoding/binary"
	"errors"
	"fmt"
	"io"
)

// MaxSize is the largest allowed content of a frame.
const MaxSize = 1 << 20

var ErrTooLarge = errors.New("frame: too large")

// Write sends one frame.
func Write(w io.Writer, content []byte) error {
	if len(content) > MaxSize {
		return ErrTooLarge
	}
	b := make([]byte, 0, 4+len(content))
	b = binary.BigEndian.AppendUint32(b, uint32(len(content)))
	b = append(b, content...)
	_, err := w.Write(b)
	return err
}

// Read returns the next frame. At a clean end, the error is io.EOF.
func Read(r io.Reader) ([]byte, error) {
	var head [4]byte
	if _, err := io.ReadFull(r, head[:]); err != nil {
		return nil, err // io.EOF only if not one byte has come
	}
	n := binary.BigEndian.Uint32(head[:])
	if n > MaxSize {
		return nil, fmt.Errorf("%w: %d bytes announced", ErrTooLarge, n)
	}
	content := make([]byte, n)
	if _, err := io.ReadFull(r, content); err != nil {
		if err == io.EOF {
			err = io.ErrUnexpectedEOF // a length without content
		}
		return nil, err
	}
	return content, nil
}
```

Four decisions are in these few lines:

- **`io.ReadFull` instead of `Read`.** It reads until the buffer is full. A bare `Read` may bring less at any time. This is the mistake from the story.
- **First the limit, then `make`.** The four bytes come from a stranger. If they say "4 billion", your program would reserve 4 GB for one guest who sent four bytes. Compare while it is still a `uint32`. As an `int32`, it might be negative, and `make` with a negative length ends the whole server: `makeslice: len out of range`.
- **Two kinds of end.** `io.EOF` exactly between two frames: the other side has hung up politely. In the middle: `io.ErrUnexpectedEOF`, something was lost.
- **One single `Write`** for head and content. Two would be two system calls, and often two packets.

**Big endian** means: the highest byte first, as we write numbers. It's the custom in networks. You could choose the other one, only both sides must do the same.

The test tears the data apart as badly as possible. `iotest.OneByteReader` gives only one byte for each `Read`: (Its brother `iotest.ErrReader(err)` always fails. Behind good data, with `io.MultiReader`, it plays a connection that breaks in the middle.)

```go title="shelf/frame/frame_test.go"
package frame

import (
	"bytes"
	"errors"
	"io"
	"strings"
	"testing"
	"testing/iotest"
)

func TestTorn(t *testing.T) {
	var b bytes.Buffer
	for _, s := range []string{"latte", "", "cake"} {
		if err := Write(&b, []byte(s)); err != nil {
			t.Fatal(err)
		}
	}
	r := iotest.OneByteReader(&b)
	for _, want := range []string{"latte", "", "cake"} {
		got, err := Read(r)
		if err != nil || string(got) != want {
			t.Fatalf("got %q, %v, want %q", got, err, want)
		}
	}
	if _, err := Read(r); err != io.EOF {
		t.Errorf("at the end: %v, want EOF", err)
	}
}

func TestBadGuests(t *testing.T) {
	tests := []struct {
		name, in string
		want     error
	}{
		{"half a head", "\x00\x00", io.ErrUnexpectedEOF},
		{"no content", "\x00\x00\x00\x05", io.ErrUnexpectedEOF},
		{"half a content", "\x00\x00\x00\x05lat", io.ErrUnexpectedEOF},
		{"4 GB", "\xff\xff\xff\xff", ErrTooLarge},
		{"speaks HTTP", "GET / HTTP/1.1\r\n", ErrTooLarge},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			if _, err := Read(strings.NewReader(tt.in)); !errors.Is(err, tt.want) {
				t.Errorf("got %v, want %v", err, tt.want)
			}
		})
	}
}
```

```bash
cd ~/code/shelf
go test ./frame
```

```text title="Example run"
ok  	example.com/shelf/frame	0.003s
```

The last case occurs in reality every day: somebody opens your port with a browser. The letters `GET ` read as a number are 1,195,725,856. If you ever see "invalid frame length 1195725856" in a log, you know now: a browser or a health check has come to the wrong door.

## Step 2: the messages

What is in the frame? For a request: a number, a command, a key, a value.

```boxes
title The request "put 12 under cake", number 7: 17 bytes
row frame
seg length | 00 00 00 0d | gray | 4
seg number | 00 00 00 07 | blue | 4
seg cmd | 02 | orange | 2
seg key length | 00 04 | gray | 3
seg key | c a k e | green | 4
seg value | 1 2 | purple | 3
```

```go title="shelf/wire/wire.go"
// Package wire turns the messages of shelf into bytes and back.
package wire

import (
	"encoding/binary"
	"errors"
	"math"
)

type Command byte

const (
	Get Command = 1
	Put Command = 2
)

type Status byte

const (
	OK       Status = 0
	NotFound Status = 1
	Failed   Status = 2
)

var ErrMalformed = errors.New("wire: malformed message")

// A Request asks for something. ID comes back in the answer.
type Request struct {
	ID    uint32
	Cmd   Command
	Key   string
	Value []byte
}

type Response struct {
	ID     uint32
	Status Status
	Value  []byte
}

func (r Request) Encode() ([]byte, error) {
	if len(r.Key) > math.MaxUint16 {
		return nil, errors.New("wire: key too long")
	}
	b := make([]byte, 0, 7+len(r.Key)+len(r.Value))
	b = binary.BigEndian.AppendUint32(b, r.ID)
	b = append(b, byte(r.Cmd))
	b = binary.BigEndian.AppendUint16(b, uint16(len(r.Key)))
	b = append(b, r.Key...)
	return append(b, r.Value...), nil
}

func DecodeRequest(b []byte) (Request, error) {
	if len(b) < 7 {
		return Request{}, ErrMalformed
	}
	n := int(binary.BigEndian.Uint16(b[5:7]))
	if len(b) < 7+n {
		return Request{}, ErrMalformed
	}
	return Request{
		ID:    binary.BigEndian.Uint32(b[:4]),
		Cmd:   Command(b[4]),
		Key:   string(b[7 : 7+n]),
		Value: b[7+n:],
	}, nil
}

func (r Response) Encode() []byte {
	b := make([]byte, 0, 5+len(r.Value))
	b = binary.BigEndian.AppendUint32(b, r.ID)
	b = append(b, byte(r.Status))
	return append(b, r.Value...)
}

func DecodeResponse(b []byte) (Response, error) {
	if len(b) < 5 {
		return Response{}, ErrMalformed
	}
	return Response{
		ID:     binary.BigEndian.Uint32(b[:4]),
		Status: Status(b[4]),
		Value:  b[5:],
	}, nil
}
```

**Each length that comes from outside is checked before it's used.** Without `len(b) < 7+n`, a single evil message would cause a [panic](/programming/go/04-functions/). In C, it would be worse: the program would send back foreign memory. That is how "Heartbleed" worked in 2014, the most famous hole in the history of encryption: one length that nobody checked.

Such code is the ideal guest for the [fuzzer](/programming/go/17-benchmarks-and-fuzzing/). It has one rule: whatever comes, no panic, and what can be read can be written again:

```go title="shelf/wire/wire_test.go"
package wire

import (
	"bytes"
	"testing"
)

func FuzzDecodeRequest(f *testing.F) {
	good, _ := Request{ID: 7, Cmd: Put, Key: "cake", Value: []byte("12")}.Encode()
	f.Add(good)
	f.Add([]byte{0, 0, 0, 1, 1, 0xff, 0xff})
	f.Fuzz(func(t *testing.T, in []byte) {
		r, err := DecodeRequest(in)
		if err != nil {
			return
		}
		out, err := r.Encode()
		if err != nil || !bytes.Equal(in, out) {
			t.Errorf("in %x, out %x, %v", in, out, err)
		}
	})
}
```

```bash
cd ~/code/shelf
go test ./wire -fuzz FuzzDecodeRequest -fuzztime 5s 2>&1 | tail -2
```

```text title="Example run"
PASS
ok  	example.com/shelf/wire	5.063s
```

## Step 3: the server

A TCP server in Go is simple: one goroutine accepts, and each connection gets its own. The work is in the limits.

```go title="shelf/server/server.go"
// Package server answers requests of the shelf protocol.
package server

import (
	"bufio"
	"context"
	"errors"
	"io"
	"log/slog"
	"net"
	"os"
	"sync"
	"time"

	"example.com/shelf/frame"
	"example.com/shelf/wire"
)

// A Handler answers one request. It must be safe for many goroutines.
type Handler func(wire.Request) wire.Response

type Server struct {
	Handle   Handler
	Log      *slog.Logger
	MaxConns int           // so many guests at the same time
	Idle     time.Duration // so long may a guest say nothing
}

// Serve accepts guests until ctx ends. Then it finishes what has begun.
func (s *Server) Serve(ctx context.Context, l net.Listener) error {
	// When ctx ends, AfterFunc calls the function, in a goroutine of its own.
	// Closing the listener wakes up a waiting Accept. stop calls it off.
	stop := context.AfterFunc(ctx, func() { l.Close() })
	defer stop()

	var guests sync.WaitGroup
	defer guests.Wait()
	seats := make(chan struct{}, s.MaxConns)
	for {
		seats <- struct{}{} // first a free seat, then the next guest
		conn, err := l.Accept()
		if err != nil {
			if ctx.Err() != nil {
				return nil // we closed the door ourselves
			}
			if errors.Is(err, net.ErrClosed) {
				return err
			}
			s.Log.Warn("accept", "err", err) // for example too many open files
			time.Sleep(10 * time.Millisecond)
			<-seats
			continue
		}
		guests.Go(func() {
			defer func() { <-seats }()
			defer conn.Close()
			if err := s.serveConn(ctx, conn); err != nil {
				s.Log.Info("connection ended", "from", conn.RemoteAddr(), "err", err)
			}
		})
	}
}

func (s *Server) serveConn(ctx context.Context, conn net.Conn) error {
	// When we shall stop: no longer wait for the next request.
	stop := context.AfterFunc(ctx, func() { conn.SetReadDeadline(time.Now()) })
	defer stop()

	r := bufio.NewReader(conn)
	w := bufio.NewWriter(conn)
	for {
		conn.SetReadDeadline(time.Now().Add(s.Idle))
		if ctx.Err() != nil {
			return w.Flush()
		}
		b, err := frame.Read(r)
		if errors.Is(err, io.EOF) {
			return nil // hung up politely
		}
		if errors.Is(err, os.ErrDeadlineExceeded) && ctx.Err() != nil {
			return w.Flush() // stopped by us, but answers may still be waiting
		}
		if err != nil {
			return err
		}
		req, err := wire.DecodeRequest(b)
		if err != nil {
			return err // whoever speaks nonsense gets hung up on
		}
		resp := s.Handle(req)
		resp.ID = req.ID

		conn.SetWriteDeadline(time.Now().Add(s.Idle))
		if err := frame.Write(w, resp.Encode()); err != nil {
			return err
		}
		if r.Buffered() == 0 { // no more requests waiting: send now
			if err := w.Flush(); err != nil {
				return err
			}
		}
	}
}
```

What each limit protects against:

| Line | Without it |
| --- | --- |
| `seats` | 50,000 connections, and the limit for open files is reached |
| `SetReadDeadline` | a till hangs and says nothing, but its computer still answers: the connection stays **for ever**. (One that is switched off is noticed by keep-alive after two to three minutes) |
| `SetWriteDeadline` | a guest asks, but never reads. The buffers fill up, `Write` waits for ever |
| `MaxSize` in `frame` | 4 GB for four bytes |
| hanging up at nonsense | after one wrong length, all following ones are wrong as well. Nobody finds the beginning again |

And two fine points:

**The order of deadline and `ctx.Err()`.** Stopping sets the deadline to "now". The loop sets it to "in 30 seconds". If stopping comes just before the loop's line, its "now" would be overwritten and lost. That's why the loop asks `ctx.Err()` **after** it: either the question sees the end, or stopping comes later and its deadline counts. There is no third case.

**`r.Buffered() == 0`.** If the client has sent 50 requests at once, they lie in the buffer. Then we collect 50 answers and send them in one packet. If only one has come, it goes out at once. Two lines, and you will see what they bring.

(`SetReadDeadline(time.Time{})`, with the empty time, takes a limit away again.)

One warning that goes with it: a `bufio.Reader` reads **ahead**. As soon as you have put one around a connection, read only from it. What lies in its buffer is missing in the connection.

**What does a guest cost who says nothing?** The goroutine itself is cheap: 2 KB of stack at the beginning, often 4 to 8 KB when real code waits in `Read`. The **buffers** beside it are more expensive: `bufio.NewReader` and `bufio.NewWriter` take 4 KB each, even if they are empty. A buffer of your own often has 32 KB, and TLS and the kernel want something too. Calculate with 200,000 silent connections: 0.4 GB for the stacks, and 1.6 GB for the two buffers. So measure with **idle** connections, with a [heap profile](/programming/go/38-profiling/) and the memory of the process, before you promise a number.

## Step 4: a client for many

The simple client: send, wait, read. With it, the connection stands idle most of the time, and two goroutines would have to take turns. Now the number in the request pays off: **many ask at the same time, and the number tells who gets the answer.** This is called **multiplexing**. HTTP/2 does it in just this way.

```mermaid
sequenceDiagram
  participant A as goroutine A
  participant B as goroutine B
  participant C as client
  participant S as server
  A->>C: Get latte
  C->>S: 1: Get latte
  B->>C: Get cake
  C->>S: 2: Get cake
  S->>C: 1: 7
  C->>A: 7
  S->>C: 2: 12
  C->>B: 12
```

We build it in three small files.

**First: what must a client remember?** The connection, the next number, and a map: which number belongs to which waiting goroutine? Each one waits at its own channel:

```boxes
title The map "waiting" while three goroutines ask
row number
seg 7 | asked for latte | blue | 4
seg 8 | asked for cake | orange | 4
seg 9 | asked for tea | green | 4
row where the answer goes
seg channel of A | | blue | 4
seg channel of B | | orange | 4
seg channel of C | | green | 4
```

```go title="shelf/client/client.go"
// Package client talks to a shelf server over one shared connection.
package client

import (
	"context"
	"errors"
	"net"
	"sync"

	"example.com/shelf/wire"
)

var (
	ErrNotFound = errors.New("shelf: not found")
	ErrClosed   = errors.New("shelf: connection closed")
)

// Client may be used by many goroutines at the same time.
type Client struct {
	conn net.Conn

	writing sync.Mutex // one frame after the other

	mu      sync.Mutex // guards the fields below
	next    uint32
	waiting map[uint32]chan wire.Response
	err     error // why the connection is dead
}

func Dial(ctx context.Context, addr string) (*Client, error) {
	conn, err := new(net.Dialer).DialContext(ctx, "tcp", addr)
	if err != nil {
		return nil, err
	}
	c := &Client{conn: conn, waiting: map[uint32]chan wire.Response{}}
	go c.readLoop()
	return c, nil
}

func (c *Client) Close() error { return c.conn.Close() }
```

Why two locks? Writing into the network may take long. Meanwhile, `readLoop` must get at the map, because answers for others are coming in. With one lock for both, everybody would wait for the slowest.

**Second: one goroutine reads for all.** It takes the number out of each answer and puts the answer into the right channel. If the connection breaks, `fail` wakes up everybody:

```go title="shelf/client/loop.go"
package client

import (
	"bufio"
	"fmt"

	"example.com/shelf/frame"
	"example.com/shelf/wire"
)

// readLoop is the only one that reads. It hands out the answers.
func (c *Client) readLoop() {
	r := bufio.NewReader(c.conn)
	for {
		b, err := frame.Read(r)
		if err != nil {
			c.fail(err)
			return
		}
		resp, err := wire.DecodeResponse(b)
		if err != nil {
			c.fail(err)
			return
		}
		c.mu.Lock()
		ch := c.waiting[resp.ID]
		delete(c.waiting, resp.ID)
		c.mu.Unlock()
		if ch != nil { // nil: the asker has given up meanwhile
			ch <- resp // has room for one, never blocks
		}
	}
}

// fail wakes up all who are still waiting.
func (c *Client) fail(err error) {
	c.conn.Close()
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.err == nil {
		c.err = fmt.Errorf("%w: %w", ErrClosed, err)
	}
	for id, ch := range c.waiting {
		close(ch)
		delete(c.waiting, id)
	}
}
```

(Two `%w` in one `Errorf` are allowed: `errors.Is` then finds both, `ErrClosed` and the cause.)

**Third: ask.** Take a number, put your channel into the map, send, wait. `Get` and `Put` are only a thin cover around it:

```go title="shelf/client/do.go"
package client

import (
	"context"
	"errors"
	"fmt"
	"time"

	"example.com/shelf/frame"
	"example.com/shelf/wire"
)

func (c *Client) do(ctx context.Context, req wire.Request) (wire.Response, error) {
	ch := make(chan wire.Response, 1)
	c.mu.Lock()
	if c.err != nil {
		defer c.mu.Unlock()
		return wire.Response{}, c.err
	}
	c.next++
	req.ID = c.next
	c.waiting[req.ID] = ch
	c.mu.Unlock()

	forget := func() {
		c.mu.Lock()
		delete(c.waiting, req.ID)
		c.mu.Unlock()
	}
	b, err := req.Encode()
	if err != nil {
		forget()
		return wire.Response{}, err
	}
	c.writing.Lock()
	c.conn.SetWriteDeadline(time.Now().Add(5 * time.Second))
	err = frame.Write(c.conn, b)
	c.writing.Unlock()
	if errors.Is(err, frame.ErrTooLarge) {
		forget() // nothing was sent, the connection is still fine
		return wire.Response{}, err
	}
	if err != nil {
		c.fail(err) // perhaps half a frame has gone out: unusable
		return wire.Response{}, err
	}

	select {
	case resp, ok := <-ch:
		if !ok {
			c.mu.Lock()
			defer c.mu.Unlock()
			return wire.Response{}, c.err
		}
		return resp, nil
	case <-ctx.Done():
		forget()
		return wire.Response{}, ctx.Err()
	}
}

func (c *Client) Get(ctx context.Context, key string) ([]byte, error) {
	resp, err := c.do(ctx, wire.Request{Cmd: wire.Get, Key: key})
	switch {
	case err != nil:
		return nil, err
	case resp.Status == wire.NotFound:
		return nil, ErrNotFound
	case resp.Status != wire.OK:
		return nil, fmt.Errorf("shelf: %s", resp.Value)
	}
	return resp.Value, nil
}

func (c *Client) Put(ctx context.Context, key string, value []byte) error {
	resp, err := c.do(ctx, wire.Request{Cmd: wire.Put, Key: key, Value: value})
	if err == nil && resp.Status != wire.OK {
		err = fmt.Errorf("shelf: %s", resp.Value)
	}
	return err
}
```

Read it with three questions, which you should ask about every such client:

1. **Who gives up, and what is left behind?** An asker whose context ends deletes their entry. If the answer comes later, nobody is there, and it's thrown away. The channel has room for one, so `readLoop` never hangs.
2. **What happens to all others if the connection breaks?** `fail` closes all channels. Without it, a thousand goroutines would wait for ever.
3. **What if half a frame was sent?** Then the connection is worthless. Continuing would mix frames. Better to throw it away.

If a `Put` ends with an error, **you don't know whether it has happened.** Perhaps only the answer was lost. Remember this: the whole [lesson on queues](/programming/go/42-message-queue/) is about it.

## Step 5: put it together and measure

```go title="shelf/server/store.go"
package server

import (
	"slices"
	"sync"

	"example.com/shelf/wire"
)

// Memory returns a handler that keeps everything in memory.
func Memory() Handler {
	var mu sync.RWMutex
	values := map[string][]byte{}
	return func(r wire.Request) wire.Response {
		switch r.Cmd {
		case wire.Get:
			mu.RLock()
			defer mu.RUnlock()
			v, ok := values[r.Key]
			if !ok {
				return wire.Response{Status: wire.NotFound}
			}
			return wire.Response{Value: v}
		case wire.Put:
			mu.Lock()
			defer mu.Unlock()
			values[r.Key] = slices.Clone(r.Value)
			return wire.Response{}
		}
		return wire.Response{Status: wire.Failed, Value: []byte("unknown command")}
	}
}
```

```go title="shelf/client/client_test.go"
package client_test

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"sync"
	"testing"
	"time"

	"example.com/shelf/client"
	"example.com/shelf/server"
	"example.com/shelf/wire"
)

// start runs a real server on a free port and returns its address
// and a function that stops it and waits for the end.
// testing.TB fits both, *testing.T and *testing.B.
func start(t testing.TB, h server.Handler) (string, func()) {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	s := &server.Server{Handle: h, Log: slog.New(slog.DiscardHandler), MaxConns: 100, Idle: 300 * time.Millisecond}
	done := make(chan error, 1)
	go func() { done <- s.Serve(ctx, l) }()
	stop := sync.OnceFunc(func() { // only the first call does anything
		cancel()
		if err := <-done; err != nil {
			t.Error(err)
		}
	})
	t.Cleanup(stop)
	return l.Addr().String(), stop
}

func dial(t testing.TB, addr string) *client.Client {
	c, err := client.Dial(context.Background(), addr)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { c.Close() })
	return c
}

func TestManyAtOnce(t *testing.T) {
	addr, _ := start(t, server.Memory())
	c := dial(t, addr)
	ctx := t.Context()
	var wg sync.WaitGroup
	for i := range 500 {
		wg.Go(func() {
			key := fmt.Sprint("cake", i)
			if err := c.Put(ctx, key, []byte(key)); err != nil {
				t.Error(err)
			}
			if v, err := c.Get(ctx, key); err != nil || string(v) != key {
				t.Errorf("%s: got %q, %v", key, v, err)
			}
		})
	}
	wg.Wait()
	if _, err := c.Get(ctx, "nothing"); !errors.Is(err, client.ErrNotFound) {
		t.Error(err)
	}
}

func TestSilentGuestIsSentAway(t *testing.T) {
	addr, _ := start(t, server.Memory())
	conn, err := net.Dial("tcp", addr)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	conn.SetReadDeadline(time.Now().Add(3 * time.Second))
	start := time.Now()
	_, err = conn.Read(make([]byte, 1)) // we say nothing
	if d := time.Since(start); d > 2*time.Second {
		t.Errorf("still connected after %v, %v", d, err)
	}
}

func TestStopFinishesTheRequest(t *testing.T) {
	begun := make(chan bool)
	addr, stop := start(t, func(wire.Request) wire.Response {
		close(begun)
		time.Sleep(100 * time.Millisecond)
		return wire.Response{Value: []byte("ready")}
	})
	c := dial(t, addr)
	go func() {
		<-begun
		stop()
	}()
	v, err := c.Get(t.Context(), "slow")
	if err != nil || string(v) != "ready" {
		t.Errorf("got %q, %v", v, err)
	}
	time.Sleep(50 * time.Millisecond)
	if _, err := c.Get(t.Context(), "more"); !errors.Is(err, client.ErrClosed) {
		t.Errorf("after the stop: %v", err)
	}
}

func BenchmarkOneAfterTheOther(b *testing.B) {
	addr, _ := start(b, server.Memory())
	c := dial(b, addr)
	for b.Loop() {
		c.Get(b.Context(), "latte")
	}
}

func BenchmarkHundredShareOne(b *testing.B) {
	addr, _ := start(b, server.Memory())
	c := dial(b, addr)
	b.SetParallelism(25) // times GOMAXPROCS
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			c.Get(b.Context(), "latte")
		}
	})
}
```

```bash
cd ~/code/shelf
go vet ./... && go test -race ./...
go test ./client -run '^$' -bench . | grep Benchmark
```

```text title="Example run"
ok  	example.com/shelf/client	1.482s
ok  	example.com/shelf/frame	(cached)
?   	example.com/shelf/server	[no test files]
ok  	example.com/shelf/wire	(cached)
BenchmarkOneAfterTheOther-4   	   46526	     26535 ns/op
BenchmarkHundredShareOne-4    	  135020	      7692 ns/op
```

With a hundred callers on **one** connection, each request costs about a third. The program does not get faster at thinking. It carries many letters in one trip to the post office.

## Step 6: talk to it by hand

A service on a port and a tiny client for the command line:

```go title="shelf/main.go"
package main

import (
	"context"
	"fmt"
	"log/slog"
	"net"
	"os"
	"os/signal"
	"syscall"
	"time"

	"example.com/shelf/client"
	"example.com/shelf/server"
)

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(args []string) error {
	const addr = "127.0.0.1:18040"
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	switch {
	case len(args) == 1 && args[0] == "serve":
		l, err := net.Listen("tcp", addr)
		if err != nil {
			return err
		}
		s := &server.Server{Handle: server.Memory(), Log: slog.Default(), MaxConns: 1000, Idle: time.Minute}
		return s.Serve(ctx, l)
	case len(args) == 2 && args[0] == "get":
		c, err := client.Dial(ctx, addr)
		if err != nil {
			return err
		}
		defer c.Close()
		v, err := c.Get(ctx, args[1])
		if err == nil {
			fmt.Printf("%s\n", v)
		}
		return err
	case len(args) == 3 && args[0] == "put":
		c, err := client.Dial(ctx, addr)
		if err != nil {
			return err
		}
		defer c.Close()
		return c.Put(ctx, args[1], []byte(args[2]))
	}
	return fmt.Errorf("usage: shelf serve | get KEY | put KEY VALUE")
}
```

```bash
cd ~/code/shelf
go build -o shelf .
./shelf serve > log.txt 2>&1 & p=$!
sleep 1
./shelf put cake 12
./shelf get cake
./shelf get beer
echo "--- raw bytes: number 7, get, cake"
printf '\0\0\0\x0b\0\0\0\x07\x01\0\x04cake' | timeout 1 nc 127.0.0.1 18040 | od -An -tx1
echo "--- a browser at the wrong door"
curl -s http://127.0.0.1:18040/ || echo "curl: exit code $?"
kill $p; sleep 0.3
grep -o 'connection ended.*' log.txt | sed 's/from=[^ ]*/from=.../'
```

```text title="Example run"
12
shelf: not found
--- raw bytes: number 7, get, cake
 00 00 00 07 00 00 00 07 00 31 32
--- a browser at the wrong door
curl: exit code 52
connection ended from=... err="frame: too large: 1195725856 bytes announced"
```

The answer of the server, in bytes (`od -An -tx1` shows each one as two hexadecimal digits): length `00 00 00 07`, number `00 00 00 07`, status `00`, and `31 32`, that's `12`. You read a binary protocol with your own eyes.

## In depth: what else belongs to a protocol

### What the error messages mean

| Message | What happened |
| --- | --- |
| `EOF` | the other side has closed its direction, politely. (A connection has two directions. `CloseWrite` says "I have finished sending, but I'm still listening") |
| `unexpected EOF` | it closed in the middle of a message |
| `connection reset by peer` | it closed although your bytes were still unread, or the program there has died |
| `broken pipe` | you write to a connection that is already gone. (The signal `SIGPIPE` doesn't kill you here, only [on the standard output](/programming/go/27-command-line-tools/#when-the-reader-goes-away). So look at the error, and stop working for this guest) |
| `connection refused` | nobody listens at this port |
| `i/o timeout` | your deadline ran out |
| `use of closed network connection` | **you** closed it yourself, from another goroutine (`net.ErrClosed`) |

### Nagle and keep-alive

Two old settings of TCP that you should know by name:

- **Nagle's algorithm** holds back small packets in the hope that more will come. For requests and answers, this can cost 40 ms each time. Go switches it **off** (`TCP_NODELAY`). So you must collect small things yourself: `bufio.Writer`.
- **Keep-alive** asks the system on the other side at intervals whether it's still there. Go switches it on, every 15 seconds. It notices a computer that is gone, but not a program that hangs. For this, protocols have their own **ping**.

### Versions

One day you'll want to change something. Old and new will then run at the same time, always. So plan it from the first day:

- **A greeting**: the first bytes name protocol and version (`SHELF 1`). Then a browser at the wrong door also gets a sensible answer.
- **Unknown commands get an error and no hanging up**. This is how a new client finds out that the server is old. Ours does it: `unknown command`.
- **Length fields for everything that may grow**, so that old programs can skip what they don't know. [Protobuf](/programming/go/31-grpc/) is built around this idea.

### Encryption

`tls.Listen` instead of `net.Listen`, `tls.Dialer` instead of `net.Dialer`. Both return a `net.Conn`, and nearly nothing else in this lesson changes. That's the reward for small interfaces. Without TLS, never leave the own machine.

```go norun
// The server: its certificate, and whom it lets in.
cert, err := tls.LoadX509KeyPair("shelf.crt", "shelf.key")
l, err := tls.Listen("tcp", ":18040", &tls.Config{
	Certificates: []tls.Certificate{cert},
	ClientCAs:    pool,                          // only certificates signed by this authority ...
	ClientAuth:   tls.RequireAndVerifyClientCert, // ... and nobody without one (mTLS)
})

// The till: which server it trusts, and its own certificate.
d := &tls.Dialer{Config: &tls.Config{RootCAs: pool, Certificates: []tls.Certificate{till}}}
conn, err := d.DialContext(ctx, "tcp", "shelf.bluecup.example:18040")
```

`pool` is an `x509.NewCertPool()` into which you put the certificate of your authority with `AppendCertsFromPEM`. For a normal server without certificates for the guests, leave out the two lines with `Client`.

Three differences remain:

- **`Accept` returns before the greeting.** The TLS handshake happens at the first `Read` or `Write`. So the read deadline must already be set, or a guest who connects and says nothing holds your goroutine for ever.
- **The refusal comes late.** With TLS 1.3, a till **without** a certificate gets a connection from `DialContext` without an error, and even its first `Write` succeeds. Only the first `Read` says `remote error: tls: certificate required`. So test this door with a real question and answer. If you only test the dialling, you believe that everybody is let in.
- **`CloseWrite`**: the connection is a `*tls.Conn` now, no `*net.TCPConn`. The type assertion from further below would panic. Both types have the method, so ask for an interface: `conn.(interface{ CloseWrite() error })`.

### When UDP?

UDP has borders: one `WriteTo` is one `ReadFrom`. But packets may be lost, doubled or overtaken. It's good for questions where only the newest counts (metrics, voice, position), or as a basis for something of your own (QUIC, HTTP/3). In Go: `net.ListenPacket("udp", addr)`.

```go title="udp/main.go"
package main

import (
	"fmt"
	"net"
)

func main() {
	server, err := net.ListenPacket("udp", "127.0.0.1:0") // 0: any free port
	if err != nil {
		fmt.Println(err)
		return
	}
	defer server.Close()
	go func() {
		buf := make([]byte, 8)
		for {
			n, from, err := server.ReadFrom(buf) // how many bytes, and from whom
			if err != nil {
				return
			}
			server.WriteTo(append([]byte("got "), buf[:n]...), from)
		}
	}()

	till, err := net.Dial("udp", server.LocalAddr().String())
	if err != nil {
		fmt.Println(err)
		return
	}
	defer till.Close()
	answer := make([]byte, 100)
	for _, order := range []string{"tea", "a very large cake"} {
		fmt.Fprint(till, order)
		n, _ := till.Read(answer)
		fmt.Printf("%q\n", answer[:n])
	}
}
```

```text
"got tea"
"got a very l"
```

There is no `Accept`: one socket for all guests, and `from` says who it was. Look at the second answer. The buffer had only 8 bytes, and **the rest of the packet is thrown away**, not kept for the next `ReadFrom`. So make it large enough: 65,535 bytes always suffice. And in real life, set a deadline before you read the answer, because it may never come.

### Text or binary?

Redis takes a middle way: `*2\r\n$3\r\nGET\r\n$4\r\ncake\r\n`. "2 parts; 3 bytes: GET; 4 bytes: cake". Readable **and** with lengths. If you ever have to invent a small protocol, that is a good example.

## Exercises

**Recall**

1. What does TCP guarantee, and what not?
2. What is the difference between `r.Read(buf)` and `io.ReadFull(r, buf)`?
3. When is `io.EOF` no error?

**Apply**

4. Add the command `Delete`.
5. Write `ReadLine` framing for a text protocol with `bufio.Scanner`, at most 1 KB per line. What happens with a longer line?
6. Write the first bytes `SHELF 1\n` as a greeting, and check them on the server.

**Troubleshoot**

7. In the log: `frame: too large: 1195725856 bytes announced`. What was it?
8. The number of connections of a server grows by some hundred per day and never falls. The tills are in cars. Why?
9. The client works, but each request takes exactly 40 ms. What do you suspect?

**Design**

10. Would you build the stock server for five tills with your own protocol?
11. Our server works through the requests of one connection in order. One request takes 2 seconds. What happens to the others, and what can you do?
12. How do you change the format of the key length from 2 to 4 bytes, with 500 tills in the field?

<details>
<summary>Solutions</summary>

1. All bytes, in order, or an error. No borders, no delivery time, and no information about whether the program on the other side has processed them.
2. `Read` returns what is there, at least one byte (or an error). `ReadFull` returns only when the buffer is full, or with an error.
3. When it comes exactly between two messages: the other side has finished.
4. `Delete Command = 3`, in the handler `delete(values, r.Key)` under the lock, a method on the client. An old server answers `unknown command`.
5. `s.Buffer(make([]byte, 0, 1024), 1024)`. `Scan` returns `false`, `s.Err()` is `bufio.ErrTooLong`. Then hang up.
6. The client writes it after `Dial`, the server reads 8 bytes with `io.ReadFull` before the loop and compares. If it doesn't fit: hang up with a log entry.
7. The number is `GET ` in letters: an HTTP client, often a health check of the load balancer.
8. The cars drive out of the network, nobody says goodbye. The server waits for ever: there is no read deadline, **and** keep-alive is switched off too (Go has it on by default), or something in between, such as a proxy, answers for the car.
9. Nagle together with delayed acknowledgements: head and content are sent in two small writes, and somebody has switched `NoDelay` off, or the other side isn't written in Go. Send in one write.
10. No. HTTP with JSON is quite enough, everybody can test it with `curl`, and TLS, limits and load balancers are there. A protocol of your own only when measurements demand it.
11. They wait: "head-of-line blocking". The server can handle each request in a goroutine of its own (with a limit), and writes the answers under a lock in any order. The numbers make it possible. But then `Put` and a later `Get` on the same connection may overtake each other.
12. With a version in the greeting. The new server speaks both. Then update the tills step by step. When the last version 1 is gone from the metrics, the old code can go.

</details>

## Break-fix scenario

Time limit: 40 minutes. Run `bash ~/learn/labs/programming/go/40-network-protocols/break.sh`. It makes `~/code/broken40`. Run the tests as it says.

**What Lena reports:** "In the shop, everything works. In the harbour with the bad wireless, the tills get nonsense. And yesterday, somebody opened the address in the browser, and the server was gone. Memory, says Tom."

<details>
<summary>Solution</summary>

1. `ReadMessage` calls `r.Read(buf)` once and believes that everything is there. `io.ReadFull` for the head and for the content.
2. The length isn't checked before `make`. Set a limit (`MaxSize`), then return an error.
3. A connection that ends in the middle of a message returned `io.EOF`, as if all were fine. `io.ErrUnexpectedEOF` for a missing content.
4. A silent guest keeps the only place for ever: `SetReadDeadline` before each message.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does TCP deliver?
- Messages, one per `Write`
+ A stream of bytes in the right order
- Packets of 1500 bytes
! The borders must be marked by your protocol.

? What is the marking of message borders called? Type the word.
= framing
! With a sign, a length, or a fixed size.

? Which function reads until the buffer is full? Type it with its package.
= io.ReadFull
= ReadFull
! A bare `Read` may return less at any time.

? Four bytes announce a length of 3 GB. What do you do first?
- `make([]byte, n)`
+ Compare with a maximum
- Read on
! The number comes from a stranger.

? The connection ends in the middle of a message. Which error fits? Type it.
= io.ErrUnexpectedEOF
= ErrUnexpectedEOF
= unexpected EOF
! `io.EOF` would say: all fine, finished.

? A guest connects and never says anything. What helps?
- A larger buffer
+ `SetReadDeadline`
- More goroutines
! Otherwise the connection stays for ever.

? Why does each request in our protocol have a number?
- For counting
+ So that many callers can share a connection and each gets their answer
- For encryption
! That is multiplexing.

? "invalid length 1195725856". Who knocked?
+ Something that speaks HTTP
- A hacker with much memory
- The database
! These are the letters `GET `.

? A `Put` ends with "connection reset". Was the value stored?
- No
- Yes
+ Nobody knows
! Perhaps only the answer was lost.

? What do two lines with `r.Buffered() == 0` bring?
- Encryption
+ Many answers go out in one packet
- Smaller messages
! Only when no request is waiting any more is everything sent.
```

## Common mistakes

- **`conn.Read` once, and hoping.** Works on `127.0.0.1`, fails in the wireless network.
- **No deadline.** Go sets none by itself for a `net.Conn`. And a broken line doesn't always report itself. If a firewall suddenly swallows the packets of an **open** connection, `Write` still succeeds, because it only puts the bytes into the box of the kernel. Nobody says goodbye, and a `Read` without a deadline waits for many minutes, or for ever. Test this too: with a rule that **drops** packets (`DROP`) while connections are in use, not only with one that refuses new ones.
- **Two goroutines write at the same time.** The bytes don't mix within one `Write`, but frames out of two writes do. One lock, or one goroutine that writes.
- **Continuing after an error in the frame.** Hang up. A new connection costs a millisecond.
- **Trusting the length.** Any length, any number, any index from outside.

## In production

- **Look at the wire:** `tcpdump` and Wireshark show each byte. For your own protocol, a small program that prints frames is worth its weight in gold.
- **Metrics:** open connections, bytes, requests per command, hung up because of what. Connections that only grow are a leak.
- **Load balancers** spread connections, not requests. With few long connections, one server gets everything. This is [lesson 43](/programming/go/43-load-balancer/).
- **Behind NAT and firewalls**, quiet connections are cut after some minutes, without a word. Ping, or reconnect.

## The same idea in other languages

- **Python:** `asyncio.StreamReader.readexactly(n)` is `io.ReadFull`, and `struct.unpack(">I", b)` is `binary.BigEndian.Uint32`.
- **Rust:** `read_exact` in the standard library, and `LengthDelimitedCodec` in `tokio-util` is our package `frame`.
- **Everywhere:** the same four mistakes. No framing, no limit, no deadline, no plan for versions.

## Oral questions

1. *Why does one `Write` not fit to one `Read`?* Strong answer: stream, segments, buffers, framing, three ways. ([Basics](#the-basics-first))
2. *What must a TCP server protect itself against?* Strong answer: size, silence, slow reading, number of connections, nonsense; stopping cleanly. ([Step 3](#step-3-the-server))
3. *How do a hundred goroutines share one connection?* Strong answer: number, one reader, map, write lock, what happens at a break. ([Step 4](#step-4-a-client-for-many))
4. *A connection hangs. What do you check?* Strong answer: deadlines, keep-alive, buffers full, NAT, goroutine profile, tcpdump. ([Error messages](#what-the-error-messages-mean))
5. *How do you change a protocol that is in use?* Strong answer: version, unknown commands, both at the same time, measure, remove. ([Versions](#versions))

## Cheat sheet

| Task | How |
| --- | --- |
| Listen, accept | `l, err := net.Listen("tcp", addr)`, `c, err := l.Accept()` |
| Connect | `new(net.Dialer).DialContext(ctx, "tcp", addr)` |
| Read exactly n bytes | `io.ReadFull(r, buf)` |
| Number to bytes and back | `binary.BigEndian.AppendUint32(b, n)`, `.Uint32(b)` |
| Patience | `c.SetReadDeadline(time.Now().Add(d))`, before each message |
| Wake a waiting `Read` | `c.SetReadDeadline(time.Now())` |
| Was it the deadline? | `errors.Is(err, os.ErrDeadlineExceeded)` |
| Close one direction | `c.(*net.TCPConn).CloseWrite()` |
| Torn data in a test | `iotest.OneByteReader(r)` |
| A connection without a network | `a, b := net.Pipe()` |
| Look at bytes | `nc host port`, `od -An -tx1`, `tcpdump -X` |

## Primary sources

- [Package `net`](https://pkg.go.dev/net) and [`encoding/binary`](https://pkg.go.dev/encoding/binary)
- [RFC 9293: Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc9293)
- [Redis serialization protocol](https://redis.io/docs/latest/develop/reference/protocol-spec/): a good protocol to read
- [PostgreSQL: message formats](https://www.postgresql.org/docs/current/protocol-message-formats.html)

```next
The tills in the harbour show 12, and it is 12. Always.
On Friday evening, the cleaner pulls out a plug, for the vacuum cleaner. It was the plug of the server. A minute later it's running again, and all tills ask: "How many slices of cake?" "Which cake?" asks the server. It has kept everything in memory. So write it to the disk! But what if the plug is pulled just **while** you are writing? In the middle of a word? The next lesson is about exactly this half second.
/programming/go/41-storage-engine/ | A storage engine
```
