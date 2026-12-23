---
title: SRE and reliability
description: Reliability targets, on-call, incident response, disaster recovery, chaos testing and reducing manual work.
sidebar:
  label: Overview
  order: 0
---

Site reliability engineering (SRE) treats operations as an engineering problem.
It asks how reliable a service must be, measures that, and uses the result to
decide between new features and more stability.

```mermaid
flowchart LR
  target[Set a target] --> measure[Measure it]
  measure --> alert[Alert when users are affected]
  alert --> respond[Respond]
  respond --> review[Review]
  review --> improve[Improve the system]
  improve --> measure
```

## Topics

| Topic | What it covers | Common tools |
| --- | --- | --- |
| Service levels | SLIs, SLOs, SLAs, error budgets and what to do when one is spent | Prometheus, Sloth |
| On-call | Rotations, escalation, handover, useful alerts, healthy workload | PagerDuty, Prometheus Alertmanager |
| Incident response | Severity, roles, communication, stopping the damage before finding the cause | Runbooks, status pages |
| Incident reviews | Timelines, contributing causes, actions that get done, no blame | Review templates |
| Reducing manual work | Finding repeated work (toil), measuring it, automating it | Ansible, scripts, operators |
| Disaster recovery | Recovery time and recovery point targets, failover, restore tests | Backups, second region |
| Chaos testing | Breaking things on purpose, in a controlled way, to test assumptions | Chaos Mesh, LitmusChaos |
| Capacity | Load tests, headroom, forecasting, overload protection | k6, Locust |
| Release safety | Small changes, canary releases, feature flags, fast rollback | Argo Rollouts, feature flags |
| Production readiness | Checks that a service must pass before it goes live | Checklists, reviews |

## Terms that are easy to mix up

| Term | Meaning | Example |
| --- | --- | --- |
| SLI | What you measure | Share of requests answered without an error |
| SLO | The target you set for it | 99.9% over 30 days |
| SLA | A promise to customers, with consequences | Money back below 99.5% |
| Error budget | What the SLO allows to fail | 0.1%, about 43 minutes in 30 days |
| RTO | How long recovery may take | Back within 1 hour |
| RPO | How much recent data may be lost | At most 5 minutes of data |

## First steps in an incident

1. **Say that it is an incident**, and name one person who leads it.
2. **Find out who is affected**, and how badly.
3. **Stop the damage first:** roll back, switch over or turn the feature off.
4. **Tell people** what is known and when the next update comes.
5. **Write down times and actions** while they happen.
6. **Look for the cause** once users are served again.

Metrics, logs and alerts are covered under [Observability](/observability/).
Design for failure is covered under [System design](/system-design/).
