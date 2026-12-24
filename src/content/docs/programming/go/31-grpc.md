---
title: gRPC
description: A contract that both sides sign, code that a program writes for you, streams, deadlines, and changes that break nothing.
sidebar:
  label: gRPC
  order: 31
---

*Tested with Go 1.27.5, grpc-go 1.86, protobuf 1.36 and Buf 1.76 on Linux (x86-64). Time: about 100 minutes with the exercises.*

```story
Monday, 9:12. The kitchen display shows "table 0" for all orders. Fifty lattes are standing on the counter, and nobody knows where they belong.
At 9:10, Lena's helper had tidied up: the field `table` is now called `tableNo`, "because that's clearer". On the side of the shop. The kitchen didn't know. Its [JSON](/programming/go/28-files-and-json/#what-the-json-does-not-say) had no `table` any more, so: 0. No error, on either side.
Two people who have only shaken hands. What is missing is a contract, on paper, and somebody who reads it before each change and says: "Stop, you can't do that."
```

```guess
? The same order once as JSON, once in the binary format of gRPC. JSON needs 37 bytes. And the binary format?
- 35
- 25
+ 11
! Names of fields are not sent. The contract says that number 1 is the table, so the number is enough. That saves space, and it has a consequence: you may rename a field, but never change its number.
```

## The basics first

**gRPC** makes a call to another computer look like a call of a function. The heart is a file with the contract. It is called `.proto` and is written in a small language of its own:

```bash
mkdir -p ~/code/kitchen/kitchenpb && cd ~/code/kitchen
go mod init example.com/kitchen
cat > kitchenpb/kitchen.proto <<'END'
syntax = "proto3";

package kitchen.v1;

option go_package = "example.com/kitchen/kitchenpb";

// Kitchen takes orders and tells when they are ready.
service Kitchen {
  rpc Cook(CookRequest) returns (CookResponse);
  rpc Watch(WatchRequest) returns (stream Event);
}

message CookRequest {
  int32 table = 1;
  string thing = 2;
  int32 count = 3;
}

message CookResponse {
  int64 order_id = 1;
}

message WatchRequest {
  int32 table = 1;
}

message Event {
  int64 order_id = 1;
  string text = 2;
}
END
```

The head says: `proto3` is the version of the language, `package kitchen.v1` is the name of the contract on the wire (with a version, so that a `v2` can stand beside it later), and `go_package` is the address under which Go programs import the generated code.

- **`service`** lists the functions. `rpc Cook(CookRequest) returns (CookResponse)` is one of them.
- **`message`** describes data, like a struct.
- **`= 1`, `= 2`** are not values! They are the **numbers of the fields**. They go over the wire, the names don't.
- **`stream`** means: not one answer, but many, one after the other.

Now a program writes the Go code. You need the tools once, and a small settings file:

```bash norun
go install github.com/bufbuild/buf/cmd/buf@latest
go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
export PATH=$PATH:$(go env GOPATH)/bin
```

```bash
cd ~/code/kitchen
cat > buf.yaml <<'END'
version: v2
modules:
  - path: .
breaking:
  use: [WIRE_JSON]
END
cat > buf.gen.yaml <<'END'
version: v2
plugins:
  - local: protoc-gen-go
    out: .
    opt: paths=source_relative
  - local: protoc-gen-go-grpc
    out: .
    opt: paths=source_relative
END
buf generate && ls kitchenpb
grep -A4 '^type KitchenServer interface' kitchenpb/kitchen_grpc.pb.go
```

```text
kitchen.pb.go
kitchen.proto
kitchen_grpc.pb.go
type KitchenServer interface {
	Cook(context.Context, *CookRequest) (*CookResponse, error)
	Watch(*WatchRequest, grpc.ServerStreamingServer[Event]) error
	mustEmbedUnimplementedKitchenServer()
}
```

What is in the two settings files?

