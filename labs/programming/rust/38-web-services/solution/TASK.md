# Reservations

| Request | Answer |
| --- | --- |
| `POST /reservations` with `{"table": 4, "hour": 18}` | 201 and `{"id": 1, "table": 4, "hour": 18}` |
| `GET /reservations/{id}` | 200 and the reservation |
| `DELETE /reservations/{id}` | 204, no body |
| `GET /live` | 200, without a token |

Rules:

1. All except `/live` need the header `Authorization: Bearer TOKEN`. Otherwise: 401, `no_token`.
2. Tables are 1 to 12, hours 8 to 21. Everything else, and also JSON that cannot be read: 422, `bad_input`.
3. The same table at the same hour only once: 409, `taken`. Also if 50 requests arrive at the same moment.
4. A foreign reservation looks exactly like one that does not exist: 404, `not_found`.
5. Every error is JSON: `{"error": "taken", "message": "..."}`.
6. Tell the kitchen (`tell_the_kitchen`) about each new reservation. This takes time. Nobody else should have to wait for it.

Types, errors and the store are prepared in `src/lib.rs`. `cargo test` tells you how far you are.
Then start it with `cargo run` and try it with `curl`.
