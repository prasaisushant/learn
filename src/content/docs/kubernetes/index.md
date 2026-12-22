---
title: Containers and Kubernetes
description: How containers work on Linux and how Kubernetes schedules, connects and secures them.
sidebar:
  label: Overview
  order: 0
---

A container is a normal Linux process with a restricted view of the system.
Kubernetes decides where those processes run, connects them and replaces them
when they fail.

```mermaid
flowchart LR
  user[kubectl] --> api[API server]
  api <--> etcd[(etcd)]
  sched[Scheduler] --> api
  cm[Controller manager] --> api
  kubelet[kubelet on each node] --> api
  kubelet --> rt[Container runtime]
  rt --> pod[Pod processes]
```

The control plane components and each kubelet communicate through the API server,
and only the API server talks to etcd.

## Topics

| Topic | What it covers |
| --- | --- |
| Container internals | Namespaces, cgroups, capabilities, layered filesystems |
| Images | Build stages, layers, caching, registries, signing |
| Workloads | Pods, Deployments, StatefulSets, DaemonSets, Jobs |
| Configuration | ConfigMaps, Secrets, probes, requests and limits |
| Scheduling | Affinity, taints, topology spread, priority |
| Networking | CNI plugins, Services, Ingress, Gateway API, network policies |
| Storage | Volumes, claims, storage classes, CSI drivers |
| Access | Service accounts, RBAC, admission control, Pod Security Standards |
| Operations | `kubeadm`, upgrades, etcd backup and restore |
| Troubleshooting | Pending pods, crash loops, failed DNS, broken nodes |

## First commands for a failing pod

```bash
kubectl get pod POD -o wide              # status, restarts and node
kubectl describe pod POD                 # events and container state
kubectl logs POD --previous              # logs from the last crashed container
kubectl get events --sort-by=.lastTimestamp
```
