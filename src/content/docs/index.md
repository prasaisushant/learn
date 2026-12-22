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
| 13 | 15 - 21 Mar | Capstone | Terraform, GitHub Actions and Argo CD take an empty AWS account to a running app |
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
| Delivery | Terraform state, pipelines in GitHub Actions, GitLab CI/CD and Jenkins | GitOps, policy as code, image signing | Take an empty account to a running app |
| Cloud | IAM, VPC and storage on AWS | Multi-account design, Azure admin depth, Google Cloud | Defend a design for 30 minutes |
| Observability | Metrics, logs, alerts | SLOs, tracing, postmortems | Run a game day |
| Security | Hardening, secrets | Threat modelling, ISO 27001 controls | Map CIS hardening work to controls |
| System design | Caching, queues, replication | Consensus, capacity planning | Whiteboard a design in 45 minutes |

## Cloud and delivery in detail

These modules come after week 14, one at a time. The 14-week plan does not
change, except that the week 13 capstone uses AWS and GitHub Actions.

### Cloud

AWS comes first and in the most depth. Azure and Google Cloud are then learned
by comparing each area with its AWS equivalent.

| Area | AWS | Azure | Google Cloud |
| --- | --- | --- | --- |
| Accounts and guardrails | Organizations, service control policies | Management groups, subscriptions, Azure Policy | Organization, folders, projects, organization policies |
| Identity | IAM roles and policies, IAM Identity Center, STS | Entra ID, Azure RBAC, managed identities | Cloud IAM, service accounts, Workload Identity Federation |
| Networking | VPC, security groups, Transit Gateway, PrivateLink, Route 53 | Virtual Network, network security groups, virtual network peering, Private Link, Azure DNS | VPC, firewall rules, Shared VPC, Private Service Connect, Cloud DNS |
| Load balancing | ALB, NLB | Load Balancer, Application Gateway | Cloud Load Balancing |
| Compute | EC2, Auto Scaling groups | Virtual Machines, scale sets | Compute Engine, managed instance groups |
| Containers | EKS, ECS, ECR | AKS, Container Apps, Container Registry | GKE, Cloud Run, Artifact Registry |
| Serverless functions | Lambda | Azure Functions | Cloud Run functions |
| Storage | S3, EBS, EFS | Blob Storage, managed disks, Azure Files | Cloud Storage, Persistent Disk, Filestore |
| Databases | RDS, Aurora, DynamoDB | Azure SQL, Cosmos DB | Cloud SQL, Spanner, Firestore |
| Keys and secrets | KMS, Secrets Manager | Key Vault | Cloud KMS, Secret Manager |
| Monitoring and audit | CloudWatch, CloudTrail | Azure Monitor, activity log | Cloud Monitoring, Cloud Logging, Cloud Audit Logs |
| Native infrastructure as code | CloudFormation, CDK | Bicep | Infrastructure Manager |

Order:

1. AWS core: identity, networking, compute, storage.
2. AWS advanced: multi-account design, private connectivity, recovery, cost.
3. Azure at administrator depth, compared with AWS.
4. Google Cloud, compared with AWS.
5. Design review: defend one workload on all three for 30 minutes.

### CI/CD

GitHub Actions comes first, in the capstone. The same pipeline is then rebuilt
in GitLab CI/CD and Jenkins, so the differences are clear.

| Topic | GitHub Actions | GitLab CI/CD | Jenkins |
| --- | --- | --- | --- |
| Pipeline definition | Workflow files in `.github/workflows/` | `.gitlab-ci.yml` | `Jenkinsfile`, declarative and scripted |
| Structure | Workflows, jobs, steps | Stages, jobs, `needs` | Stages, steps, parallel stages |
| Where jobs run | GitHub-hosted and self-hosted runners | GitLab-hosted and self-managed runners, executors | Controller and agents, Kubernetes agents |
| Reuse | Reusable workflows, composite actions | `include`, `extends`, CI/CD components | Shared libraries |
| Speed | Caches, artifacts, matrix builds | Caches, artifacts, `parallel:matrix` | Stash, archived artifacts, `matrix` |
| Secrets and cloud login | Secrets, environments, OIDC | CI/CD variables, ID tokens | Credentials store, plugins |
| Release control | Environments, required reviewers | Environments, protected branches, manual jobs | `input` step, role permissions |
| Running it | Runner security, pinning actions to a commit | Runner registration, runner scaling | Upgrades, plugin management, backup, configuration as code |

### Other delivery tools

| Area | Tools | What to learn |
| --- | --- | --- |
| Infrastructure as code | Terraform, OpenTofu, Ansible | State, locking, modules, drift, import, tests; roles, inventory, idempotence |
| Images and packaging | Docker BuildKit, Helm, Kustomize | Multi-stage builds, layer caching, chart templates, overlays |
| GitOps | Argo CD, Flux | Sync, drift correction, app of apps, promotion between environments |
| Progressive delivery | Argo Rollouts | Blue-green, canary, automatic rollback |
| Code and image scanning | Trivy, SonarQube, Gitleaks | Vulnerabilities, code quality, leaked secrets, when to fail a build |
| Policy as code | OPA with Conftest, Kyverno | Checks in the pipeline and at cluster admission |
| Supply chain | Cosign, Syft, SLSA | Image signing, software bills of materials, build provenance |
| Secrets | HashiCorp Vault, External Secrets Operator, SOPS | Short-lived credentials, rotation, secrets in Git |
| Artifact storage | Harbor, Nexus Repository | Registries, retention, proxy caches |

Proof: the same app is built, scanned, signed and deployed by all three CI/CD
tools, and I can explain when I would choose each one.

## Progress tracker

One row per lesson, added when the lesson starts. The quiz score is always the
first attempt. The break-fix time is written as time taken / time limit.

| Module | Lesson | Lab done | Quiz score | Break-fix time | Notes reviewed | Next recall date |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |
