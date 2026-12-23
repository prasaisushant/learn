---
title: Databases and messaging
description: Running PostgreSQL, MySQL, Redis and Kafka, with backups, replication, upgrades and monitoring.
sidebar:
  label: Overview
  order: 0
---

Most services can be thrown away and started again. The ones that hold data
cannot. This section is about running those systems: keeping the data safe, the
answers fast, and the upgrades boring.

## The main systems

| System | What it is | Typical use | Watch closely |
| --- | --- | --- | --- |
| PostgreSQL | Relational database | Main data of an application | Connections, vacuum, replication lag, disk space |
| MySQL, MariaDB | Relational database | Web applications | Connections, replication lag, slow queries |
| Redis, Valkey | Data kept in memory | Cache, sessions, counters, simple queues | Memory, evicted keys, slow commands |
| Kafka | Log of events, spread over several brokers | Streams between services | Consumer lag, under-replicated partitions, disk space |
| RabbitMQ | Message broker | Task queues | Queue length, unacknowledged messages, memory |

Valkey is an open source continuation of Redis that began when Redis changed its
licence.

## Topics

| Topic | What it covers | Common tools |
| --- | --- | --- |
| SQL basics | Tables, joins, indexes, transactions, reading a query plan | `psql`, `mysql`, `EXPLAIN` |
| Backup and restore | Logical and physical backups, point-in-time recovery, restore tests | `pg_dump`, pgBackRest, Percona XtraBackup |
| Replication | Synchronous and asynchronous copies, lag, read replicas | Streaming replication, MySQL replication |
| High availability | Automatic failover, split brain, how clients find the primary | Patroni, MySQL InnoDB Cluster, Redis Sentinel |
| Connections | Limits, pooling, timeouts | PgBouncer, ProxySQL |
| Performance | Slow queries, missing indexes, locks, memory settings | `pg_stat_statements`, slow query log |
| Schema changes | Changes without downtime, long locks, safe rollback | Flyway, Liquibase, gh-ost |
| Upgrades | Minor and major versions, tests, a way back | `pg_upgrade`, logical replication |
| Security | Users, privileges, encryption, audit | TLS, roles |
| Kafka operations | Topics, partitions, replication, retention, consumer groups | Kafka command-line tools, Strimzi |
| Managed or your own | Cost, control, limits, leaving again | RDS, Azure Database, Cloud SQL, operators |

## Rules for systems that hold data

- **A backup counts only after you have restored it.** Test this regularly and measure how long it takes.
- **Replication is not a backup.** A wrong `DELETE` reaches every copy within moments.
- **Keep one copy elsewhere**, in another account or place, protected from deletion.
- **Watch disk space early.** A full disk stops a database completely.
- **Never open a database to the internet.** Allow only the applications that need it.
- **Practise the failover** before you need it at night.

The theory of replication, partitioning and queues is under
[System design](/system-design/).
