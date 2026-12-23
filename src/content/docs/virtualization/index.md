---
title: Virtualization and storage
description: KVM, VMware vSphere, Proxmox VE and Ceph for companies that run their own servers.
sidebar:
  label: Overview
  order: 0
---

A **hypervisor** lets one physical server run many virtual machines, each with
its own operating system. Cloud providers work this way, and many companies still
run their own servers for reasons of cost, law or speed.

```mermaid
flowchart TB
  vm1[Virtual machine] --> hv[Hypervisor cluster]
  vm2[Virtual machine] --> hv
  vm3[Virtual machine] --> hv
  hv --> h1[Server 1]
  hv --> h2[Server 2]
  hv --> h3[Server 3]
  h1 --> st[(Shared storage)]
  h2 --> st
  h3 --> st
```

Shared storage is what allows a virtual machine to move from one server to
another while it runs, and to restart elsewhere when a server fails.

## Platforms compared

| Area | KVM with libvirt | Proxmox VE | VMware vSphere |
| --- | --- | --- | --- |
| What it is | The hypervisor in the Linux kernel, with a management layer | A complete platform built on KVM and Linux containers | A commercial platform with its own hypervisor, ESXi |
| Management | `virsh`, virt-manager | Web interface, command line, API | vCenter Server |
| Moving a running machine | `virsh migrate` | Live migration | vMotion |
| Restart after a server failure | Needs extra software | High availability in a cluster | vSphere HA |
| Spreading the load | By hand | Cluster resource scheduler | DRS |
| Shared storage | NFS, iSCSI, Ceph | Ceph built in, NFS, iSCSI, ZFS replication | VMFS, NFS, vSAN |
| Backup | Snapshots and scripts | Proxmox Backup Server | Partner products through an API |

## Topics

| Topic | What it covers |
| --- | --- |
| How virtualization works | CPU support, virtual memory, virtual devices, virtio, nested virtualization |
| Virtual machine resources | vCPUs, overcommitment, CPU ready time, ballooning, NUMA |
| Virtual networking | Bridges, virtual switches, VLANs, bonding |
| Images and automation | Templates, cloud-init, Packer, Terraform |
| Clusters | Quorum, fencing, live migration, maintenance without downtime |
| Storage types | Block, file and object storage; SAN, NAS, RAID, ZFS |
| Ceph | Monitors, OSDs, pools, placement groups, CRUSH, recovery |
| Ceph services | RBD for disks, CephFS for files, RGW for objects |
| Backup and recovery | Snapshots, application-consistent backups, restore tests |
| Migration | Moving between platforms, drivers, downtime, a way back |
| Hardware | Firmware, remote management (IPMI, Redfish), disk failure, spare parts |

## Rules that prevent most trouble

- **A snapshot is not a backup.** It depends on the original disk, and it grows and slows the machine down over time.
- **Use an odd number of voting cluster members, at least three.** With two, neither side can know whether the other one is dead.
- **Keep enough free capacity** to run everything with one server missing.
- **Never let a Ceph cluster fill up.** It needs free space to rebuild data after a disk fails.
- **Keep the storage network separate** from user traffic, and make it redundant.
- **Do not promise more memory than exists** unless you have measured what the machines use.

Partitions, LVM, RAID and file systems on a single server are covered in the
[Linux storage](/linux/09-storage/) notes.
