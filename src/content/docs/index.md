---
title: Roadmap and progress
description: A 14-week plan to rebuild infrastructure engineering fundamentals and prove each one unaided, with a progress tracker.
sidebar:
  label: Roadmap
  order: 0
---

These are my working notes on infrastructure engineering, from the basics to
advanced topics. The goal is to work, troubleshoot and explain things unaided,
including live in front of other engineers.

The plan started on 22 December 2026. Lessons are written for the current
Ubuntu LTS (26.04), and each page states the versions it was written for.

## When a lesson counts as complete

All four must be true:

1. The lab and the troubleshoot exercises are finished using only man pages and `--help`.
2. The quiz score is 85% or more at the first attempt.
3. The break-fix scenario is solved within its time limit.
4. The notes page is written from memory and reviewed.

Each completed lesson gets a recall quiz after 1 day, 1 week and 1 month.

## 14-week plan

| Weeks | Dates | Module | Focus |
| --- | --- | --- | --- |
| 1-2 | 22 Dec - 4 Jan | Linux | Processes, signals, systemd, filesystems, permissions, boot |
| 3-6 | 5 Jan - 1 Feb | Networking | CCNA 200-301 v2.0 topics on Linux, then TLS and HTTP, DNS internals, load balancing, BGP basics, Kubernetes networking |
| 7 | 2 - 8 Feb | Bash and Git | Both from memory |
| 8-9 | 9 - 22 Feb | Containers and Kubernetes internals | Namespaces, cgroups, control plane and node components |
| 10-12 | 23 Feb - 14 Mar | CKA | Timed practice, then the exam |
| 13 | 15 - 21 Mar | Capstone | Terraform, a CI pipeline and Argo CD take an empty account to a running app |
| 14 | 22 - 28 Mar | Review | Timed troubleshooting and whiteboard design reviews |

Every week also has:

- one small Go exercise without autocomplete
- one break-fix scenario that mixes earlier lessons, with a 5-line postmortem
- one flashcard quiz on recall items such as subnet masks, ports, flags and signal numbers

## Full curriculum

After week 14, the advanced column continues at one module a month.

| Track | Basics | Advanced | Proof I can do it unaided |
| --- | --- | --- | --- |
| Linux | Processes, permissions, systemd, logs | Boot, cgroups, strace, kernel tuning | Fix a broken VM in 20 minutes |
| Networking | Subnetting, TCP, DNS, HTTP/TLS | nftables, BGP basics, load balancing | Trace one HTTPS request packet by packet |
| Code | Bash, Git, Go syntax | Concurrency, testing, data structures | Write a 150-line tool with tests |
| Kubernetes | Pods, services, images | Scheduling, CNI, RBAC, etcd restore | Pass the CKA and build a kubeadm cluster by hand |
| Delivery | Terraform state, pipelines | GitOps, policy as code, image signing | Take an empty account to a running app |
| Cloud | IAM, VPC, storage | Azure admin depth, multi-account design | Defend a design for 30 minutes |
| Observability | Metrics, logs, alerts | SLOs, tracing, postmortems | Run a game day |
| Security | Hardening, secrets | Threat modelling, ISO 27001 controls | Map CIS hardening work to controls |
| System design | Caching, queues, replication | Consensus, capacity planning | Whiteboard a design in 45 minutes |

## Progress tracker

One row per lesson, added when the lesson starts. The quiz score is always the
first attempt. The break-fix time is written as time taken / time limit.

| Module | Lesson | Lab done | Quiz score | Break-fix time | Notes reviewed | Next recall date |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |
