#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken32"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken32

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"sync/atomic"
	"time"

	_ "modernc.org/sqlite"
)

var errSoldOut = errors.New("sold out")

func sell(ctx context.Context, db *sql.DB) error {
	var left int
	if err := db.QueryRowContext(ctx, `SELECT n FROM stock`).Scan(&left); err != nil {
		return err
	}
	if left == 0 {
		return errSoldOut
	}
	time.Sleep(5 * time.Millisecond) // print the bill
	_, err := db.ExecContext(ctx, `UPDATE stock SET n = ?`, left-1)
	return err
}

func notes(ctx context.Context, db *sql.DB) (all, empty int, err error) {
	rows, err := db.QueryContext(ctx, `SELECT note FROM orders`)
	if err != nil {
		return 0, 0, err
	}
	for rows.Next() {
		var note string
		if err := rows.Scan(&note); err != nil {
			return 0, 0, err
		}
		all++
		if note == "" {
			empty++
		}
	}
	return all, empty, rows.Err()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	os.Remove("shop.db")
	db, err := sql.Open("sqlite", "file:shop.db?_pragma=busy_timeout(3000)&_pragma=journal_mode(WAL)")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(4)
	if _, err := db.ExecContext(ctx, `CREATE TABLE stock (n INTEGER); INSERT INTO stock VALUES (5);
		CREATE TABLE orders (note TEXT); INSERT INTO orders VALUES ('no sugar'), (NULL), ('extra hot')`); err != nil {
		log.Fatal(err)
	}

	for range 4 { // four people want the report
		all, empty, err := notes(ctx, db)
		if err != nil {
			log.Println("notes:", err)
			continue
		}
		defer fmt.Printf("%d notes, %d empty\n", all, empty)
		break
	}

	var sold atomic.Int64
	var wg sync.WaitGroup
	for range 20 {
		wg.Go(func() {
			err := sell(ctx, db)
			if err == nil {
				sold.Add(1)
			} else if !errors.Is(err, errSoldOut) {
				log.Println("sell:", err)
			}
		})
	}
	wg.Wait()
	fmt.Printf("sold %d of 5\n", sold.Load())
}
END
echo "Broken. Go to $d and run: go mod tidy && go run ."