| Line | Meaning |
| --- | --- |
| `modules: - path: .` | the contracts lie in this directory |
| `breaking: use: [WIRE_JSON]` | how strict `buf breaking` is, see [below](#changes-that-break-nothing) |
| `local: protoc-gen-go` | the program that writes the code, here the one for messages |
| `out: .` | where to put it |
| `opt: paths=source_relative` | next to the `.proto` file, not in a folder named after `go_package` |

- **`kitchen.pb.go`** contains the messages as Go types: `kitchenpb.CookRequest` with fields and `GetTable()`. The `Get...` methods have a purpose: they also work on `nil`. So `order.GetGuest().GetName()` never crashes, even if no guest was sent. (Don't compare messages with `==` but with `proto.Equal`.)
- **`kitchen_grpc.pb.go`** contains the client, and an interface that your server must fulfil.
- You never change these two files by hand. You change the `.proto` and generate again. They do belong in Git, so that others can build without the tools.

```mermaid
flowchart LR
  P["kitchen.proto: the contract"] --> B["buf generate"]
  B --> G1["Go client"]
  B --> G2["Go server interface"]
  B -.-> O["Python, Java, Rust, ..."]
```

Now fill it with life. The server:

```bash
cd ~/code/kitchen
mkdir -p cook
cat > cook/cook.go <<'END'
// Package cook is the kitchen: the server side of the contract.
package cook

import (
	"context"
	"fmt"
	"sync/atomic"
	"time"

	"example.com/kitchen/kitchenpb"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

type Server struct {
	kitchenpb.UnimplementedKitchenServer
	last atomic.Int64
	Pace time.Duration
}

func (s *Server) Cook(ctx context.Context, r *kitchenpb.CookRequest) (*kitchenpb.CookResponse, error) {
	if r.GetTable() < 1 {
		return nil, status.Error(codes.InvalidArgument, "table must be 1 or more")
	}
	if r.GetThing() == "fish" {
		return nil, status.Error(codes.NotFound, "we are a café, not a harbour")
	}
	select {
	case <-time.After(s.Pace):
	case <-ctx.Done():
		return nil, status.FromContextError(ctx.Err()).Err()
	}
	return &kitchenpb.CookResponse{OrderId: s.last.Add(1)}, nil
}

func (s *Server) Watch(r *kitchenpb.WatchRequest, stream grpc.ServerStreamingServer[kitchenpb.Event]) error {
	for i, text := range []string{"accepted", "on the stove", "ready"} {
		ev := &kitchenpb.Event{OrderId: 1, Text: fmt.Sprintf("%d. %s", i+1, text)}
		if err := stream.Send(ev); err != nil {
			return err
		}
	}
	return nil
}
END
cat > main.go <<'END'
package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"time"

	"example.com/kitchen/cook"
	"example.com/kitchen/kitchenpb"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
)

func main() {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		log.Fatal(err)
	}
	srv := grpc.NewServer()
	kitchenpb.RegisterKitchenServer(srv, &cook.Server{Pace: 20 * time.Millisecond})
	go srv.Serve(l)
	defer srv.GracefulStop()

	conn, err := grpc.NewClient(l.Addr().String(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatal(err)
	}
	defer conn.Close()
	kitchen := kitchenpb.NewKitchenClient(conn)

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	resp, err := kitchen.Cook(ctx, &kitchenpb.CookRequest{Table: 4, Thing: "latte", Count: 2})
	fmt.Println("order", resp.GetOrderId(), err)

	_, err = kitchen.Cook(ctx, &kitchenpb.CookRequest{Table: 4, Thing: "fish"})
	fmt.Println(status.Code(err), "|", status.Convert(err).Message())

	short, cancel2 := context.WithTimeout(ctx, 5*time.Millisecond)
	defer cancel2()
	_, err = kitchen.Cook(short, &kitchenpb.CookRequest{Table: 4, Thing: "tea"})
	fmt.Println(status.Code(err))

	events, err := kitchen.Watch(ctx, &kitchenpb.WatchRequest{Table: 4})
	if err != nil {
		log.Fatal(err)
	}
	for {
		ev, err := events.Recv()
		if errors.Is(err, io.EOF) {
			break
		}
		if err != nil {
			log.Fatal(err)
		}
		fmt.Println(ev.GetText())
	}
}
END
go mod tidy 2>/dev/null; go run .
```

Two lines that you will see in every gRPC program:

- **`kitchenpb.UnimplementedKitchenServer`** inside `Server` has all functions of the contract and answers "not implemented". So your program still builds when the contract gets a new function. The generated interface forces you to put it in: that's what `mustEmbedUnimplementedKitchenServer` is for.
- **`insecure.NewCredentials()`** in the client means "without encryption". Fine on your own computer, never across a network.

```text
order 1 <nil>
NotFound | we are a café, not a harbour
DeadlineExceeded
1. accepted
2. on the stove
3. ready
```

`kitchen.Cook(ctx, ...)` looks like a normal function. Behind it: turn into bytes, send through the network, unpack on the other side, call your method, and all the way back.

:::tip[First visit?]
Run this example and change the contract once: a new field, generate again, use it. Then read [which changes are allowed](#changes-that-break-nothing). That is the real reason for gRPC.
:::

## Why this matters

Kubernetes talks to its container runtime through gRPC, and to its store etcd as well. So do most tools for traces and metrics. Between your own services, you win three things: a contract that is **checked while building**, small and quick messages, and streams in both directions. You pay with a build step, and with the fact that you can't simply look into it with `curl` any more.

## Objectives

After this page you can:

- write a contract with messages, services and streams
- generate code and build a server and a client with it
- use status codes and deadlines correctly
- change a contract without breaking old programs
- put interceptors around all calls, and test without a network
- say when plain HTTP with JSON is the better choice

## Prerequisites

- [HTTP servers](/programming/go/30-http-servers/)
- [Context](/programming/go/23-context/)
- [Interfaces](/programming/go/10-interfaces/)

## Mental model

```boxes
title What travels over the wire
row your code
seg CookRequest{Table: 4, Thing: "latte", Count: 2} | a Go value | blue
row Protocol Buffers
seg 08 04 12 05 6c 61 74 74 65 18 02 | field numbers and values, 11 bytes | green
row gRPC
seg /kitchen.v1.Kitchen/Cook, deadline, status | name of the function, frame | orange
row HTTP/2
seg one connection, many calls at the same time | streams | purple
row TLS and TCP
seg bytes | encrypted | gray
```

You see it yourself with a few lines:

```bash
cd ~/code/kitchen
mkdir -p wire
cat > wire/main.go <<'END'
package main

import (
	"encoding/json"
	"fmt"

	"example.com/kitchen/kitchenpb"
	"google.golang.org/protobuf/proto"
)

func main() {
	r := &kitchenpb.CookRequest{Table: 4, Thing: "latte", Count: 2}
	b, err := proto.Marshal(r)
	fmt.Printf("% x (%d bytes) %v\n", b, len(b), err)
	j, _ := json.Marshal(map[string]any{"table": 4, "thing": "latte", "count": 2})
	fmt.Printf("%s (%d bytes)\n", j, len(j))
}
END
go run ./wire
```

```text
08 04 12 05 6c 61 74 74 65 18 02 (11 bytes) <nil>
{"count":2,"table":4,"thing":"latte"} (37 bytes)
```

How do you read it? Before each field stands one number: **number of the field × 8 + kind**. Kind 0 is a number, kind 2 is something with a length. So field 1 as a number gives 1×8+0 = `08`, field 2 as a text 2×8+2 = 18, written in hexadecimal `12`, and field 3 as a number 24, in hexadecimal `18`.

Read it: `08` means "field 1, a number", then `04`. `12` means "field 2, something with a length", then the length `05`, then `latte`. `18` is "field 3, a number", then `02`. Nothing says "table". Without the contract, it's a riddle.

## In depth

### Status codes

gRPC has its own codes, 17 in total. These are the ones you need:

| Code | Meaning | Ask again? |
| --- | --- | --- |
| `OK` | worked | |
| `InvalidArgument` | your question is wrong, always | no |
| `NotFound`, `AlreadyExists` | | no |
| `FailedPrecondition` | not possible in this state (the order is already paid) | only after a change |
| `Aborted` | somebody else was faster (a conflict of versions) | not this call alone: read again, change again, write again |
| `PermissionDenied` | I know you, but you may not | no |
| `Unauthenticated` | who are you? | after logging in |
| `ResourceExhausted` | too much, too often | later |
| `Unavailable` | nobody there right now | **yes, that's exactly what it is for** |
| `DeadlineExceeded` | time over, perhaps it was done anyway | only if it can be repeated |
| `Internal`, `Unknown` | our bug | rather not |

A normal Go error returned by the server becomes `Unknown`, with its complete text. So inner details get outside. **At the border of the service, translate every error** into a `status.Error` with a fitting code. The original goes into the log. (If you have wrapped a `status.Error` with `%w`, its code survives. The text then contains everything.)

`status.Code(err)` reads the code, and it is `OK` for `nil`.

**More than a sentence.** Sometimes the caller must know **which** field was wrong, in a form that a program can read. A status can carry whole messages. The package `errdetails` from `google.golang.org/genproto/googleapis/rpc` contains the usual ones:

```bash
mkdir -p ~/code/details && cd ~/code/details
go mod init example.com/details 2> /dev/null
cat > main.go <<'END'
package main

import (
	"fmt"

	"google.golang.org/genproto/googleapis/rpc/errdetails"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

// The server.
func check(table int) error {
	if table >= 1 && table <= 40 {
		return nil
	}
	st, err := status.New(codes.InvalidArgument, "please check your order").WithDetails(
		&errdetails.BadRequest{FieldViolations: []*errdetails.BadRequest_FieldViolation{
			{Field: "table", Description: "must be 1 to 40"},
		}})
	if err != nil {
		return status.Error(codes.InvalidArgument, "please check your order")
	}
	return st.Err()
}

// The client.
func main() {
	st := status.Convert(check(400))
	fmt.Println(st.Code(), "|", st.Message())
	for _, d := range st.Details() {
		switch d := d.(type) {
		case *errdetails.BadRequest:
			for _, v := range d.GetFieldViolations() {
				fmt.Println(v.GetField()+":", v.GetDescription())
			}
		}
	}
}
END
go mod tidy 2> /dev/null; go run .
```

```text
InvalidArgument | please check your order
table: must be 1 to 40
```

### Deadlines travel along

With HTTP, each side only knows its own limit. With gRPC, the **remaining time** is sent with each call. If the shop has 2 seconds and has used 1.5 already, the kitchen gets a context with 0.5 seconds, and gives what is left on to the storeroom. If the time is over, all stop at once.

But only if somebody sets it. **A call without a deadline waits forever**, just as with `http.Get`. So: each call with `context.WithTimeout`. And on the server, always hand `ctx` on.

### Streams, in three directions

| Kind | In the contract | Example |
| --- | --- | --- |
| one question, one answer | `rpc Cook(A) returns (B)` | nearly everything |
| server sends many | `returns (stream B)` | news, large lists, logs |
| client sends many | `(stream A) returns (B)` | upload, measured values |
| both | `(stream A) returns (stream B)` | chat, `Watch` of etcd |

- **`Recv` returns `io.EOF`** when the other side is done as planned. Any other error is one.

- **`Send` can block.** If the other side reads slowly, some buffers fill up, and then `Send` waits. Nothing gets lost and the memory stays small, but your goroutine stands there. So never hold a lock while you call `Send`.
- **Stop reading early? Then cancel the context.** Otherwise the stream and its goroutine stay alive.
- **Streams are not magic.** If the connection breaks, the stream is over, and you must know yourself where to continue. For "give me 100 orders", a normal answer with pages (`page_token`) is simpler, and balances better.
- **Large messages:** more than 4 MB are refused by default. For files, a stream of pieces.

### Changes that break nothing

Old and new programs run at the same time, at least during an update. So both must understand each other. **The rules follow from the numbers:**

| Change | Allowed? |
| --- | --- |
| add a new field with a new number | yes. Old programs skip it. (But whoever reads the **JSON** form with `protojson` gets an error for unknown fields, unless they set `protojson.UnmarshalOptions{DiscardUnknown: true}`) |
| rename a field | on the wire yes. The Go code must be changed, and JSON clients break |
| remove a field | yes, if you **reserve** its number |
| change the number | **never** |
| change the type (`int32` to `string`) | no |
| use the number of a removed field again | **never.** Old programs would read a price as a table |

You don't need to know this by heart. `buf breaking` compares with an earlier version. Lena's helper again:

```bash
cd ~/code/kitchen
cp -r kitchenpb /tmp/old-contract
sed -i '/string thing = 2;/d; s/int32 count = 3;/string count = 3;/' kitchenpb/kitchen.proto
mkdir -p /tmp/old && rm -rf /tmp/old/* && mv /tmp/old-contract /tmp/old/kitchenpb
buf breaking --against /tmp/old | sed 's/ See https.*//'; echo "exit code ${PIPESTATUS[0]}"
cp /tmp/old/kitchenpb/kitchen.proto kitchenpb/
```

```text
kitchenpb/kitchen.proto:13:1:Previously present field "2" with name "thing" on message "CookRequest" was deleted without reserving the name "thing".
kitchenpb/kitchen.proto:13:1:Previously present field "2" with name "thing" on message "CookRequest" was deleted without reserving the number "2".
kitchenpb/kitchen.proto:15:3:Field "3" with name "count" on message "CookRequest" changed type from "int32" to "string".
exit code 100
```

In the pipeline, you compare with the main branch: `buf breaking --against '.git#branch=main'`. That's the person who reads the contract before each change. A message consists of file, line, column and the reason. Exit code 100 means "something would break", so the pipeline stops.

(`WIRE_JSON` in `buf.yaml` checks what goes over the wire, also as JSON. Without this line, `buf` takes `FILE`. This is stricter: it also protects the generated Go code, and forbids every removing.)

 Correctly removed, it looks like this:

```proto
message CookRequest {
  reserved 2;
  reserved "thing";
  int32 table = 1;
  int32 count = 3;
}
```

**And if you need a real break?** Then a new package, `kitchen.v2`, beside `kitchen.v1`. The server offers both, until the last old client has gone.

### Zero, or not given?

In `proto3`, a normal field with 0 is not sent at all. The receiver can't tell "0" from "not given": the same trap as with JSON. With `optional int32 tip = 4;`, Go gets a pointer (`*int32`), and `nil` says: not given.

An **enum**, a fixed list of values, looks like this:

```proto norun
enum Status {
  STATUS_UNSPECIFIED = 0;
  STATUS_OPEN = 1;
  STATUS_DONE = 2;
}

message Order {
  Status status = 1;
}
```

Every name has the prefix `STATUS_`, because all names of a package share one room. And it always begins with a value for "unknown", the 0. Otherwise each forgotten field silently means your first real value.

In Go, this becomes constants with the type in front, `pb.Status_STATUS_OPEN`, and `fmt.Println` shows `STATUS_OPEN`, not 1. A `repeated` field becomes a slice, and a `map<string, int32>` becomes a Go map. It is `nil` until you make it, so `make` before the first writing.

### Interceptors: the middleware of gRPC

Log, metrics, login for all calls:

```bash
cd ~/code/kitchen
cat > cook/log.go <<'END'
package cook

import (
	"context"
	"log/slog"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/status"
)

// Log writes one line for each call.
func Log(log *slog.Logger) grpc.UnaryServerInterceptor {
	return func(ctx context.Context, req any, info *grpc.UnaryServerInfo, next grpc.UnaryHandler) (any, error) {
		start := time.Now()
		resp, err := next(ctx, req)
		log.InfoContext(ctx, "call", "method", info.FullMethod, "code", status.Code(err).String(),
			"ms", time.Since(start).Milliseconds())
		return resp, err
	}
}
END
go vet ./...
```

You switch it on with `grpc.NewServer(grpc.ChainUnaryInterceptor(cook.Log(log), ...))`. For streams, there is `ChainStreamInterceptor`: **don't forget it**, or the log knows only half. On the client side, the same exists with `grpc.WithChainUnaryInterceptor`.

Additional data, like a token or the request number, travel as **metadata**, the headers of gRPC: `metadata.AppendToOutgoingContext(ctx, "x-request-id", id)` on one side, `metadata.FromIncomingContext(ctx)` on the other. The context values themselves do **not** travel along.

### Test it without a network

`bufconn` is a listener in memory. The whole way is tested, with codes and deadlines, but without a port:

```bash
cd ~/code/kitchen
cat > cook/cook_test.go <<'END'
package cook

import (
	"context"
	"net"
	"testing"

	"example.com/kitchen/kitchenpb"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
	"google.golang.org/grpc/test/bufconn"
)

func start(t *testing.T, s *Server) kitchenpb.KitchenClient {
	t.Helper()
	l := bufconn.Listen(1 << 20)
	srv := grpc.NewServer()
	kitchenpb.RegisterKitchenServer(srv, s)
	go srv.Serve(l)
	conn, err := grpc.NewClient("passthrough:///memory",
		grpc.WithContextDialer(func(ctx context.Context, _ string) (net.Conn, error) { return l.DialContext(ctx) }),
		grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { conn.Close(); srv.Stop() })
	return kitchenpb.NewKitchenClient(conn)
}

func TestCook(t *testing.T) {
	k := start(t, &Server{})
	tests := []struct {
		req  *kitchenpb.CookRequest
		code codes.Code
	}{
		{&kitchenpb.CookRequest{Table: 4, Thing: "latte"}, codes.OK},
		{&kitchenpb.CookRequest{Thing: "latte"}, codes.InvalidArgument},
		{&kitchenpb.CookRequest{Table: 4, Thing: "fish"}, codes.NotFound},
	}
	for _, tt := range tests {
		if _, err := k.Cook(t.Context(), tt.req); status.Code(err) != tt.code {
			t.Errorf("%v: %v, want %v", tt.req, err, tt.code)
		}
	}
}
END
go mod tidy 2>/dev/null; go test ./cook
```

```text title="Example run"
ok  	example.com/kitchen/cook	0.008s
```

`bufconn` is a network inside the memory. `passthrough:///` says to the client: don't look up this name, hand it on as it is. And `WithContextDialer` says: to connect, call my function. It leads directly to the listener in memory.

### One connection, and the trap behind it

`grpc.NewClient` connects only at the first call, and connects again by itself after a break. One `conn` is enough for the whole program: thousands of calls run through one HTTP/2 connection at the same time.

**And this is the trap.** Three kitchens stand behind a simple load balancer, which distributes *connections*. Your client opens **one**. So all calls go to one kitchen, for weeks. The two others are bored.

```scene
title One connection, one busy kitchen
c server 0,0.8 "shop" "one connection"
b balancer 45,0.8 "balancer" "counts connections"
k1 cafe 100,0 "kitchen 1" "100 %"
k2 cafe 100,0.8 "kitchen 2" "0 %"
k3 cafe 100,1.6 "kitchen 3" "0 %"
step The shop connects. The balancer picks kitchen 1. | c>b "connect" gray; b>k1 "connect" gray | hi b
step All calls run through this one connection. | c>b "10,000 calls" red; b>k1 "10,000 calls" red | hi k1
step With round_robin, the client itself knows all three and distributes each single call. | b>k1 "call" green; b>k2 "call" green; b>k3 "call" green | hi k1,k2,k3
```

Ways out: the client distributes by itself (address `dns:///kitchen:50051` and the setting `{"loadBalancingConfig":[{"round_robin":{}}]}` with `grpc.WithDefaultServiceConfig`; in Kubernetes, that needs a headless service), or a balancer that understands HTTP/2 (Envoy, a service mesh), or the server closes connections now and then (`keepalive.ServerParameters{MaxConnectionAge: 5 * time.Minute}`).

**`GOAWAY ... too_many_pings`, and all calls end with `Unavailable`?** The client may ask from time to time "are you still there?": `grpc.WithKeepaliveParams(keepalive.ClientParameters{Time: 30 * time.Second, Timeout: 10 * time.Second})`. This helps if a firewall forgets silent connections. But by default, the server allows one such ping in 5 minutes and hangs up on those who ask more often. So also tell the server: `grpc.KeepaliveEnforcementPolicy(keepalive.EnforcementPolicy{MinTime: 20 * time.Second})`.

### gRPC or JSON?

| Take gRPC | Take HTTP with JSON |
| --- | --- |
| between your own services | for browsers and strangers |
| many calls, streams | few calls, easy to look at with `curl` |
| several languages, one contract | simple tools, caches, proxies |

Both together is possible too: **ConnectRPC** serves gRPC and plain JSON from the same contract on the same port, and `grpc-gateway` puts a JSON door in front.

## Worked example: a safe change

The kitchen should also know whether an order is urgent. **How does this get into operation without a break?** Shop and kitchen are updated separately.

**Step 1: a new field, new number:** `bool urgent = 4;`. `buf breaking` is silent. **Step 2: what does the old kitchen do with it?** It skips number 4. Orders are cooked, only not faster. **Step 3: what does the new kitchen do with an old shop?** The field is missing, so `false`. Is that a good meaning for "not given"? Yes: not urgent. **Step 4: the order of the updates.** First the kitchen (it understands both), then the shop. In general: **first the one who reads, then the one who writes.**

And if it had been a field like `bool paid`? "Not given" would mean "not paid", and the old shop never says it. Then all its orders would be stopped. Here, you need `optional bool paid`, and for "not given" a rule of its own.

This thinking in steps is worth more than the tool. It also applies to JSON, to queues and to tables in a [database](/programming/go/32-databases/).

## Demo lab: look inside

Time: 20 minutes. You need the folder `~/code/kitchen`.

1. With **reflection**, a server tells its own contract. A second program: only the server, and it keeps running. New are the import of `reflection` and the line `reflection.Register(srv)`:

   ```bash
   cd ~/code/kitchen && mkdir -p server
   cat > server/main.go <<'END'
   package main

   import (
   	"log"
   	"net"

   	"example.com/kitchen/cook"
   	"example.com/kitchen/kitchenpb"
   	"google.golang.org/grpc"
   	"google.golang.org/grpc/reflection"
   )

   func main() {
   	l, err := net.Listen("tcp", "127.0.0.1:18051")
   	if err != nil {
   		log.Fatal(err)
   	}
   	srv := grpc.NewServer()
   	kitchenpb.RegisterKitchenServer(srv, &cook.Server{})
   	reflection.Register(srv)
   	log.Fatal(srv.Serve(l))
   }
   END
   go build -o kitchen-server ./server
   ```

2. `buf curl` is a `curl` for gRPC:

   (`--protocol grpc`, because `buf curl` otherwise speaks its own dialect. `--http2-prior-knowledge` means "speak HTTP/2 at once", because without encryption nobody can agree on it before. `-d` is the message as JSON.)

   ```bash
   cd ~/code/kitchen
   ./kitchen-server > log.txt 2>&1 & p=$!
   sleep 0.5
   call() { buf curl --protocol grpc --http2-prior-knowledge -d "$2" http://127.0.0.1:18051/kitchen.v1.Kitchen/$1; }
   call Cook '{"table":4,"thing":"latte"}'
   call Watch '{"table":4}'
   call Cook '{"thing":"latte"}'
   kill $p
   ```

   ```text
   {
     "orderId": "1"
   }
   {
     "orderId": "1",
     "text": "1. accepted"
   }
   {
     "orderId": "1",
     "text": "2. on the stove"
   }
   {
     "orderId": "1",
     "text": "3. ready"
   }
   {
      "code": "invalid_argument",
      "message": "table must be 1 or more"
   }
   ```

   Note: the number `order_id` is a text here, `"1"`. In the JSON form of Protocol Buffers, 64-bit numbers are always written like this, because JavaScript would otherwise lose the last digits.

3. Is reflection good for production? Inside, yes, it helps with searching. For a door to the world: rather not. You would hand out the plan of the house.

## Exercises

**Recall**

1. What are the numbers behind the fields for?
2. Which code does the client see if the server returns a normal Go error?
3. What does `Recv` return at the end of a stream?

**Apply**

4. Add `rpc Cancel(CancelRequest) returns (CancelResponse)` to the contract, generate, and don't change the server. What happens when calling it?
5. Write a client interceptor that gives each call without a deadline one of 5 seconds.
6. Let `Watch` send an event every 100 ms until the client goes. How does the server notice it?

**Troubleshoot**

7. `rpc error: code = Unavailable desc = ... connection refused`. And another day: `code = Unimplemented desc = unknown service kitchen.v1.Kitchen`. What is different?
8. Three copies of the server, one at 100 % load. Why?
9. After an update, the tables are suddenly prices. What did somebody do in the contract?

**Design**

10. One message `CookRequest` only for `Cook`, or a general `Order` for all functions?
11. Where does the `.proto` file belong if five teams in five repositories use it?
12. Your mobile app calls your service. gRPC or JSON?

<details>
<summary>Solutions</summary>

1. They stand for the fields on the wire. The names are not sent.
2. `Unknown`, with the text of the error.
3. `io.EOF`, if the server ended without an error.
4. Everything compiles, because `UnimplementedKitchenServer` already has the method. The call gives `code = Unimplemented`. So old servers and new contracts fit together.
5. `func(ctx context.Context, method string, req, reply any, cc *grpc.ClientConn, next grpc.UnaryInvoker, opts ...grpc.CallOption) error { if _, ok := ctx.Deadline(); !ok { var c context.CancelFunc; ctx, c = context.WithTimeout(ctx, 5*time.Second); defer c() }; return next(ctx, method, req, reply, cc, opts...) }`.
6. `stream.Context().Done()` is closed. In a `select` with a ticker. `Send` then also returns an error, but only at the next sending.
7. The first: nobody listens there. The second: somebody listens, but doesn't offer this service: not registered, a different version of the package, or the wrong server.
8. One connection, and the balancer distributes connections instead of calls.
9. Reused or exchanged a number.
10. One of its own for each function. Then `Cook` can get a field without the others being affected.
11. In a common place with a review and `buf breaking` in the pipeline: a repository only for contracts, or a registry. Not as five copies.
12. JSON (or ConnectRPC) is simpler for browsers. In a native app, gRPC works too. Think of proxies and old versions of the app that stay alive for years: the rules for changes count here most of all.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/31-grpc/break.sh`. It makes `~/code/broken31`. It uses a ready-made contract that comes with gRPC: the health check. Start it with `go mod tidy && go run .`

**What Tom reports:** "The monitor asks four services whether they are healthy. It hangs at the second one, each time. If I leave that one out, the third should be shown as 'not registered', but I get a long English error."

It should end within a second and print:

```text
shop: SERVING
kitchen: no answer in time
storeroom: not registered
bank: NOT_SERVING
```

<details>
<summary>Solution</summary>

1. `check` calls with `context.Background()`: no deadline. `context.WithTimeout(..., 300*time.Millisecond)` with `defer cancel()`.
2. The code compares the text of the error. Use `status.Code(err)`: `codes.DeadlineExceeded` means "no answer in time", `codes.NotFound` means "not registered". The health check answers `NotFound` for unknown services.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What identifies a field on the wire?
- Its name
+ Its number
- Its position in the file
! So numbers must never change.

? A field is no longer needed. What do you write after removing it? Type the keyword.
= reserved
! Then nobody can use its number again.

? Which code says: try again later, nobody there?
- InvalidArgument
+ Unavailable
- NotFound
! It is made for retries.

? What happens to a call without a deadline?
- It ends after 30 seconds
+ It may wait forever
- It is refused
! Always use `context.WithTimeout`.

? The shop has 0.5 s left and calls the kitchen. What does the kitchen know?
+ That it has at most 0.5 s
- Nothing
- Only that the shop exists
! The deadline travels with the call.

? What does `Recv` return at the planned end of a stream? Type it.
= io.EOF
! Any other error is a real one.

? Which change is safe?
+ A new field with a new number
- A new type for an old field
- An old number for a new field
! Old programs skip what they don't know.

? Why does one of three servers get all calls?
- gRPC always takes the first
+ One connection carries all calls, and the balancer distributes connections
- The others are too slow
! Distribute in the client, or with a balancer that knows HTTP/2.

? What is the middleware of gRPC called? Type the word in the plural.
= interceptors
= interceptor
! One kind for single calls, one for streams.

? The server returns `errors.New("password of db wrong")`. What does the client see?
- Nothing
+ Code Unknown and the complete text
- Code Internal without text
! Translate errors at the border.
```

## Common mistakes

- **Generated files changed by hand.** The next `generate` overwrites them.
- **Only unary interceptors.** Streams then go through without login and without a log. That's a security hole.
- **Deadline forgotten.**
- **Messages used as the inner types of the program.** Better translate at the border, so that the contract and the inside can change separately.
- **A message copied by value.** Generated messages contain a lock, `go vet` warns. Always use pointers.

## In production

- **TLS on both sides (mTLS)** between services: `credentials.NewTLS(...)`. `insecure` is only for your own computer, or if a mesh encrypts below it.

  In code: the server gets `tls.Config{Certificates: ..., ClientCAs: pool, ClientAuth: tls.RequireAndVerifyClientCert}`, the client its own certificate and `RootCAs: pool`. Who is calling? In an interceptor, `p, ok := peer.FromContext(ctx)`, and in `p.AuthInfo.(credentials.TLSInfo).State.VerifiedChains[0][0]` is the certificate of the caller. Certificates expire, often after days. If you load them once at the start, the service stops working one night. Set the function `GetCertificate` (for the client `GetClientCertificate`) instead, which reads the newest file.
- **`srv.GracefulStop()`** corresponds to `Shutdown`. It has no time limit of its own: start it in a goroutine and call `srv.Stop()` after 20 seconds.
- **The health service** (`grpc_health_v1`) is understood by Kubernetes: `livenessProbe: grpc: port: 50051`.
- **Retries** can be set in the service config, for each method, only for `Unavailable`, with a budget. So nobody has to write a loop.

## The same idea in other languages

- **Python:** `grpcio` with the same `.proto`. That is the point: the shop in Go, the evaluation in Python, one contract.
- **Rust:** `tonic`, generated while building, by a `build.rs`.
- **Java and C#:** both are first-class with gRPC. In C#, it belongs to the framework.

## Oral questions

1. *What advantages does gRPC have over JSON?* Strong answer: checked contract, generated code, small, streams, deadlines, one connection. And the costs. ([gRPC or JSON](#grpc-or-json))
2. *How do you change a contract without a break?* Strong answer: new numbers, reserve, never reuse, first the reader, `buf breaking`, `v2`. ([Changes](#changes-that-break-nothing))
3. *What about load balancing?* Strong answer: long-lived HTTP/2 connection, L4 against L7, client side, headless service, maximum age. ([The trap](#one-connection-and-the-trap-behind-it))
4. *How do deadlines work?* Strong answer: remaining time travels, context on the server, all stop, without one forever. ([Deadlines](#deadlines-travel-along))
5. *How do you return errors?* Strong answer: `status.Error`, fitting code, no inner details, which ones can be repeated. ([Status codes](#status-codes))

## Cheat sheet

| Task | Code |
| --- | --- |
| Generate | `buf generate` |
| Check a change | `buf breaking --against '.git#branch=main'` |
| Server | `srv := grpc.NewServer(); pb.RegisterXServer(srv, impl); srv.Serve(l)` |
| Client | `conn, err := grpc.NewClient(addr, creds); pb.NewXClient(conn)` |
| Error out | `status.Error(codes.NotFound, "...")` |
| Code of an error | `status.Code(err)` |
| Send a stream | `stream.Send(m)` |
| Read a stream | `m, err := stream.Recv()` until `io.EOF` |
| Metadata | `metadata.AppendToOutgoingContext(ctx, k, v)` |
| Test | `bufconn.Listen(1 << 20)` |
| End | `srv.GracefulStop()` |

## Primary sources

- [gRPC documentation](https://grpc.io/docs/) and [gRPC for Go](https://pkg.go.dev/google.golang.org/grpc)
- [Protocol Buffers: language guide](https://protobuf.dev/programming-guides/proto3/) and [Updating a message type](https://protobuf.dev/programming-guides/proto3/#updating)
- [Buf documentation](https://buf.build/docs/)
- [Go: the Opaque API](https://go.dev/blog/protobuf-opaque), the newer form of the generated types

```next
Tuesday, 9:12. Lena's helper tidies up again. This time, a red line appears in the pipeline: `Previously present field "2" was deleted`. They grin and write a new field instead.
Shop and kitchen understand each other now. But both forget everything when they are restarted. And on Saturday, two guests press "Buy" in the same second, for the very last carrot cake. Both get a confirmation. Who gets the cake?
/programming/go/32-databases/ | Databases
```
