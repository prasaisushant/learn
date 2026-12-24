#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken44"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken44

go 1.26.0
END
cat > "$d/vote.go" <<'END'
// Package vote is the election part of Raft: who may lead?
package vote

// A Node is one machine. IDs begin with 1.
type Node struct {
	ID    int
	Term  int   // the newest term I know
	Voted int   // whom I voted for in this term, 0: nobody
	Log   []int // the term of each entry in my list
}

// A Request is the question "will you vote for me?".
type Request struct {
	From, Term int
	Len        int // length of the candidate's list
	LastTerm   int // term of the last entry, 0 if the list is empty
}

func lastTerm(log []int) int {
	if len(log) == 0 {
		return 0
	}
	return log[len(log)-1]
}

// Majority returns how many of n machines are needed for a decision.
func Majority(n int) int { return n / 2 }

// Ask starts an election: a new term, and a vote for myself.
func (n *Node) Ask() Request {
	n.Term++
	n.Voted = n.ID
	return Request{From: n.ID, Term: n.Term, Len: len(n.Log), LastTerm: lastTerm(n.Log)}
}

// HandleVote answers a request with yes or no.
func (n *Node) HandleVote(r Request) bool {
	if r.Term < n.Term {
		return false
	}
	if r.Term > n.Term {
		n.Term = r.Term
	}
	return n.upToDate(r)
}

// upToDate says whether the list of the candidate is at least as new as mine.
func (n *Node) upToDate(r Request) bool {
	return r.Len >= len(n.Log)
}

// Elect lets the candidate ask all others. Unreachable ones are not in the list.
func Elect(candidate *Node, reachable []*Node, size int) bool {
	r := candidate.Ask()
	votes := 1
	for _, n := range reachable {
		if n != candidate && n.HandleVote(r) {
			votes++
		}
	}
	return votes >= Majority(size)
}
END
cat > "$d/vote_test.go" <<'END'
package vote

import "testing"

func TestMajority(t *testing.T) {
	for n, want := range map[int]int{1: 1, 2: 2, 3: 2, 4: 3, 5: 3, 7: 4} {
		if got := Majority(n); got != want {
			t.Errorf("Majority(%d) = %d, want %d", n, got, want)
		}
	}
}

func TestDigger(t *testing.T) {
	a, b, c, d, e := &Node{ID: 1}, &Node{ID: 2}, &Node{ID: 3}, &Node{ID: 4}, &Node{ID: 5}
	harbour, station := []*Node{a, b}, []*Node{c, d, e}
	if Elect(a, harbour, 5) {
		t.Error("two of five have elected a leader")
	}
	if !Elect(c, station, 5) {
		t.Error("three of five can't elect a leader")
	}
}

func TestTwoCandidatesInOneTerm(t *testing.T) {
	n := &Node{ID: 3}
	first := n.HandleVote(Request{From: 1, Term: 1})
	again := n.HandleVote(Request{From: 1, Term: 1}) // the answer got lost, node 1 asks again
	second := n.HandleVote(Request{From: 2, Term: 1})
	if !first || !again || second {
		t.Errorf("node 1: %v, node 1 again: %v, node 2: %v; want true true false", first, again, second)
	}
}

func TestNewTermNewVote(t *testing.T) {
	n := &Node{ID: 3}
	n.HandleVote(Request{From: 1, Term: 1})
	if !n.HandleVote(Request{From: 2, Term: 2}) {
		t.Error("no vote for node 2 in the new term")
	}
	if n.HandleVote(Request{From: 1, Term: 1}) {
		t.Error("a vote for a term from the past")
	}
}

func TestOffAllDay(t *testing.T) {
	// Node 1 was cut off and has a long list of things that were never final.
	old := &Node{ID: 1, Term: 7, Log: []int{1, 2, 2, 2, 2, 2}}
	b := &Node{ID: 2, Term: 5, Log: []int{1, 5, 5}}
	c := &Node{ID: 3, Term: 5, Log: []int{1, 5, 5}}
	if Elect(old, []*Node{b, c}, 3) {
		t.Error("the node that was off all day leads: the orders of term 5 are lost")
	}
	if !Elect(b, []*Node{old, c}, 3) && !Elect(b, []*Node{old, c}, 3) && !Elect(b, []*Node{old, c}, 3) {
		t.Error("node 2 can't become the leader")
	}
}
END
echo "Broken. Go to $d and run: go test"
