---
title: Cloud
description: AWS, Azure and Google Cloud services compared area by area.
sidebar:
  label: Overview
  order: 0
---

The three large providers solve the same problems with different names and
defaults. Learn one well, then use this table to find your way around the others.

## Services compared

The services in a row do similar jobs, but they are not exact equivalents.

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

## Topics

| Topic | What it covers |
| --- | --- |
| Identity | Roles, policy evaluation, federation, temporary credentials |
| Networking | Address planning, public and private subnets, private connectivity |
| Compute and containers | Virtual machines, autoscaling, managed Kubernetes, serverless |
| Storage and databases | Object, block and file storage, backups, managed databases |
| Multi-account design | Account structure, guardrails, central logging, shared networks |
| Reliability | Zones and regions, failover, recovery time and recovery point targets |
| Cost | Pricing models, data transfer, tagging, budgets, right-sizing |
