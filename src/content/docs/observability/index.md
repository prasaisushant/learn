---
title: Observability
description: Metrics, logs, traces, alerting, service level objectives and incident reviews.
sidebar:
  label: Overview
  order: 0
---

Monitoring tells you that something is wrong. Observability helps you find out
why, including for faults you did not predict.

## The three signals

| Signal | Best for | Example tools |
| --- | --- | --- |
| Metrics | Trends, dashboards and alerts at low cost | Prometheus, Grafana, Zabbix |
| Logs | Exact detail about a single event | Loki, Elasticsearch |
| Traces | Where time goes as a request crosses services | OpenTelemetry, Tempo, Jaeger |

## Topics

| Topic | What it covers |
| --- | --- |
| Metrics | Counters, gauges, histograms, labels, cardinality |
| Querying | PromQL and LogQL |
| Alerting | Alerting on symptoms, routing, grouping, reducing noise |
| Service levels | SLIs, SLOs, error budgets, burn-rate alerts |
| Tracing | Spans, context propagation, sampling |
| Incident reviews | Timelines, contributing causes, useful follow-up actions |

## What to measure first

For a service, start with latency, traffic, errors and saturation. For a
resource such as a disk or CPU, start with utilisation, saturation and errors.
