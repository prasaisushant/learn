---
title: System design
description: Caching, queues, replication, consensus and capacity planning for reliable systems.
sidebar:
  label: Overview
  order: 0
---

System design is mostly about trade-offs. A good design states what it gives up,
as well as what it gains.

## Topics

| Topic | What it covers | Main trade-off |
| --- | --- | --- |
| Caching | Cache placement, expiry, invalidation, stampedes | Speed against stale data |
| Queues | Delivery guarantees, ordering, retries, back-pressure | Resilience against added delay |
| Replication | Leader and follower, multi-leader, quorum, replication lag | Consistency against latency |
| Partitioning | Shard keys, rebalancing, hot spots | Scale against simpler queries |
| Consensus | Raft, quorums, leader election, split brain | Safety against availability |
| Reliability | Timeouts, retries, circuit breakers, graceful degradation | Protection against complexity |
| Capacity planning | Estimates, headroom, load testing | Cost against risk |

## Questions to ask of any design

1. What must it do, and how much traffic must it handle?
2. What data does it store, and how fresh must reads be?
3. What happens when each part fails?
4. Which part reaches its limit first?
5. How is it deployed, monitored and rolled back?

How to run real databases and message systems is covered under
[Databases and messaging](/databases/).
