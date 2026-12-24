# Ordering from a supplier who is not always well

1. `pause(attempt, chance)`: at most 100 ms after the first attempt, then 200, 400, 800 ... but never more than 5 seconds. `chance` (0 to 1) picks a point between 0 and this maximum. It must also survive `attempt = u32::MAX`.

2. `Breaker`: closed, open, half open.
   - `allows(now)`: closed: yes. Open: no, until `rest` is over. Then yes for exactly **one** request.
   - `report(good, now)`: a success closes it and sets the counter back. `allowed_failures` failures in a row open it. A failed trial opens it again.

3. `Supplier::order(kilos)`: sends `kilos` as text with `POST` and the header `Idempotency-Key`.
   - One order has **one** key, however many requests it takes.
   - 2xx: `Accepted`. 4xx except 429: `Refused`, at once. Everything else may be tried again, up to `tries` times, with `pause` in between. After that: `Unknown`.
   - Ask the breaker before each request, and report the result to it. A clear "no" counts as good: the supplier is well.
   - If the breaker does not allow the first request, the result is `NotSent`.
