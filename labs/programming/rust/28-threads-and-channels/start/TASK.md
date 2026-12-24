# Four nozzles

Fill in the three functions in `src/lib.rs`. The tests also look at the clock: with only one thread, they are too slow.

1. `best_day(days, value)`: gives the index of the day with the highest `value(day)`. If two are equal, the first one. `value` is slow. Use as many threads as you like in `thread::scope`, each with its own part of the list. An empty list gives `None`.

2. `brew_all(orders, nozzles)`: every order is brewed with `brew` (20 milliseconds). `nozzles` threads take the orders one after the other out of a common queue. Give back the ready cups, sorted by the number of the order.
   A `Receiver` cannot be copied. So give each nozzle a channel of its own with one place (`sync_channel(1)`), and distribute the orders in turn. All ready cups go into one common channel.

3. `first_answer(sources, limit)`: asks all sources at the same time, and gives back the answer that comes first. If nothing has come after `limit`, `None`. Do not wait for the slow ones: so use `thread::spawn`, not a scope.
