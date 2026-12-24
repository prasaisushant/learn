---
title: A storage engine
description: Build the heart of a database. An append-only log, checksums, fsync, recovery after a power cut at any byte, compaction, and the ideas behind LSM trees and B-trees.
sidebar:
  label: A storage engine
  order: 41
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 3 hours.*

```story
The cleaner has pulled the plug of the server, for the vacuum cleaner. All stocks were in memory, and now they are nowhere.
So you write everything into a file, after each order. Two weeks of peace. Then the vacuum cleaner comes again, and this time it's worse: the file is there. It's half as long as it was. The end reads `"cake": 1`. Is that 1? Or 12, or 14, and somebody pulled the plug before the second digit?
A lost value is annoying. A value of which you don't know whether it's right is a nightmare. In this lesson, you build the part of a database that sleeps well at night.
```

```guess
? `os.WriteFile` returns without an error. One second later, the power fails. Is the file on the disk?
- Yes, there was no error
+ Perhaps. Linux often writes to the disk only up to 30 seconds later
- No, never
! "Written" means: the system has the data in its memory. It collects writes, because disks are slow. If you want certainty, you must ask for it: `file.Sync()`. Only when that returns without an error may you say "stored" to somebody.
```

## The basics first

Databases look like magic, but at the bottom of nearly all of them, there is the same simple idea: **don't change anything, only write at the end.** Like a cash book. If a stock changes, you don't rub out the old number. You write a new line: "cake: 11". The last line counts.

Why does this help against a power cut? **If something breaks, only the end can be broken.** All lines above it were finished long ago, and nobody touches them any more. If you overwrite in place, on the other hand, a power cut can destroy an **old** value while you are writing the new one.

```boxes
title An append-only log. The last line about something counts
row file
seg latte=7 | old | gray | 4
seg cake=12 | old | gray | 4
seg tea=3 | | green | 4
seg cake=11 | | green | 4
seg latte=6 | | green | 4
seg la.. | torn by the power cut | red | 2
row index in memory
seg tea | at byte 40 | blue | 6
seg cake | at byte 60 | blue | 6
seg latte | at byte 80 | blue | 6
```

Two questions remain:

1. **How do you find a value quickly** in a file with a million lines? With an **index**: a map in memory that says for each key at which place in the file the newest value lies.
2. **How do you notice the torn end?** With a **checksum**: a number calculated from the content that stands in front of it. If only one bit differs, it no longer fits.

This is a real design with a name: **Bitcask**, the storage engine of the database Riak. You are building a small one.

:::tip[First visit?]
Steps 1 to 4 are the heart: record, writing, recovering, and the test that pulls the plug at every byte. If you only read one thing, read that test.
:::

## Why this matters

You will operate databases all your life. PostgreSQL has a "WAL", MySQL a "redo log", etcd too, Kafka **is** a log. Settings like `fsync=off`, `synchronous_commit`, `innodb_flush_log_at_trx_commit` decide whether a power cut costs data. "Compaction" fills disks at 3 in the morning. After this lesson, these are no longer words but things that you have built.

## Objectives

After this lesson you can:

- write data so that after a crash, everything confirmed is there
- say exactly what `Write`, `Sync` and `Rename` guarantee
- recognise torn and damaged data with checksums, and repair the file at start
- confirm thousands of writes per second, although a `Sync` takes a millisecond
- clean up a log while the old one stays valid
- explain LSM trees and B-trees, and which one fits when

## Prerequisites

- [Files and JSON](/programming/go/28-files-and-json/), above all "replace a file safely"
- [Network protocols](/programming/go/40-network-protocols/): lengths and big endian
- [Shared memory](/programming/go/22-shared-memory/), [Testing](/programming/go/16-testing/)

## Mental model

```mermaid
flowchart LR
  P["Put(cake, 11)"] --> A["append record to the log"] --> S["Sync"] --> OK["return: stored"]
  A --> I["index: cake is at byte 60"]
  G["Get(cake)"] --> I2["ask the index"] --> R["read there, check the checksum"]
  O["Open"] --> L["read the whole log, build the index, cut off the torn end"]
```

The central promise is one sentence, and everything else serves it: **if `Put` returns without an error, the value survives a power cut.**

## Step 1: the record

```bash
mkdir -p ~/code/kv && cd ~/code/kv
go mod init example.com/kv
```

```go title="kv/record.go"
package kv

import (
	"encoding/binary"
	"errors"
	"hash/crc32"
)

// A record in the file:
//
//	checksum 4 | kind 1 | key length 4 | value length 4 | key | value
//
// The checksum covers everything after it.
const headSize = 13

const (
	kindPut    = 1
	kindDelete = 2
)

// maxLen protects against senseless lengths in a damaged file.
const maxLen = 64 << 20

var errBroken = errors.New("kv: broken record")

func encode(kind byte, key string, value []byte) []byte {
	b := make([]byte, 4, headSize+len(key)+len(value))
	b = append(b, kind)
	b = binary.BigEndian.AppendUint32(b, uint32(len(key)))
	b = binary.BigEndian.AppendUint32(b, uint32(len(value)))
	b = append(b, key...)
	b = append(b, value...)
	binary.BigEndian.PutUint32(b, crc32.ChecksumIEEE(b[4:]))
	return b
}

// size returns the length of the whole record that begins with this head.
func size(head []byte) (int, error) {
	k := binary.BigEndian.Uint32(head[5:9])
	v := binary.BigEndian.Uint32(head[9:13])
	if k > maxLen || v > maxLen {
		return 0, errBroken
	}
	return headSize + int(k) + int(v), nil
}

func decode(b []byte) (kind byte, key string, value []byte, err error) {
	if binary.BigEndian.Uint32(b) != crc32.ChecksumIEEE(b[4:]) {
		return 0, "", nil, errBroken
	}
	k := int(binary.BigEndian.Uint32(b[5:9]))
	return b[4], string(b[headSize : headSize+k]), b[headSize+k:], nil
}
```

**CRC-32** is a checksum against accidents: it recognises flipped bits and torn data, and is very fast. It's no protection against people: whoever changes the file deliberately calculates a new one. (For that, there are HMAC and signatures.)

**Deleting** is a record too: "cake is gone" (in the trade a **tombstone**). Without it, the old value would rise from the dead at the next start.

## Step 2: open, write, read

