# Audit and Accountability Policy

| Field | Value |
|---|---|
| Policy ID | POL-002 |
| Version | 1.0 |
| Effective date | 2026-12-07 |
| Policy owner | System Owner |
| Applies to | AIZT-LAB-01 |
| Implements | AU-1 |
| Review cadence | Annually, and after any change to logging configuration or detection queries |

## 1. Purpose

This policy defines which events AIZT-LAB-01 records, how long records are kept, how they are
protected and how often they are reviewed, so that every access to the protected secret and every
change to permissions can be attributed and investigated.

## 2. Scope

Key Vault data-plane logs, the subscription Activity Log, the Log Analytics workspace, activity-log
alerts, and host audit logs on zt-app-01.

## 3. Roles and responsibilities

| Role | Responsibility under this policy |
|---|---|
| System Owner | Approves this policy and the retention period |
| ISSO | Performs log review, maintains detection queries, records review results |
| System Administrator | Deploys and maintains diagnostic settings and host audit rules as code |
| Incident Response Lead | Starts the incident response plan when a review or alert indicates an incident |

## 4. Requirements

| # | Requirement | Control |
|---|---|---|
| 4.1 | The following events shall be logged: every Key Vault data-plane operation (AuditEvent); Activity Log categories Administrative, Security, Policy and Alert; on servers, sudoers and identity-file changes and denied access to identity token material. | AU-2 |
| 4.2 | Logging shall be configured by the Bicep baseline and host configuration (cloud-init), not manually. | AU-12 |
| 4.3 | Each record shall identify the caller (object ID or user), the source address, the operation, the target and the result. | AU-2 |
| 4.4 | Use of privileged functions (role assignment write and delete) shall be logged and alerted. | AC-6(9) |
| 4.5 | Audit records shall be stored in a workspace on which no workload identity holds any role. | AU-9 |
| 4.6 | Deletion of a diagnostic setting, and write or delete of the vault, shall raise an alert. | AU-9, SI-4 |
| 4.7 | Workspace records shall be retained for at least 30 days. Evidence extracts shall be kept in the lab repository with SHA-256 hashes for the life of the system. | AU-11 |
| 4.8 | The ISSO shall run the detection queries in `queries/` weekly and after every alert, and shall record the date, the queries run and any follow-up. | AU-6 |
| 4.9 | Alerts shall be delivered to the security operations mailbox and acknowledged within one business day. | SI-4 |
| 4.10 | Evidence published outside the system shall be redacted of subscription, tenant and object identifiers, IP addresses and email addresses. | AU-9 |

## 5. Review procedure

| Query | Looks for | Expected in normal operation |
|---|---|---|
| `kv-secret-reads-by-identity.kql` | Who read which secret, from where | Only the workload identities reading `app-db-password` |
| `kv-denied-access.kql` | 401 and 403 on the vault | None outside test windows |
| `kv-access-from-unexpected-network.kql` | Secret read from an IP new for that identity | None after the 7-day baseline |
| `rbac-changes.kql` | Role assignment writes and deletes | Only during approved deployments |
| `logging-and-vault-tampering.kql` | Diagnostic-setting and vault writes and deletes | Only during approved deployments |
| `policy-noncompliance.kql` | Policy evaluation events | Known accepted findings only |

A result that does not match the expected column is investigated; if it cannot be explained by an
approved change, the incident response plan is started.

## 6. Exceptions

Exceptions require System Owner approval and a POA&M entry.

## 7. Verification

`scripts/02-verify.sh` check C5, the design test on the vault diagnostic setting, and the evidence
run in `scripts/04-evidence.sh`.
