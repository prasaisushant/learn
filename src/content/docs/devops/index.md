---
title: DevOps
description: CI/CD, infrastructure as code, GitOps, supply chain security and platform engineering.
sidebar:
  label: Overview
  order: 0
---

DevOps practices aim to make changes small, automatic and easy to reverse. The
tools differ, but the path from commit to production is much the same.

```mermaid
flowchart LR
  commit[Commit] --> build[Build and test]
  build --> scan[Scan]
  scan --> sign[Sign and store image]
  sign --> deploy[Deploy]
  deploy --> watch[Monitor]
  watch -.->|roll back| deploy
```

## CI/CD tools compared

| Topic | GitHub Actions | GitLab CI/CD | Jenkins |
| --- | --- | --- | --- |
| Pipeline definition | Workflow files in `.github/workflows/` | `.gitlab-ci.yml` | `Jenkinsfile`, declarative or scripted |
| Structure | Workflows, jobs, steps | Stages, jobs, `needs` | Stages, steps, parallel stages |
| Where jobs run | GitHub-hosted and self-hosted runners | GitLab-hosted and self-managed runners | Controller and agents |
| Reuse | Reusable workflows, composite actions | `include`, `extends`, CI/CD components | Shared libraries |
| Speed | Caches, artifacts, matrix builds | Caches, artifacts, `parallel:matrix` | Stash, archived artifacts, `matrix` |
| Secrets and cloud login | Secrets, environments, OIDC | CI/CD variables, ID tokens | Credentials store, plugins |
| Release control | Environments, required reviewers | Environments, protected branches, manual jobs | `input` step, role permissions |
| Upkeep | Runner security, pinning actions to a commit | Runner registration and scaling | Upgrades, plugins, backup, configuration as code |

## Topics and tools

| Area | Tools | What it covers |
| --- | --- | --- |
| Infrastructure as code | Terraform, OpenTofu, Ansible | State, locking, modules, drift, import; roles, inventory, idempotence |
| Images and packaging | Docker BuildKit, Helm, Kustomize | Multi-stage builds, layer caching, chart templates, overlays |
| GitOps | Argo CD, Flux | Sync, drift correction, promotion between environments |
| Progressive delivery | Argo Rollouts | Blue-green, canary, automatic rollback |
| Code and image scanning | Trivy, SonarQube, Gitleaks | Vulnerabilities, code quality, leaked secrets |
| Policy as code | OPA with Conftest, Kyverno | Checks in the pipeline and at cluster admission |
| Supply chain | Cosign, Syft, SLSA | Image signing, software bills of materials, build provenance |
| Secrets | HashiCorp Vault, External Secrets Operator, SOPS | Short-lived credentials, rotation, secrets in Git |
| Artifact storage | Harbor, Nexus Repository | Registries, retention, proxy caches |

Git, scripting and the languages themselves have their own section:
[Programming and Git](/programming/).

## Platform engineering

When every team builds its own pipelines and clusters, they all solve the same
problems again. A platform team offers these things as a product that other teams
can use without asking.

| Topic | What it covers | Common tools |
| --- | --- | --- |
| Developer portal | One place for services, owners and documentation | Backstage |
| Golden paths | Ready templates that are the easiest and the safest way | Software templates, shared pipelines |
| Self-service infrastructure | Teams order a database or an environment themselves | Crossplane, Terraform modules |
| Shared clusters | Isolation, quotas and fair use between teams | Namespaces, vCluster, Kyverno |
| Preview environments | A temporary copy for each change | Argo CD ApplicationSets |
| Measuring success | Speed and stability of delivery, satisfaction of the teams | DORA metrics, surveys |

Start small: one path that solves one common problem well. A platform that nobody
asked for is only one more system to maintain.
