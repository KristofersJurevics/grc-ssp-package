# Access Control Policy

| Field | Value |
|---|---|
| Policy ID | POL-001 |
| Version | 1.0 |
| Effective date | 2026-12-07 |
| Policy owner | System Owner |
| Applies to | AIZT-LAB-01 |
| Implements | AC-1 |
| Review cadence | Annually, and after any change to identities, RBAC scopes or the deploy workflow |

## 1. Purpose

This policy sets the rules for creating identities, granting access and authenticating users and
services in AIZT-LAB-01, so that each identity can perform only the functions its role requires.

## 2. Scope

All human and non-person identities that can act on resources inside the authorization boundary:
Entra ID user accounts, the pipeline service principal, managed and Azure Arc identities, and local
accounts on zt-app-01.

## 3. Roles and responsibilities

| Role | Responsibility under this policy |
|---|---|
| System Owner | Approves this policy, approves any role assignment above Key Vault Secrets User, performs the quarterly access review |
| ISSO | Reviews role-assignment changes from logs, maintains access-review records |
| System Administrator | Implements identities and role assignments in Bicep and scripts only |
| Change Approver | Approves deployments that change role assignments |

## 4. Requirements

| # | Requirement | Control |
|---|---|---|
| 4.1 | Each workload shall have its own identity. Identities shall not be shared between workloads, administrators and the pipeline. | AC-2, IA-4 |
| 4.2 | Identities and role assignments shall be created and removed through the Bicep baseline or the documented scripts, not through the portal. | AC-2 |
| 4.3 | Access to Key Vault shall be authorized with Azure RBAC. Vault access policies shall not be used. | AC-3 |
| 4.4 | Workload identities shall be granted the narrowest available scope. For secrets this is the individual secret, not the vault. | AC-6 |
| 4.5 | Workload identities shall hold no role that permits listing, writing or deleting secrets, managing resources, assigning roles or reading the directory. | AC-6(10) |
| 4.6 | Administrative access to secrets shall use a vault-scoped role. Standing subscription Owner shall be limited to a separate account used only for subscription administration. | AC-6(1) |
| 4.7 | The pipeline identity may assign roles only where an ABAC condition restricts the assignable role definitions. | AC-6(1) |
| 4.8 | Role assignment creation and deletion shall be logged and shall raise an alert. | AC-6(9) |
| 4.9 | Human users shall authenticate to Azure with multi-factor authentication. | IA-2 |
| 4.10 | Non-person identities shall authenticate with platform-issued tokens (managed identity, Azure Arc, OIDC federation). Client secrets and certificates for service principals are prohibited. | IA-5, IA-9 |
| 4.11 | Secrets and authenticators shall not be stored in source code, parameter files, pipeline variables or logs. Secret values shall be generated inside the deployment. | IA-5(7) |
| 4.12 | Secrets in Key Vault shall have an expiration date no more than 90 days after creation. | IA-5 |
| 4.13 | Remote login to servers shall use SSH keys only. Repeated failed attempts shall block the source address. | AC-7 |

## 5. Access review

The System Owner shall review all role assignments at subscription, resource-group, vault and
secret scope every quarter and after any incident. The review uses the role-assignment exports
produced by `scripts/04-evidence.sh` (EVD-004, EVD-010) and the output of `queries/rbac-changes.kql`
for the period. Each assignment is confirmed or removed; the result is recorded with the date and the
evidence file hashes.

## 6. Exceptions

Exceptions require written approval by the System Owner, a compensating control, and a POA&M entry
with a review date. Current exceptions: standing Owner for the administrator account (POAM-005),
passwordless sudo for ztadmin (POAM-007).

## 7. Enforcement and verification

Compliance is verified by `scripts/02-verify.sh` checks C1 and C2, the design tests on the compiled
template, and the quarterly access review. A failed check is treated as a finding and recorded in the
POA&M.
