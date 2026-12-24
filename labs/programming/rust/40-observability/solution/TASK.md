# Lamps for a service

The service gives out orders at `/orders/{id}`. It works, but nobody can see what it is doing.

1. **Metrics.** Fill `Metrics` with two entries, and register them:
   - `http_requests`: a counter with the labels `route` and `status`
   - `http_request_seconds`: a histogram with the limits 0.01, 0.05, 0.1, 0.3 and 1
   `show_metrics` gives them out at `/metrics`.

2. **The layer `lamps`** around each request:
   - a span `request` with the fields `request_id` (1, 2, 3 ...), `method` and `route`
   - one event `finished` at the end, inside this span, with `status` and `ms`
   - count and measure

3. The route is the **pattern** `/orders/{id}`, not the address. Hint: `request.extensions().get::<MatchedPath>()`.

4. The messages of `look_up` must carry the right `request_id`, also when 40 requests run at the same time.

5. The token from the header `Authorization` must never appear.

`cargo test` tells you how far you are. Then start it with `cargo run`, and ask it:

    curl http://127.0.0.1:8400/orders/7
    curl http://127.0.0.1:8400/metrics
