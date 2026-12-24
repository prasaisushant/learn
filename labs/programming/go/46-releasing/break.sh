#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken46"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken46

go 1.26.0
END
cat > "$d/Dockerfile" <<'END'
FROM golang:1.27 AS build
WORKDIR /src
COPY . .
RUN go build -o shop .

FROM alpine:3
COPY --from=build /usr/local/go /usr/local/go
WORKDIR /app
COPY --from=build /src/shop /src/start.sh ./
ENTRYPOINT ["sh", "./start.sh"]
END
cat > "$d/check.sh" <<'END'
#!/bin/bash
# Checks the image. You don't have to change this file.
cd "$(dirname "$0")" || exit 1
docker build -q -t broken46 . > /dev/null || exit 1
trap 'docker rm -f broken46 > /dev/null 2>&1; docker rmi -f broken46 > /dev/null 2>&1' EXIT

mb=$(($(docker save broken46 | gzip | wc -c) / 1000000))
[ $mb -lt 15 ] && echo "ok    size: $mb MB" || echo "FAIL  size: $mb MB, want less than 15"

docker run -d --name broken46 -p 127.0.0.1:18460:8080 broken46 > /dev/null 2>&1
sleep 1
answer=$(curl -s http://127.0.0.1:18460/)
if [ -z "$answer" ]; then
  echo "FAIL  does not answer: $(docker logs broken46 2>&1 | tail -1)"
  echo "FAIL  stop: not checked, because it isn't running"
  exit 1
fi
echo "ok    answer: $answer"

start=$(date +%s)
docker stop broken46 > /dev/null
seconds=$(($(date +%s) - start))
[ $seconds -lt 5 ] && echo "ok    stop: $seconds seconds" || echo "FAIL  stop: $seconds seconds, SIGTERM does not arrive"
END
cat > "$d/main.go" <<'END'
// Command shop is a small web service. Nothing is wrong with this file.
package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"os/signal"
	"os/user"
	"syscall"
	"time"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM)
	defer stop()
	http.HandleFunc("GET /", func(w http.ResponseWriter, r *http.Request) {
		u, err := user.Current()
		if err != nil {
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		fmt.Fprintln(w, "One latte, please. I am", u.Uid)
	})
	s := &http.Server{Addr: ":8080", ReadHeaderTimeout: 5 * time.Second}
	done := make(chan struct{})
	go func() {
		defer close(done)
		<-ctx.Done()
		last, cancel := context.WithTimeout(context.Background(), 8*time.Second)
		defer cancel()
		s.Shutdown(last)
	}()
	log.Println("open")
	if err := s.ListenAndServe(); err != http.ErrServerClosed {
		log.Fatal(err)
	}
	<-done // wait for the last requests
}
END
cat > "$d/start.sh" <<'END'
#!/bin/sh
echo "starting the shop"
./shop
END
echo "Broken. Go to $d and run: bash check.sh"
