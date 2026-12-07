# Configuration Management Policy

| Field | Value |
|---|---|
| Policy ID | POL-003 |
| Version | 1.0 |
| Effective date | 2026-12-07 |
| Policy owner | System Owner |
| Applies to | AIZT-LAB-01 |
| Implements | CM-1 |
| Review cadence | Annually, and after any change to the deployment pipeline |

## 1. Purpose

This policy keeps AIZT-LAB-01 in a known, reviewed configuration and makes every change visible,
approved and reversible.

## 2. Scope

Bicep templates and parameters, deployment scripts, GitHub workflows and repository settings,
Azure Policy assignments, and the host configuration of zt-app-01.

## 3. Roles and responsibilities

| Role | Responsibility under this policy |
|---|---|
| System Owner | Approves this policy and the baseline; accepts deviations |
| Change Approver | Reviews the what-if output and approves each pipeline deployment |
| System Administrator | Makes changes through code and pull requests |
| ISSO | Reviews policy compliance and scan results; records deviations in the POA&M |

## 4. Requirements

| # | Requirement | Control |
|---|---|---|
| 4.1 | The baseline configuration is `infra/main.bicep`, `infra/activity-log.bicep` and `local-lab/cloud-init/user-data.yaml` at a named git commit. Resources not described there are not part of the baseline. | CM-2 |
| 4.2 | Every change shall be made in the repository and merged by pull request. CI shall build and lint the templates, run the tests and run Checkov and Gitleaks before merge. | CM-3, SA-11, RA-5 |
| 4.3 | Deployments through the pipeline shall run only by manual dispatch, shall show a what-if preview, and shall wait for approval by the Change Approver on the `lab` environment. | CM-3 |
| 4.4 | Pull-request workflows shall have read-only repository permissions and no cloud credentials. | CM-3 |
| 4.5 | The following settings are mandatory and shall be audited by Azure Policy: RBAC permission model, deletion protection, soft delete, secret expiration, secret content type, Key Vault resource logs, Key Vault firewall. | CM-6, CA-7 |
| 4.6 | Unused functions shall be disabled: Key Vault template, deployment and disk-encryption integrations; public IP addresses; inbound network access other than documented ports; remote management features of the Arc agent (monitor mode). | CM-7 |
| 4.7 | Third-party actions and Python dependencies shall be kept current through Dependabot, and OS images shall be verified by checksum and signature before use. | SR-3 |
| 4.8 | Policy compliance and Defender recommendations shall be reviewed monthly; each non-compliant result shall be either fixed or recorded in the POA&M. | CA-7, RA-5 |
| 4.9 | Each IaC scanner skip shall carry a written justification that names the residual risk it accepts. | RA-5 |

## 5. Emergency changes

A change made outside the pipeline (for example, during an incident) shall be recorded in the
Activity Log, written back into the Bicep baseline within five working days, and reviewed by the
System Owner. Until then the drift is a POA&M item.

## 6. Exceptions

Exceptions require System Owner approval and a POA&M entry. Current exception: the System
Administrator can deploy directly with `scripts/01-deploy.sh`, which bypasses the approval gate
(the change is still recorded in the Activity Log).

## 7. Verification

CI results, `scripts/03-policy.sh report` (EVD-008, EVD-012), and the what-if output recorded for each
pipeline run (EVD-010).
