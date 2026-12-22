---
title: Security
description: How to reduce risk in infrastructure through hardening, identity, secrets, detection and clear controls.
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

## Principles that apply everywhere

- **Least privilege:** give each person and program only the access it needs.
- **Defence in depth:** assume any single control can fail.
- **Secure by default:** make the safe option the one people get without effort.
- **Short-lived credentials:** a leaked credential should expire before it is useful.
- **Evidence over assumption:** test that a control works, and keep the proof.

:::caution
Practise only on systems you own or have written permission to test.
:::
