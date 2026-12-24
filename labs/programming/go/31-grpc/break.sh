#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken31"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken31

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"context"
	"fmt"
	"log"
	"strings"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	pb "google.golang.org/grpc/health/grpc_health_v1"
)

func check(c pb.HealthClient, service string) string {
	resp, err := c.Check(context.Background(), &pb.HealthCheckRequest{Service: service})
	switch {
	case err == nil:
		return resp.GetStatus().String()
	case strings.Contains(err.Error(), "timeout"):
		return "no answer in time"
	case strings.Contains(err.Error(), "not registered"):
		return "not registered"
	}
	return err.Error()
}

func main() {
	conn, err := grpc.NewClient(startServices(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatal(err)
	}
	defer conn.Close()
	c := pb.NewHealthClient(conn)
	for _, s := range []string{"shop", "kitchen", "storeroom", "bank"} {
		fmt.Printf("%s: %s\n", s, check(c, s))
	}
}
END
cat > "$d/services.go" <<'END'
package main

import (
	"context"
	"log"
	"net"

	"google.golang.org/grpc"
	"google.golang.org/grpc/health"
	pb "google.golang.org/grpc/health/grpc_health_v1"
)

// sleepy answers all questions, except those about the kitchen.
type sleepy struct{ *health.Server }

func (s sleepy) Check(ctx context.Context, r *pb.HealthCheckRequest) (*pb.HealthCheckResponse, error) {
	if r.GetService() == "kitchen" {
		<-ctx.Done()
		return nil, ctx.Err()
	}
	return s.Server.Check(ctx, r)
}

// startServices plays the services of the shop. Leave it as it is.
func startServices() string {
	h := health.NewServer()
	h.SetServingStatus("shop", pb.HealthCheckResponse_SERVING)
	h.SetServingStatus("bank", pb.HealthCheckResponse_NOT_SERVING)
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		log.Fatal(err)
	}
	srv := grpc.NewServer()
	pb.RegisterHealthServer(srv, sleepy{h})
	go srv.Serve(l)
	return l.Addr().String()
}
END
echo "Broken. Go to $d and run: go mod tidy && go run ."