```boxes
title One record in the file
row Bytes
seg checksum | 4 | red | 4
seg kind | 1: put or delete | purple | 3
seg key length | 4 | gray | 4
seg value length | 4 | gray | 4
seg key | "cake" | blue | 5
seg value | "11" | green | 5
```

The engine consists of three small files. They need some functions that you haven't used yet:

| Function | What it does |
| --- | --- |
| `os.OpenFile(name, flags, rights)` | opens a file exactly as you want: `O_CREATE` makes it if it's missing, `O_RDWR` reads and writes, `0o644` are the rights of a new file |
| `syscall.Flock(fd, LOCK_EX\|LOCK_NB)` | locks an open file for others. `LOCK_EX`: only one may have it. `LOCK_NB`: don't wait, report an error. `Fd()` is the number of the open file in the system |
| `f.WriteAt(b, place)`, `f.ReadAt(b, place)` | write or read at a **given place**, and leave the normal reading position alone. So many goroutines can use one file |
| `r.Peek(n)` | looks at the next n bytes without taking them |
| `io.NewSectionReader(f, from, n)` | makes a reader out of a piece of a file |
| `f.Truncate(n)` | cuts the file off after n bytes |

**First part: open, write, read.** The index says for each key where its last record lies. `Put` writes to the end, notes the place, and waits for the disk:

```go title="kv/kv.go"
// Package kv stores values under keys in one file.
// What Put has confirmed survives a crash and a power cut.
package kv

import (
	"errors"
	"os"
	"sync"
	"syscall"
)

var (
	ErrNotFound = errors.New("kv: not found")
	ErrInUse    = errors.New("kv: used by another process")
)

type place struct {
	off  int64
	size int
}

// DB may be used by many goroutines at the same time.
type DB struct {
	path string
	lock *os.File

	mu    sync.RWMutex // guards the fields below
	f     *os.File
	index map[string]place
	end   int64 // the next record goes here
	live  int64 // bytes that are still needed
	cut   int64 // broken bytes that Open has cut off
	err   error // after a failed Sync, nothing is certain any more

	syncing sync.Mutex // only one syncs, the others wait
	synced  int64      // up to here, the disk has it; guarded by syncing
}

// Open opens the file or creates it. It reads everything once.
func Open(path string) (db *DB, err error) {
	lock, err := os.OpenFile(path+".lock", os.O_CREATE|os.O_RDWR, 0o644)
	if err != nil {
		return nil, err
	}
	defer func() {
		if err != nil {
			lock.Close()
		}
	}()
	if err := syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); errors.Is(err, syscall.EWOULDBLOCK) {
		return nil, ErrInUse // somebody else holds it
	} else if err != nil {
		return nil, err // something else is wrong, for example the disk
	}
	f, err := os.OpenFile(path, os.O_CREATE|os.O_RDWR, 0o644)
	if err != nil {
		return nil, err
	}
	db = &DB{path: path, lock: lock, f: f, index: map[string]place{}}
	if err := db.recover(); err != nil {
		f.Close()
		return nil, err
	}
	return db, nil
}

func (db *DB) Close() error {
	db.syncing.Lock()
	defer db.syncing.Unlock()
	db.mu.Lock()
	defer db.mu.Unlock()
	if db.err == nil {
		db.err = os.ErrClosed
	}
	return errors.Join(db.f.Close(), db.lock.Close())
}

func (db *DB) Put(key string, value []byte) error {
	if len(key) > maxLen || len(value) > maxLen {
		return errors.New("kv: too large")
	}
	return db.write(kindPut, key, value)
}

func (db *DB) Delete(key string) error { return db.write(kindDelete, key, nil) }

func (db *DB) write(kind byte, key string, value []byte) error {
	b := encode(kind, key, value)
	db.mu.Lock()
	if db.err != nil {
		defer db.mu.Unlock()
		return db.err
	}
	if _, err := db.f.WriteAt(b, db.end); err != nil {
		db.mu.Unlock()
		return err // db.end stays: the next one writes over the rest
	}
	db.remember(kind, key, len(b))
	mine := db.end
	db.mu.Unlock()
	return db.syncUpTo(mine)
}

// remember notes in the index the record that begins at db.end.
func (db *DB) remember(kind byte, key string, n int) {
	db.live -= int64(db.index[key].size)
	delete(db.index, key)
	if kind == kindPut {
		db.index[key] = place{db.end, n}
		db.live += int64(n)
	}
	db.end += int64(n)
}

func (db *DB) Get(key string) ([]byte, error) {
	db.mu.RLock()
	defer db.mu.RUnlock()
	p, ok := db.index[key]
	if !ok {
		return nil, ErrNotFound
	}
	b := make([]byte, p.size)
	if _, err := db.f.ReadAt(b, p.off); err != nil {
		return nil, err
	}
	_, _, value, err := decode(b)
	return value, err
}

// Stats returns the bytes in the file, those still needed,
// and those that Open had to cut off.
func (db *DB) Stats() (total, live, cut int64) {
	db.mu.RLock()
	defer db.mu.RUnlock()
	return db.end, db.live, db.cut
}
```

(The options of `os.OpenFile`: `O_CREATE` makes the file if it is missing, `O_RDWR` opens it for reading and writing. Two more: `O_APPEND` always writes at the end, right for simple logs, and `O_TRUNC` empties the file when opening it. `os.Create` does this too. We take neither: after a crash, we want to continue at a certain place.)

