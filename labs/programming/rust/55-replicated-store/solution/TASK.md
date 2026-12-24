# The rules of Raft

In `src/raft.rs`, three places are empty. The rest, the store around it, and the simulation are complete.

1. **`Message::Elect { last, last_term, .. }`**: "please elect me". Say yes if the term is not old, if you have not yet voted for somebody else in this term, and if their log is at least as up to date as yours: first the term of the last entry counts, then the length. Whoever says yes remembers the vote, marks it for saving (`self.mark(..)`), and waits anew (`self.wait`). Answer in every case with `Message::Vote`.
2. **`Message::Append { before, before_term, entries, committed, .. }`** (the term is not old here): the sender is the leader, so follow them and wait anew.
   - If you have no entry `before`, or if it has another term: answer `Different` with a number from which the leader should try. Simple: `before`. Better: go back over the whole term that does not fit. Never 0.
   - Otherwise, take over the entries. Cut off your log only where an entry has another term, not if you simply have more. `mark(n)` says: from entry n + 1 on, the log is changed.
   - `committed` becomes the leader's number, but at most `before + entries.len()`, and never smaller than now.
   - Answer `Same`.
3. **`count`**: find the largest number that a majority has (your own log counts too). If it is larger than `committed`, and if this entry is from the present term, then it is certain.

Test: `cargo test`. If a story ends badly, you see its seed. Then put only this seed into `whatever_happens_nobody_contradicts`, and print what happens in `with`.
