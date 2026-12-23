---
title: Security
description: How to reduce risk in infrastructure, applications and cloud accounts, and how to test that the controls work.
sidebar:
  label: Overview
  order: 0
---

Security work answers four questions: what are we protecting, who could harm it,
what stops them, and how would we know if it failed?

## Topics

| Topic | What it covers | Common tools and standards |
| --- | --- | --- |
| Threat modelling | Assets, trust boundaries, attack paths | STRIDE, MITRE ATT&CK |
| System hardening | Secure defaults, patching, reduced attack surface | CIS Benchmarks, OpenSCAP, Lynis |
| Identity and access | Authentication, least privilege, single sign-on | OIDC, SAML, MFA, RBAC |
| Network security | Segmentation, firewalls, VPNs, zero trust | `nftables`, WireGuard, IPsec |
| Cryptography in use | Hashing, encryption, certificates, key rotation | TLS, PKI, OpenSSL |
| Secrets | Storage, short-lived credentials, rotation | HashiCorp Vault, SOPS |
| Vulnerability management | Scanning, prioritising, fixing | CVE, CVSS, Trivy |
| Detection | Audit logs, host monitoring, alert quality | auditd, Wazuh, Falco |
| Incident response | Contain, investigate, recover, learn | Runbooks, incident reviews |
| Compliance | Turning controls into evidence | ISO 27001, SOC 2 |

## Application security

Most services are reached through the application, not through the operating
system. The OWASP Top 10 is the best-known list of the most serious risks in web
applications. This is the 2025 edition:

| Risk | In plain words | First defence |
| --- | --- | --- |
| A01 Broken Access Control | A user opens data or functions that are not theirs | Check permissions on the server for every request |
| A02 Security Misconfiguration | Default passwords, open admin pages, detailed error pages | Hardened templates, automatic checks |
| A03 Software Supply Chain Failures | A library, tool or build step is outdated or malicious | Lock files, dependency scans, signed artifacts |
| A04 Cryptographic Failures | Sensitive data without encryption, or with a weak method | TLS everywhere, slow password hashes, managed keys |
| A05 Injection | Input is executed as a command, SQL or script | Parameterised queries, output encoding |
| A06 Insecure Design | The idea itself is unsafe, even if the code is correct | Threat modelling before building |
| A07 Authentication Failures | Weak logins, stolen sessions, endless password guesses | MFA, rate limits, a proven login system |
| A08 Software or Data Integrity Failures | Code or data is trusted without checking its origin | Signatures, protected pipelines |
| A09 Security Logging and Alerting Failures | An attack happens, and nobody notices | Log security events, alert on them, test the alerts |
| A10 Mishandling of Exceptional Conditions | An error leaves the system in an unsafe state | Refuse access when something fails, handle every error |

| Topic | What it covers | Common tools |
| --- | --- | --- |
| Code scanning (SAST) | Finding unsafe patterns in source code | Semgrep, CodeQL, SonarQube |
| Dependency scanning (SCA) | Known vulnerabilities in libraries | Trivy, Dependabot, OSV-Scanner |
| Testing a running app (DAST) | Requests that an attacker would try | OWASP ZAP |
| API security | Object-level permissions, tokens, rate limits | OAuth 2.0, OIDC, API gateways |
| Web protection | Filtering requests, browser security headers | ModSecurity with the OWASP Core Rule Set, CSP |

## Cloud security

In the cloud, the provider protects the buildings, hardware and base services.
You protect your accounts, settings, data and code. This split is called the
**shared responsibility model**, and most trouble comes from the customer's half.

| Topic | What it covers | AWS, Azure and Google Cloud examples |
| --- | --- | --- |
| Identity | Roles instead of long-lived keys, unused permissions, protection of the root account | IAM Access Analyzer, Entra Privileged Identity Management, IAM Recommender |
| Guardrails | Rules that no account can break | Service control policies, Azure Policy, organization policies |
| Exposure | Public storage, open ports, public snapshots | S3 Block Public Access, network security groups, VPC Service Controls |
| Posture management (CSPM) | Continuous checks of the settings | Security Hub, Defender for Cloud, Security Command Center |
| Threat detection | Unusual logins and API calls | GuardDuty, Microsoft Sentinel, Event Threat Detection |
| Audit trail | Who did what, stored where an attacker cannot delete it | CloudTrail, activity log, Cloud Audit Logs |
| Containers and Kubernetes | Workload identity, admission rules, image scanning | EKS, AKS and GKE security features |
| Metadata service | Stopping an application flaw from exposing cloud credentials | IMDSv2 on AWS |

Open source tools such as Prowler and Checkov test cloud accounts and
infrastructure code against known rules.

## Penetration testing basics

A penetration test is an agreed attack on your own system, to find weaknesses
before somebody else does. For an infrastructure engineer, the main benefit is
learning how an attacker sees the system.

| Phase | Question | Common tools |
| --- | --- | --- |
| Scope and permission | What may be tested, when, and who is informed? | Written agreement |
| Reconnaissance | What is visible from outside? | DNS, certificate logs, Amass |
| Scanning | Which services and versions answer? | Nmap, Nuclei |
| Testing weaknesses | Can a weakness really be used? | Burp Suite, OWASP ZAP, Metasploit |
| After access | How far could an attacker go from here? | Permission and network reviews |
| Report | What is the risk, and what fixes it? | Findings with evidence and priority |
| Retest | Is it really fixed? | The same test again |

Good places to learn are systems built for practice, such as OWASP Juice Shop on
your own machine. The [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
describes the tests step by step.

## Principles that apply everywhere

- **Least privilege:** give each person and program only the access it needs.
- **Defence in depth:** assume any single control can fail.
- **Secure by default:** make the safe option the one people get without effort.
- **Short-lived credentials:** a leaked credential should expire before it is useful.
- **Evidence over assumption:** test that a control works, and keep the proof.

:::caution
Practise only on systems you own or have written permission to test. Scanning a
system without permission is illegal in many countries.
:::

## Sources

- [OWASP Top 10:2025](https://owasp.org/Top10/2025/)