(One more option belongs to `O_CREATE`: **`O_EXCL`**, "only if it doesn't exist yet". Looking and creating are then a single step. Otherwise you get an error, and `errors.Is(err, os.ErrExist)` is true. If you do it in two steps, first `os.Stat`, then `os.Create`, two programs can both see "nothing there" and both create it. So why don't we use such a file as our lock? Because after a crash it stays, and nobody gets in any more. `Flock` is let go by the kernel.)

**Second part: wait for the disk.** Many callers share one `Sync`. This is explained in [step 4](#step-4-a-thousand-orders-per-second):

```go title="kv/sync.go"
package kv

import "fmt"

// syncUpTo returns when the disk has everything before byte n.
func (db *DB) syncUpTo(n int64) error {
	db.syncing.Lock()
	defer db.syncing.Unlock()
	if db.synced >= n {
		return nil // somebody has done it for us while we waited
	}
	db.mu.RLock()
	end, err := db.end, db.err
	db.mu.RUnlock()
	if err != nil {
		return err
	}
	if err := db.f.Sync(); err != nil {
		db.mu.Lock()
		db.err = fmt.Errorf("kv: unusable since a failed sync: %w", err)
		db.mu.Unlock()
		return err
	}
	db.synced = end
	return nil
}
```

**Third part: after the start.** Read record after record, fill the index, and cut off a broken end:

```go title="kv/recover.go"
package kv

import (
	"bufio"
	"errors"
	"io"
	"os"
	"path/filepath"
)

// recover builds the index and cuts off a broken end.
func (db *DB) recover() error {
	r := bufio.NewReaderSize(db.f, 1<<20)
	for {
		kind, key, n, err := next(r)
		if err == io.EOF {
			break
		}
		if errors.Is(err, errBroken) {
			if err := db.cutOff(); err != nil {
				return err
			}
			break
		}
		if err != nil {
			return err // the disk can't be read: never cut anything then!
		}
		db.remember(kind, key, n)
	}
	if err := db.f.Sync(); err != nil {
		return err
	}
	db.synced = db.end
	return syncDir(db.path)
}

func next(r *bufio.Reader) (kind byte, key string, n int, err error) {
	head, err := r.Peek(headSize)
	if err == io.EOF && len(head) == 0 {
		return 0, "", 0, io.EOF
	}
	if err == io.EOF {
		return 0, "", 0, errBroken // half a head
	}
	if err != nil {
		return 0, "", 0, err
	}
	n, err = size(head)
	if err != nil {
		return 0, "", 0, err
	}
	b := make([]byte, n)
	if _, err := io.ReadFull(r, b); err == io.ErrUnexpectedEOF {
		return 0, "", 0, errBroken
	} else if err != nil {
		return 0, "", 0, err
	}
	kind, key, _, err = decode(b)
	return kind, key, n, err
}

// cutOff shortens the file to the good part.
// The rest is kept beside it, in case somebody wants to look at it.
func (db *DB) cutOff() error {
	info, err := db.f.Stat()
	if err != nil {
		return err
	}
	db.cut = info.Size() - db.end
	rest, err := os.Create(db.path + ".broken")
	if err != nil {
		return err
	}
	defer rest.Close()
	if _, err := io.Copy(rest, io.NewSectionReader(db.f, db.end, db.cut)); err != nil {
		return err
	}
	return db.f.Truncate(db.end)
}

// syncDir makes the name of a new or renamed file permanent.
func syncDir(path string) error {
	d, err := os.Open(filepath.Dir(path))
	if err != nil {
		return err
	}
	defer d.Close()
	return d.Sync()
}
```

Now go through it with these five questions.

**Why `Sync`, and when may I say "stored"?** `WriteAt` puts the bytes into the memory of the system. `Sync` waits until the disk says: I have it. Only then does `Put` return.

**What if `Sync` fails?** Then nothing is certain any more. You can't simply try again: Linux may already have thrown away the unwritten data, and the second `Sync` says "fine", although it's missing. PostgreSQL found this out in 2018, after 20 years ("fsyncgate"). The only correct answer: stop, start again, read what is really there. So `db.err` stays set.

**Why does `recover` cut only at `errBroken`?** If the disk can't be **read** at the moment, everything after it may still be good. Whoever cuts now destroys healthy data. An unclear error is no permission to delete.

**Why the `.lock` file?** Two processes that both write to the end would overwrite each other. `Flock` is a lock of the operating system, and it disappears by itself when the process dies. A file with a process number in it, on the other hand, would stay behind.

**Why `syncDir`?** The **name** of a file is in the directory, and that's a file of its own. Without this step, after a power cut, the content may be there, but the name isn't.

## Step 3: pull the plug at every byte

How do you test a power cut? You don't need a plug. What does it leave behind? **A file that ends somewhere.** So we try every possible end:

```go title="kv/kv_test.go"
package kv

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sync"
	"testing"
)

func open(t testing.TB, path string) *DB {
	t.Helper()
	db, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { db.Close() })
	return db
}

func must(t testing.TB, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func TestReopen(t *testing.T) {
	path := filepath.Join(t.TempDir(), "db")
	db := open(t, path)
	must(t, db.Put("cake", []byte("12")))
	must(t, db.Put("cake", []byte("11")))
	must(t, db.Put("tea", []byte("3")))
	must(t, db.Delete("tea"))
	if _, err := Open(path); !errors.Is(err, ErrInUse) {
		t.Errorf("opened twice: %v", err)
	}
	must(t, db.Close())

	db = open(t, path)
	if v, err := db.Get("cake"); string(v) != "11" {
		t.Errorf("cake: %q, %v", v, err)
	}
	if _, err := db.Get("tea"); !errors.Is(err, ErrNotFound) {
		t.Errorf("tea: %v", err)
	}
}

// sample writes some records and returns the file
// and the state after each record: states[i] belongs to ends[i].
func sample(t *testing.T) (file []byte, ends []int64, states []map[string]string) {
	path := filepath.Join(t.TempDir(), "db")
	db := open(t, path)
	now := map[string]string{}
	save := func() {
		m := map[string]string{}
		for k, v := range now {
			m[k] = v
		}
		ends = append(ends, db.end)
		states = append(states, m)
	}
	save()
	for i, key := range []string{"cake", "tea", "cake", "latte", "tea"} {
		value := fmt.Sprint("value", i)
		must(t, db.Put(key, []byte(value)))
		now[key] = value
		save()
	}
	must(t, db.Delete("cake"))
	delete(now, "cake")
	save()
	file, err := os.ReadFile(path)
	must(t, err)
	return file, ends, states
}

func check(t *testing.T, db *DB, want map[string]string) {
	t.Helper()
	if len(db.index) != len(want) {
		t.Fatalf("%d keys, want %d", len(db.index), len(want))
	}
	for k, w := range want {
		if v, err := db.Get(k); string(v) != w || err != nil {
			t.Fatalf("%s: %q, %v, want %q", k, v, err, w)
		}
	}
}

func TestPlugPulledAtEveryByte(t *testing.T) {
	file, ends, states := sample(t)
	dir := t.TempDir()
	for cut := range len(file) + 1 {
		path := filepath.Join(dir, fmt.Sprint("db", cut))
		must(t, os.WriteFile(path, file[:cut], 0o644))
		// Which record was the last one that is complete?
		last := 0
		for i, end := range ends {
			if end <= int64(cut) {
				last = i
			}
		}
		db := open(t, path)
		check(t, db, states[last])

		// Life goes on: the next value must survive as well.
		must(t, db.Put("new", []byte("yes")))
		must(t, db.Close())
		db = open(t, path)
		if v, err := db.Get("new"); string(v) != "yes" {
			t.Fatalf("cut at %d: %q, %v", cut, v, err)
		}
		must(t, db.Close())
	}
	t.Logf("%d places tried", len(file)+1)
}

func TestOneWrongBitIsNoticed(t *testing.T) {
	file, _, states := sample(t)
	dir := t.TempDir()
	for i := range file {
		damaged := append([]byte(nil), file...)
		damaged[i] ^= 0x10
		path := filepath.Join(dir, fmt.Sprint("db", i))
		must(t, os.WriteFile(path, damaged, 0o644))
		db := open(t, path)
		// We may know less than before, but never something wrong.
		found := false
		for _, s := range states {
			if len(s) != len(db.index) {
				continue
			}
			same := true
			for k, w := range s {
				v, _ := db.Get(k)
				same = same && string(v) == w
			}
			found = found || same
		}
		if !found {
			t.Fatalf("bit flipped in byte %d: a state that never existed", i)
		}
		must(t, db.Close())
	}
}

func BenchmarkOneAlone(b *testing.B) {
	db := open(b, filepath.Join(b.TempDir(), "db"))
	for b.Loop() {
		must(b, db.Put("cake", []byte("12")))
	}
}

func BenchmarkHundredTogether(b *testing.B) {
	db := open(b, filepath.Join(b.TempDir(), "db"))
	b.SetParallelism(25)
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			if err := db.Put("cake", []byte("12")); err != nil {
				b.Error(err)
			}
		}
	})
}

func TestTogether(t *testing.T) {
	path := filepath.Join(t.TempDir(), "db")
	db := open(t, path)
	var wg sync.WaitGroup
	for i := range 50 {
		wg.Go(func() {
			key := fmt.Sprint("cake", i)
			if err := db.Put(key, []byte(key)); err != nil {
				t.Error(err)
			}
			if v, err := db.Get(key); string(v) != key {
				t.Errorf("%q, %v", v, err)
			}
		})
	}
	wg.Wait()
}
```

```bash
cd ~/code/kv
go vet . && go test -race -v . | grep -v RUN
```

```text title="Example run"
--- PASS: TestReopen (0.00s)
    kv_test.go:116: 132 places tried
--- PASS: TestPlugPulledAtEveryByte (0.23s)
--- PASS: TestOneWrongBitIsNoticed (0.14s)
--- PASS: TestTogether (0.00s)
PASS
ok  	example.com/kv	1.385s
```

That is a strong statement: at **each** possible place of a cut, everything that was confirmed is there, and the store goes on working. A test with a random plug would perhaps have found the one bad place after weeks. And at each flipped bit, we get an older state in the worst case, but never a wrong value.

The second test also shows a **limit**: one bad bit near the beginning, and everything after it's cut off. We don't know where the next record begins, because the length may be wrong. Therefore the rest is saved as `.broken`, and in a real operation, `cut > 0` belongs into the log in red. Big databases put the data in blocks of fixed size with a checksum each, so that only one block is lost. And they have copies on other machines.

## Step 4: a thousand orders per second

`Sync` is slow. Let's measure what our promise costs:

```bash
cd ~/code/kv
go test -run '^$' -bench . | grep Benchmark
```

```text title="Example run"
BenchmarkOneAlone-4          	   13234	     95291 ns/op
BenchmarkHundredTogether-4   	   64058	     18085 ns/op
```

One alone waits for the disk each time. A hundred together are about five times faster, per order, although **each one** still waits for a real `Sync`. How?

Look at `syncUpTo` again. While one is syncing, the others stand in the queue at `db.syncing`. When it's done, the next one syncs **everything** that has been written meanwhile, also the data of all behind it. They then come in, look at `db.synced`, and leave at once. Nobody planned a bus, and still one drives:

```scene
title Group commit: one Sync for all who are waiting
a person 0,0 "order 1" "syncs"
b person 0,1 "orders 2 to 60" "written, waiting"
d disk 100,0.5 "disk" "1 Sync = 1 trip"
step Order 1 syncs. Meanwhile, orders 2 to 60 write their records and queue up. | a>d "Sync" blue | hi a,b
step Order 2 is next. Its Sync takes all 59 along. | b>d "Sync for all" green | hi b
step Orders 3 to 60 see: already on the disk. They return without doing anything. | d>b "synced up to here" green | hi b,d
```

This is called **group commit**, and every database does it. It explains something surprising: under more load, a database becomes more efficient per order.

What does a `Sync` cost? About 5 to 10 ms on a hard disk, 0.05 to 1 ms on an SSD, and about 1 ms on a network disk in the cloud. So one alone makes 100 to 200 orders per second on a hard disk, about 1000 on a network disk and 1000 to 20,000 on an SSD, no matter how fast the processor is.

## Step 5: clean up

The file only grows. A till that changes the same stock a thousand times per day writes a thousand records, and 999 of them are rubbish. **Compaction** writes a new file with only the newest values and then swaps it:

```go title="kv/compact.go"
package kv

import (
	"bufio"
	"fmt"
	"io"
	"os"
)

// Compact writes a new file without old values and swaps it for the old one.
// If the plug is pulled at any time, either the old or the new file is valid.
func (db *DB) Compact() (err error) {
	db.syncing.Lock()
	defer db.syncing.Unlock()
	db.mu.Lock() // nobody reads or writes meanwhile
	defer db.mu.Unlock()
	if db.err != nil {
		return db.err
	}

	name := db.path + ".new"
	f, err := os.Create(name)
	if err != nil {
		return err
	}
	swapped := false
	defer func() {
		if err != nil && !swapped {
			f.Close()
			os.Remove(name)
		}
	}()
	w := bufio.NewWriterSize(f, 1<<20)
	index := make(map[string]place, len(db.index))
	var end int64
	for key, p := range db.index {
		if _, err := io.Copy(w, io.NewSectionReader(db.f, p.off, int64(p.size))); err != nil {
			return err
		}
		index[key] = place{end, p.size}
		end += int64(p.size)
	}
	if err := w.Flush(); err != nil {
		return err
	}
	if err := f.Sync(); err != nil { // first the content ...
		return err
	}
	if err := os.Rename(name, db.path); err != nil { // ... then the name
		return err
	}
	swapped = true // from here on, f is our file
	db.f.Close()
	db.f, db.index = f, index
	db.end, db.live, db.synced = end, end, end
	if err := syncDir(db.path); err != nil { // as after a failed Sync: stop
		db.err = fmt.Errorf("kv: unusable since a failed sync: %w", err)
		return db.err
	}
	return nil
}
```

**The order is everything**: write, `Sync`, rename, sync the directory. If you rename first and the plug is pulled then, the good old file is gone, and the new one is empty. You know this pattern from [Files and JSON](/programming/go/28-files-and-json/).

**`Rename` is atomic**: whoever opens the file gets either the old or the new one, never a half one.

What about tombstones? Here they simply fall away, because the new file knows everything. In systems with several files, this is harder: a tombstone may only go when no older file contains the value any more, and when no one is still reading an older state. Otherwise the dead rise. In Cassandra, this is a well-known trap (`gc_grace_seconds`).

```go title="kv/compact_test.go"
package kv

import (
	"fmt"
	"os"
	"path/filepath"
	"sync"
	"testing"
)

func TestCompact(t *testing.T) {
	path := filepath.Join(t.TempDir(), "db")
	db := open(t, path)
	for i := range 1000 {
		must(t, db.write(kindPut, fmt.Sprint("cake", i%10), fmt.Append(nil, i)))
	}
	must(t, db.Delete("cake3"))
	before, live, _ := db.Stats()
	must(t, db.Compact())
	after, _, _ := db.Stats()
	t.Logf("before %d bytes, needed %d, after %d", before, live, after)
	if after != live {
		t.Errorf("after: %d, want %d", after, live)
	}
	want := map[string]string{}
	for i := range 10 {
		if i != 3 {
			want[fmt.Sprint("cake", i)] = fmt.Sprint(990 + i)
		}
	}
	check(t, db, want)
	must(t, db.Put("cake3", []byte("back"))) // still writable?
	want["cake3"] = "back"
	must(t, db.Close())
	check(t, open(t, path), want)
	if _, err := os.Stat(path + ".new"); !os.IsNotExist(err) {
		t.Error("something is left lying around:", err)
	}
}

func TestCompactWhileWriting(t *testing.T) {
	path := filepath.Join(t.TempDir(), "db")
	db := open(t, path)
	want := map[string]string{}
	var wg sync.WaitGroup
	for i := range 20 {
		key := fmt.Sprint("cake", i)
		want[key] = "9"
		wg.Go(func() {
			for n := range 10 {
				if err := db.Put(key, fmt.Append(nil, n)); err != nil {
					t.Error(err)
				}
			}
		})
	}
	for range 10 {
		must(t, db.Compact())
	}
	wg.Wait()
	must(t, db.Close())
	check(t, open(t, path), want)
}
```

```bash
cd ~/code/kv
go vet . && go test -race -v -run Compact . | grep -v RUN
```

```text title="Example run"
    compact_test.go:21: before 20908 bytes, needed 189, after 189
--- PASS: TestCompact (0.08s)
--- PASS: TestCompactWhileWriting (0.03s)
PASS
ok  	example.com/kv	1.123s
```

While we are cleaning up, everybody waits, because we hold the lock. For 10 MB, that doesn't matter. For 100 GB, it's a catastrophe. Real engines therefore split the log into **segments**: writing goes only into the newest, and the old ones, which nobody changes any more, are cleaned up in peace in the background.

Two questions come up as soon as there are several files:

**What if a broken record is not at the end?** In the newest segment, a broken end is normal: that was the plug. But if segment 3 is broken in the middle, and segments 4 and 5 exist, then this record **was** complete and confirmed once. So the disk has lost something, or there's a bug. Never simply cut there! Stop with a loud error, and fetch the segment from a copy or a backup. Cutting is allowed only at the end of the **last** one.

**When may an old file be deleted?** Compaction has made one new file out of three old ones. But at this moment, a reader is still standing in the middle of an old one. A lock on the **list** of files doesn't help, because the reader took its list long ago. So each file gets a counter: up when a reader takes the list, down when it's done. Compaction only marks the file as "old", and the last reader who leaves turns off the light, that means closes and deletes it.

When do you clean up? When more than half is rubbish, and the file is large enough for it to be worthwhile: `total > 64<<20 && live < total/2`.

## Step 6: kill it for real

```go title="kv/cmd/kv/main.go"
// Command kv is a small tool for the package kv.
package main

import (
	"fmt"
	"os"
	"strconv"

	"example.com/kv"
)

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(args []string) error {
	if len(args) < 2 {
		return fmt.Errorf("usage: kv FILE fill | check | get KEY | put KEY VALUE")
	}
	db, err := kv.Open(args[0])
	if err != nil {
		return err
	}
	defer db.Close()
	switch {
	case args[1] == "fill": // orders without end, each one printed after it's stored
		first := 0
		if v, err := db.Get("last"); err == nil {
			first, _ = strconv.Atoi(string(v))
		}
		for i := first + 1; ; i++ {
			if err := db.Put("last", []byte(strconv.Itoa(i))); err != nil {
				return err
			}
			fmt.Println(i)
		}
	case args[1] == "check":
		v, err := db.Get("last")
		_, _, cut := db.Stats()
		fmt.Printf("stored %s, cut off %d bytes\n", v, cut)
		return err
	case args[1] == "get" && len(args) == 3:
		v, err := db.Get(args[2])
		if err == nil {
			fmt.Printf("%s\n", v)
		}
		return err
	case args[1] == "put" && len(args) == 4:
		return db.Put(args[2], []byte(args[3]))
	}
	return fmt.Errorf("unknown command %q", args[1])
}
```

Five times, we start it, let it write, and shoot it with `kill -9`. Each time we compare: the last **confirmed** number and what is in the file.

```bash
cd ~/code/kv
go build -o kvtool ./cmd/kv
rm -f shop.db*
for i in 1 2 3 4 5; do
  ./kvtool shop.db fill > confirmed.txt &
  sleep 0.3
  kill -9 $!; wait $! 2>/dev/null
  echo "confirmed $(tail -1 confirmed.txt), $(./kvtool shop.db check)"
done
```

```text title="Example run"
confirmed 3370, stored 3371, cut off 0 bytes
confirmed 5582, stored 5583, cut off 0 bytes
confirmed 7992, stored 7993, cut off 0 bytes
confirmed 10286, stored 10287, cut off 0 bytes
confirmed 12823, stored 12824, cut off 0 bytes
```

The stored number is equal to the confirmed one, or one larger (stored, but shot before printing). **Never smaller.** That is the promise.

To be honest: `kill -9` kills only the process. The system goes on living and writes its memory to the disk later, even without `Sync`. To really test `Sync`, you need a real power cut, a virtual machine that is switched off hard, or special tools (`dm-log-writes`, CrashMonkey). This is why the order in `Compact` is a matter of thinking, not only of testing.

## In depth: how the large ones do it

Our engine has two limits: all keys must fit into memory, and you can't ask "all cakes from A to F", because a map has no order. The two great designs solve this, each in its own way.

### LSM tree: sorted, and always new files

Used by RocksDB, Cassandra, ScyllaDB, Prometheus (something similar), CockroachDB.

```boxes
title An LSM tree (log-structured merge tree)
row memory
seg memtable | sorted, newest values | blue | 6
seg WAL on disk | the log, for the power cut | gray | 6
row level 0
seg file | sorted | green | 3
seg file | sorted | green | 3
seg file | sorted | green | 3
row level 1
seg one large sorted range, in several files | merged from above | orange | 12
```

1. Each write goes into the log (like ours) and into a sorted table in memory.
2. If this is full, it's written as **one sorted file** and never changed again (an SSTable).
3. In the background, files are **merged**. Of two values for the same key, the newer one wins.

Merging sorted sources needs only one row of each in memory. With [`iter.Pull`](/programming/go/14-iterators/), you can write it beautifully: each source is a tap that you turn on when you need the next value.

```go title="merge/main.go"
package main

import (
	"fmt"
	"iter"
	"slices"
)

type row struct{ key, value string }

// merge joins two sorted sources. For the same key, newer wins.
func merge(newer, older iter.Seq[row]) iter.Seq[row] {
	return func(yield func(row) bool) {
		nextN, stopN := iter.Pull(newer)
		defer stopN()
		nextO, stopO := iter.Pull(older)
		defer stopO()
		n, okN := nextN()
		o, okO := nextO()
		for okN || okO {
			var out row
			switch {
			case !okO || okN && n.key < o.key:
				out = n
				n, okN = nextN()
			case !okN || o.key < n.key:
				out = o
				o, okO = nextO()
			default: // the same key: take the newer, skip the older
				out = n
				n, okN = nextN()
				o, okO = nextO()
			}
			if !yield(out) {
				return
			}
		}
	}
}

func main() {
	older := []row{{"cake", "12"}, {"latte", "7"}, {"tea", "3"}}
	newer := []row{{"beer", "1"}, {"cake", "11"}, {"toast", "5"}}
	for r := range merge(slices.Values(newer), slices.Values(older)) {
		fmt.Println(r.key, r.value)
	}
}
```

```text
beer 1
cake 11
latte 7
tea 3
toast 5
```

**Reading** must look in several files. So that this isn't slow, each file has a **Bloom filter**: a small field of bits that answers "is this key in there?" with "definitely not" or "perhaps". With 10 bits per key, "perhaps" is wrong in only 1 percent of the cases. So most files needn't be opened at all.

How can so few bits know so much? From the key, one calculates seven places in the field, for example with the package `hash/fnv`. When writing `tea`, these seven bits are switched on. When asking for `toast`, you look at **its** seven places. Is one of them off? Then `toast` was certainly never here. Are all on? Then perhaps, or other keys have switched them on by chance. Nobody can take a key out again, because its bits may belong to others too. And if you store the filter in a file, the calculation must be the same tomorrow: `hash/maphash` begins with a random value in each process and is wrong here.

**How are the files merged?** That's the big decision of such an engine:

| | Size-tiered | Leveled |
| --- | --- | --- |
| Rule | if four files have about the same size, make one of them | several levels, each about ten times as large as the one above. From level 1 on, files of one level never overlap |
| Writing | little is written again | much is written again |
| Reading | a key may be in many files | at most one file per level |
| Space | merging the largest needs up to twice the space | only about 10% old data |
| Good for | much is written, little is read: logs, metrics | much is read |

**Reading while others write.** A backup reads for an hour, and in the meantime, people go on ordering. It should see the state of 3 o'clock, everywhere. The trick is a number: each write gets the next one, and stores a **new version** instead of replacing the old one. A **snapshot** is nothing but a remembered number, say 1000. Whoever reads with it takes the newest version with a number up to 1000. Readers don't wait for writers, and writers don't wait for readers. (Only two who change the **same** row still take turns.) This is called **MVCC** (multi-version concurrency control), and PostgreSQL does the same.

The price: when tidying up, all versions that an open snapshot can still see must stay. So a snapshot, or a transaction, that somebody forgets to close lets the disk fill up.

### B-tree: change in place, but with a log

Used by PostgreSQL, MySQL, SQLite, and `bbolt` (written in Go, in etcd). The data lies sorted in pages of 4 to 16 KB, and above them pages with signposts. Three to four steps lead to each of a billion rows.

```tree
title Looking for "latte" in a B-tree
file root page | A to H: left page, I to Z: right page. "latte" goes right
  file page A to H | signposts to more pages
    file row page | apple cake, brownie, cake
    file row page | cocoa, espresso, ginger tea
  file page I to Z | I to M: first, N to Z: second. "latte" goes to the first
    file row page | latte: found, after three pages
    file row page | tea, toast, water
```

Here values are changed **in place**. So a page may be torn. And one `INSERT` often changes **several** pages: if a leaf is full, it is split in two, and the page above needs a new signpost. If the plug is pulled after one of three pages, the signpost is missing, and the keys in the new leaf can't be found any more. Therefore first the change goes into the log (**write-ahead log**, WAL), with `Sync`, and only later into the page. After a crash, the log is repeated. `bbolt` does it differently: it never overwrites a page but writes a copy and at the end swaps the pointer to the root. Like our `Rename`.

| | Ours (Bitcask) | LSM tree | B-tree |
| --- | --- | --- | --- |
| Writing | very fast | very fast | slower, several places |
| Reading one | 1 trip | several, with Bloom filter ~1 | 1, the upper pages are in memory |
| From A to F | impossible | good | very good |
| Keys | must fit in memory | any number | any number |
| Rubbish | compaction | compaction, the big topic | hardly any (PostgreSQL: `VACUUM`) |
| Strong at | caches, sessions | much writing: metrics, logs | mixed: shops, everything |

### Words for the operation

- **Write amplification**: 1 GB from the application becomes 10 GB on the disk, because data is rewritten at each merge. Costs the life of SSDs.

- **Write stall**: data comes in faster than the merging in the background can follow. The unmerged files pile up, reading gets slower, and at some point the engine puts on the brakes on purpose. Writing then suddenly takes seconds. The usual cause is a large import. Slow the import down, or hand over finished, sorted files, which most engines accept.
- **Durability levels**: `synchronous_commit=off` in PostgreSQL means: confirm without waiting for `Sync`. Fast, and after a power cut, the last tenths of a second are missing. For metrics fine, for money not.
- **Checkpoint**: the pages are up to date, the log before this may be deleted. If your WAL disk is full, a checkpoint or a replica that has stopped fetching is usually behind it.

### Connect it to the server

In the [last lesson](/programming/go/40-network-protocols/), `shelf` had a handler that kept everything in memory. Exchange it, and the vacuum cleaner may come. `shelf` and `kv` are two modules in two folders, so a [workspace](/programming/go/13-packages-and-modules/#work-on-two-modules-at-once) connects them:

```bash norun
cd ~/code/shelf
go work init . ../kv
cat > server/stored.go <<'END'
package server

import (
	"errors"

	"example.com/kv"
	"example.com/shelf/wire"
)

// Stored is a handler that keeps everything in a kv store.
func Stored(db *kv.DB) Handler {
	return func(r wire.Request) wire.Response {
		switch r.Cmd {
		case wire.Get:
			v, err := db.Get(r.Key)
			if errors.Is(err, kv.ErrNotFound) {
				return wire.Response{Status: wire.NotFound}
			}
			if err != nil {
				return wire.Response{Status: wire.Failed, Value: []byte(err.Error())}
			}
			return wire.Response{Value: v}
		case wire.Put:
			if err := db.Put(r.Key, r.Value); err != nil {
				return wire.Response{Status: wire.Failed, Value: []byte(err.Error())}
			}
			return wire.Response{}
		}
		return wire.Response{Status: wire.Failed, Value: []byte("unknown command")}
	}
}
END
```

In `main.go`, two changes. Add `"example.com/kv"` to the imports, and in the case `serve`, open the store and hand it over:

```go norun
db, err := kv.Open("shelf.db")
if err != nil {
	return err
}
defer db.Close()
s := &server.Server{Handle: server.Stored(db), Log: slog.Default(), MaxConns: 1000, Idle: time.Minute}
```

Now the test with the vacuum cleaner:

```bash norun
go build -o shelf .
./shelf serve 2> log.txt & p=$!
sleep 0.5
./shelf put cake 11
kill -9 $p
./shelf serve 2> log.txt & p=$!
sleep 0.5
./shelf get cake
kill $p
```

```text title="Example run"
11
```

Killed without a warning, and the eleven cakes are still there.

## Exercises

**Recall**

1. What does `Write` guarantee, what does `Sync` guarantee?
2. What is the index for, and why isn't it stored?
3. Why must deleting be a record of its own?

**Apply**

4. Write `Keys() []string`, sorted.
5. Add automatic cleaning up: `Put` starts `Compact` when more than half is rubbish and the file is larger than 1 MB.
6. Show with a test that without the checksum, `TestPlugPulledAtEveryByte` fails. (Take the check out of `decode` and run it.) Which test fails instead?

**Troubleshoot**

7. A colleague calls `os.Rename` and then `f.Sync()`. What can happen?
8. After a power cut, the file is there, with the right length, but full of zeros. How is that possible, and what does our engine do?
9. The database is slow only when a single process writes, and fast with a hundred. Explain it.

**Design**

10. A service writes metrics, 50,000 values per second. After a crash, the last second may be missing. How do you write?
11. Starting takes 4 minutes, because 80 GB of log are read. What can you do?
12. When would you use an engine of your own in production?

<details>
<summary>Solutions</summary>

1. `Write`: the system has the data; it survives the death of the process, but not a power cut. `Sync`: the disk has it.
2. It says where the newest value lies, without searching. It can be made anew from the log at any time, so it can never contradict it.
3. The file is only written at the end. Without a record "gone", the old value would be found again at the next start.
4. `slices.Sorted(maps.Keys(db.index))`, under `RLock`.
5. In `write`, look at `db.end` and `db.live` before unlocking, and after `syncUpTo`, call `db.Compact()` if needed. `Compact` takes the locks itself, so never call it while you hold one.
6. The cut test still passes, because a cut is noticed by the length. `TestOneWrongBitIsNoticed` fails. The checksum is for damage, the length for tearing. In reality, both occur, see 8.
7. The name already points to the new file, whose content isn't on the disk yet. A power cut in between: old one gone, new one empty.
8. The file system had already stored the new length, but not the content. The checksum of a record of zeros doesn't fit (`crc32` of 9 zero bytes isn't 0; but that of **no** bytes is! A format whose checksum covers only the content would take eight zeros for a valid empty record): `errBroken`, it's cut off there.
9. Group commit. One alone waits for one `Sync` per value, a hundred share one.
10. Write into a `bufio.Writer`, once per second `Flush` and `Sync`. And say it clearly in the documentation.
11. When closing and now and then, write the index as a file of its own ("hint file"), with checksum and the position up to which it applies. When starting, read it and then only the rest of the log. Clean up more often.
12. Practically never. Take SQLite, PostgreSQL, `bbolt`, Pebble. But now you know what you ask them for.

</details>

## Break-fix scenario

Time limit: 45 minutes. Run `bash ~/learn/labs/programming/go/41-storage-engine/break.sh`. It makes `~/code/broken41`. Run the tests as it says.

**What Mira reports:** "After the power cut on Tuesday, the journal of the till didn't open any more at all. And after the one on Thursday, it did open, but everything that we entered afterwards was gone the next morning!"

<details>
<summary>Solution</summary>

1. `Open` returns an error for a torn last record. But this is the normal case after a power cut. Stop there and keep what is good.
2. After that, the next record is written **behind** the rubbish. At the next start, reading ends at the rubbish, and everything after it's invisible. `f.Truncate(end)`, and write at `end`.
3. The checksum is calculated but never compared. A changed amount goes through. Compare in `readRecord`, return `errBroken`. Head and text lie in two slices: `crc32.Update(crc32.ChecksumIEEE(head[4:]), crc32.IEEETable, text)` continues the calculation.
4. `Append` never calls `Sync`. No test here can show this! You find it only by reading. Did you?

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? When is data safe from a power cut?
- After `Write`
+ After `Sync`, without an error
- After `Close`
! `Close` doesn't sync either.

? Why does an append-only log survive a crash well?
+ Only the end can be broken
- It is compressed
- It is smaller
! Old data is never touched.

? What do you recognise damaged data with? Type the word.
= checksum
= crc
= crc32
= a checksum
! In front of each record.

? `Sync` returns an error. What do you do?
- Try again until it works
+ Consider the store unusable, open it anew
- Ignore it, the next one catches up
! A second `Sync` may say "fine", although data is missing.

? In which order do you replace a file?
- Rename, write, sync
+ Write, sync, rename, sync the directory
- Write, rename, sync
! First the content, then the name.

? A hundred writers share a few syncs. What is this called? Type the two words.
= group commit
! The next one takes along all who are waiting.

? What is a tombstone?
+ A record that says: this key is deleted
- A broken disk
- The end of the file
! Otherwise the old value comes back.

? What does a Bloom filter answer?
- "Yes" or "no", always right
+ "Definitely not" or "perhaps"
- Where the value is
! It saves opening most of the files.

? Which design is used by PostgreSQL for its indexes? Type it.
= b-tree
= btree
= b tree
! With a write-ahead log in front of it.

? Reading a record at start fails with an input/output error. What may you **not** do?
- Return the error
+ Cut the file off there
- Log it
! What comes after it may be healthy.
```

## Common mistakes

- **Confirming before `Sync`.** Everything is fast, and everything is fine, until the plug.
- **`defer f.Close()` without looking at the error** when writing. Some errors only appear there.
- **JSON file, rewritten completely each time, in place.** The most frequent home-made database, and the first to break.
- **Writing with two processes.** Lock.
- **No test for a torn file.** It costs ten lines.

## In production

- **The disk may lie.** Cheap SSDs say "done" when the data is only in their cache. Server SSDs have capacitors for this ("power loss protection").
- **Watch free space.** Compaction needs room for the new file **beside** the old one. A disk that is 60 percent full can be too full.
- **A backup is no copy of a file that is being written to.** Use the tool of the database, or a snapshot of the disk, and test the restoring.
- **Containers:** the file system of the container is gone with it. Data belongs on a volume.

## The same idea in other languages

- **Python:** `f.flush()` empties Python's own buffer, only `os.fsync(f.fileno())` corresponds to `Sync`. Many forget the second.
- **Rust:** `file.sync_all()`. And whoever ignores the `Result` gets a warning from the compiler.
- **Everywhere:** SQLite calls itself "a replacement for `fopen`". For a small service with one file, that's the right answer in every language.

## Oral questions

1. *What happens from "INSERT" to "stored"?* Strong answer: log, sync, confirm, pages later, checkpoint, group commit. ([Mental model](#mental-model), [B-tree](#b-tree-change-in-place-but-with-a-log))
2. *How do you test that no data is lost after a crash?* Strong answer: cut at every byte, flip bits, kill, the limits of `kill -9`. ([Step 3](#step-3-pull-the-plug-at-every-byte))
3. *How do you replace a file safely?* Strong answer: new file, sync, rename, sync the directory, why this order. ([Step 5](#step-5-clean-up))
4. *LSM tree or B-tree?* Strong answer: writing against reading, amplification, compaction, examples. ([Large ones](#in-depth-how-the-large-ones-do-it))
5. *What does `fsync=off` mean?* Strong answer: confirmed without the disk, faster, damage possible, when acceptable. ([Words](#words-for-the-operation))

## Cheat sheet

| Task | How |
| --- | --- |
| Really on the disk | `f.Sync()`, check the error |
| New or renamed file is permanent | open the directory, `d.Sync()` |
| Replace a file | write `x.new`, `Sync`, `os.Rename`, sync the directory |
| Checksum | `crc32.ChecksumIEEE(b)` |
| Read and write at a place | `f.ReadAt(b, off)`, `f.WriteAt(b, off)` |
| Read a section | `io.NewSectionReader(f, off, n)` |
| Shorten | `f.Truncate(n)` |
| Lock against other processes | `syscall.Flock(int(f.Fd()), syscall.LOCK_EX\|syscall.LOCK_NB)` |
| Merge sorted sources | `iter.Pull` for each |

## Primary sources

- [Bitcask: A Log-Structured Hash Table for Fast Key/Value Data](https://riak.com/assets/bitcask-intro.pdf): 6 pages, very readable
- [Files are hard](https://danluu.com/file-consistency/) by Dan Luu
- [PostgreSQL: Write-Ahead Logging](https://www.postgresql.org/docs/current/wal-intro.html) and [Fsync errors](https://wiki.postgresql.org/wiki/Fsync_Errors)
- [bbolt](https://github.com/etcd-io/bbolt) and [Pebble](https://github.com/cockroachdb/pebble): two real engines in Go
- [SQLite: Atomic Commit](https://www.sqlite.org/atomiccommit.html)

```next
Thursday, 6 p.m., the vacuum cleaner. The server goes out. One minute later: "cake: 11". Mira hasn't noticed anything. That's the point.
On Saturday comes the market. In one hour, 900 orders come in, and the kitchen can manage 200. The web shop waits for the kitchen, the guests wait for the web shop, and then everything stands still. The orders must be put somewhere until the kitchen has time. A queue! That's only a list, isn't it? Then a baker takes an order out, and falls ill. Is the order done? Lost? Does somebody bake it a second time?
/programming/go/42-message-queue/ | A message queue
```
