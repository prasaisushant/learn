# The heart of a message queue

Everything in memory. The time comes in as a parameter, so no test has to wait.

- `put(job)`: goes to the end.
- `take(now)`: lends out the job that has been waiting for the longest and may run now. It gets a new `receipt` each time. `tries` is 1 at the first time.
- `ack(receipt, now)`: the job is done and disappears.
- `nack(receipt, now)`: the job has failed and is given back.
- A job whose lease has run out is given back too, as if it had failed at the moment when the lease ended. The worker is probably dead, so nobody will tell you. Look for such jobs at the beginning of `take`, `ack` and `nack`.
- `ack` and `nack` with a receipt that is no longer valid change nothing, and give `false`.
- A job that is given back waits: `first_pause` after the first failure, then twice as long each time. Others may overtake it.
- After `max_tries` lendings without success, a job goes to `dead`, and is never lent out again.
- `len`: waiting and lent out together, without the dead ones.

Think first: what must the queue know about a job that is waiting, and what about one that is lent out? Hint for `out`: a map from the receipt to the job.
