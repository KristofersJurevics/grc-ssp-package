# System Security Plan: Azure IAM Zero Trust Lab

| Field | Value |
|---|---|
| System name | Azure IAM Zero Trust Lab |
| Short name | AIZTL |
| System identifier | AIZT-LAB-01 |
| Document version | 1.0.0 |
| Date | 2026-12-07 |
| Structure | NIST SP 800-18 Rev 1, with FedRAMP-style origination and control summary tables |
| Control baseline | NIST SP 800-53 Rev 5, Moderate (tailored to the controls listed in section 13) |
| Machine-readable version | [`oscal/ssp.json`](../oscal/ssp.json) (OSCAL 1.1.2, generated) |
| Operational status | Operational as a lab. Not authorized. |
| Authorization | None. No Authorizing Official has been appointed and no ATO has been issued. |

> Subject system source: <https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab>, commit
> `4228b2e024690c520c5f317aac56666e8805a142`. All file paths in this plan that are not inside this
> package refer to that repository at that commit. Evidence was captured on 2026-10-28.

---

## 1. Purpose and scope of this plan

This plan describes the security controls implemented for AIZT-LAB-01 and how each one can be
verified. Statements describe the system as deployed and evidenced on 2026-10-28. Anything defined
in code but not deployed at that date is marked **Planned**. Anything provided by Microsoft or
GitHub is marked **Inherited** or **Shared** and is described, not attested.

## 2. Document control

| Version | Date | Change | Approved by |
|---|---|---|---|
| 1.0.0 | 2026-12-07 | Initial plan derived from lab commit 4228b2e | Not approved (no Authorizing Official) |

Review triggers: any change to `infra/`, `.github/workflows/`, `local-lab/` or `controls/control-mapping.csv`
in the lab repository; any new finding; and at least every 12 months.

## 3. System categorization (FIPS 199)

### 3.1 Information types (NIST SP 800-60 Vol. 2 Rev 1)

| Information type | SP 800-60 ID | C (provisional → selected) | I | A |
|---|---|---|---|---|
| Information Security (authenticators, RBAC configuration, federated credential) | C.3.5.5 | Low → **Moderate** | Moderate | Low |
| System and Network Monitoring (AuditEvent, Activity Log, auditd, alerts) | C.3.5.8 | Moderate | Moderate | Low |
| Lifecycle/Change Management (Bicep, scripts, workflows, run logs) | C.3.5.2 | Low | Moderate | Low |

**Adjustment.** Confidentiality of the Information Security type is raised from Low to Moderate.
The protected secret `app-db-password` is an authenticator for a downstream data store; disclosure
would let an attacker act as the application against that store. SP 800-60 Vol. 1 lists
authentication information as a special factor that can raise confidentiality impact.

**Not raised to High.** All data in the system is synthetic and the secret value is a generated GUID.
Loss of confidentiality or integrity would have a serious, not severe or catastrophic, effect on the
notional mission. If the downstream store held ePHI for a large population, the System Owner should
reassess confidentiality at High.

**Availability Low.** The workload is a single lab application. Loss of the vault or the server stops
that application only; the Activity Log is kept by the platform for 90 days independent of the lab.

### 3.2 Result

| Security objective | Impact |
|---|---|
| Confidentiality | Moderate |
| Integrity | Moderate |
| Availability | Low |
| **Overall (high-water mark)** | **Moderate** |

## 4. System description

### 4.1 Purpose

The system demonstrates that an application can obtain one secret without any stored credential,
that its identity can read only that secret, that the secret is reachable only from allowed network
locations, and that reads, denials and permission changes are logged and alerted.

### 4.2 Environment

| Element | Value |
|---|---|
| Cloud | Microsoft Azure commercial, Pay-As-You-Go subscription, region eastus |
| Resource group | `rg-sc500-iam-zt-lab` |
| Instance suffix at evidence date | `zt1028182` (vault `sc500kvzt1028182`) |
| On-premises | VirtualBox VM `zt-app-01` on the administrator workstation, host-only network 192.168.56.0/24 |
| Identity provider | Microsoft Entra ID, security defaults, no Conditional Access |
| Source and CI/CD | Public GitHub repository, GitHub Actions |
| Cost control | $5 budget alert (`scripts/00-prereqs.sh`) |

### 4.3 System type

Hybrid. Azure PaaS services (Key Vault, Log Analytics, Azure Monitor, Azure Policy) plus one
on-premises Linux server connected through Azure Arc.

## 5. Authorization boundary

Inside the boundary:

- Resource group `rg-sc500-iam-zt-lab`: managed identity `sc500-mi-<suffix>`, Key Vault `sc500kv<suffix>`
  and its secrets `app-db-password` and `unrelated-team-secret`, workspace `sc500-law-<suffix>`,
  diagnostic setting `kv-audit-to-law`, action group `sc500-ag-<suffix>`, five alerts `sc500-alert-*`,
  the Arc machine resource `zt-app-01`, RBAC role assignments at secret, vault and resource-group scope,
  Azure Policy assignments `zt-*`.
- Subscription diagnostic setting `sc500-activity-to-law`.
- Server `zt-app-01` (Ubuntu 24.04), its Arc agent, and the `zt-app` service.
- The `deploy-lab` workflow, GitHub environment `lab`, Entra application `gh-oidc-azure-iam-zero-trust-lab`
  and its federated credential `github-lab-environment`. The `ci` workflow.

Outside the boundary (external services, controls inherited): Microsoft Entra ID, the Azure platform
(ARM, Key Vault service, Azure Monitor, Azure Arc service, Defender for Cloud), GitHub (hosting,
hosted runners, OIDC issuer), the administrator workstation that hosts VirtualBox, and the home
network and NAT router.

Planned (defined in `infra/main.bicep` behind `deployWorkload`, not deployed on 2026-10-28): VNet
`sc500-vnet-<suffix>`, NSG `sc500-nsg-<suffix>`, VM `sc500-vm-<suffix>`.

```mermaid
flowchart TB
  subgraph EXT["External services (inherited controls)"]
    ENTRA[(Microsoft Entra ID<br/>security defaults MFA)]
    GHP[GitHub platform<br/>hosted runners, OIDC issuer]
    AZP[Azure platform<br/>ARM, Activity Log, Defender CSPM]
  end

  subgraph AB["Authorization boundary: AIZT-LAB-01"]
    direction TB
    subgraph ONP["On-premises: workstation host-only network 192.168.56.0/24"]
      SRV["zt-app-01 Ubuntu 24.04<br/>ufw, fail2ban, auditd<br/>Arc agent (monitor mode)"]
      APP["zt-app (user ztapp, systemd sandbox)<br/>TCP 8080"]
      HIMDS["HIMDS localhost:40342"]
      SRV --- APP
      APP -- "DF-01 token (challenge-response)" --> HIMDS
    end
    subgraph RG["Azure resource group rg-sc500-iam-zt-lab"]
      KV["Key Vault sc500kv&lt;suffix&gt;<br/>RBAC, purge protection<br/>firewall Deny + IP rule"]
      S1["app-db-password"]
      S2["unrelated-team-secret (decoy)"]
      MI["sc500-mi-&lt;suffix&gt;"]
      LAW["sc500-law-&lt;suffix&gt; 30 days"]
      ALR["sc500-alert-* (5)<br/>action group email"]
      POL["Policy zt-* (audit)"]
      KV --- S1
      KV --- S2
      PLANNED["Planned: VNet, NSG, probe VM"]
    end
    DS["Subscription diag setting<br/>sc500-activity-to-law"]
    PIPE["deploy-lab workflow<br/>environment lab, OIDC"]
  end

  ADMIN([System Administrator<br/>workstation])

  HIMDS -- "DF-02 HTTPS 443 via NAT" --> ENTRA
  APP -- "DF-03 SecretGet HTTPS 443<br/>Secrets User on one secret" --> S1
  APP -. "403 ForbiddenByRbac" .-> S2
  ADMIN -- "DF-04 sign-in + MFA" --> ENTRA
  ADMIN -- "DF-05 deploy (ARM)" --> AZP
  ADMIN -- "DF-06 data plane, allow-listed IP" --> KV
  ADMIN -- "DF-07 SSH 22 / HTTP 8080 host-only" --> SRV
  PIPE -- "DF-08 OIDC token exchange" --> ENTRA
  PIPE -- "DF-09 what-if / deploy" --> AZP
  KV -- "DF-10 AuditEvent" --> LAW
  AZP -- "DF-11 Activity Log" --> DS --> LAW
  AZP -- "DF-12 alert" --> ALR
  POL -. "evaluates" .-> KV
  MI -. "Secrets User on one secret" .-> S1
  GHP --- PIPE
```

## 6. Data flows

| ID | From → To | Data | Protocol / port | Protection |
|---|---|---|---|---|
| DF-01 | zt-app → HIMDS (localhost) | Token request, 401 challenge, token | HTTP, TCP 40342, loopback only | Challenge key file readable by root and group himds only |
| DF-02 | Arc agent → Entra ID / Arc service | Machine identity token issuance | HTTPS, TCP 443, via NAT | TLS 1.2+ (inherited) |
| DF-03 | zt-app → Key Vault | `SecretGet app-db-password` | HTTPS, TCP 443 | TLS; vault firewall IP rule; RBAC on one secret; AuditEvent |
| DF-04 | Administrator → Entra ID | Sign-in | HTTPS 443 | MFA by security defaults |
| DF-05 | Administrator → ARM | Deployments, role queries | HTTPS 443 | RBAC; Activity Log |
| DF-06 | Administrator → Key Vault | Secret metadata and management | HTTPS 443 | Firewall IP rule; Secrets Officer on one vault; AuditEvent |
| DF-07 | Administrator workstation → zt-app-01 | SSH administration; `/secret-check` (length and hash only) | SSH TCP 22; HTTP TCP 8080; host-only network | Key-only SSH, fail2ban, ufw; HTTP is unencrypted (POAM-013) |
| DF-08 | GitHub runner → Entra ID | OIDC token exchange | HTTPS 443 | Federated credential bound to repo and environment `lab` |
| DF-09 | GitHub runner → ARM | what-if, deployment | HTTPS 443 | Required reviewer; Contributor + ABAC-limited RBAC Administrator on one RG |
| DF-10 | Key Vault → Log Analytics | AuditEvent | Azure internal | Diagnostic setting `kv-audit-to-law` |
| DF-11 | Activity Log → Log Analytics | Administrative, Security, Policy, Alert | Azure internal | Diagnostic setting `sc500-activity-to-law` |
| DF-12 | Azure Monitor → security mailbox | Alert email | SMTP (provider) | Provider service; no secret content in alerts |

## 7. Interconnections and external services

There are no system-to-system interconnections with other organizations' systems requiring an ISA.
The system depends on the following external services:

| Service | Provider | Purpose | Connection | Agreement |
|---|---|---|---|---|
| Microsoft Entra ID | Microsoft | Identity for administrator, pipeline, managed identities | HTTPS 443 | Microsoft Online Subscription terms |
| Azure (ARM, Key Vault, Monitor, Arc, Policy, Defender CSPM) | Microsoft | Hosting of in-boundary resources | HTTPS 443 | As above |
| GitHub | GitHub | Repository, Actions, OIDC token issuer | HTTPS 443 | GitHub Terms of Service |
| Canonical Ubuntu archive | Canonical | OS image and security updates for zt-app-01 | HTTPS / HTTP via NAT | Public service |

Vendor assessment approach: [`vendor/third-party-risk-questionnaire.md`](../vendor/third-party-risk-questionnaire.md).

## 8. Ports, protocols and services

| Port | Protocol | Service | Direction | Used by | Notes |
|---|---|---|---|---|---|
| 443 | TCP / HTTPS | Key Vault data plane (`*.vault.azure.net`) | Outbound from zt-app-01 and administrator | DF-03, DF-06 | Vault firewall default Deny, IP rule |
| 443 | TCP / HTTPS | Entra ID, ARM, Azure Arc endpoints | Outbound | DF-02, DF-04, DF-05, DF-08, DF-09 | TLS enforced by provider |
| 40342 | TCP / HTTP | Azure Arc HIMDS | Loopback only on zt-app-01 | DF-01 | Not reachable off-host |
| 22 | TCP / SSH | sshd on zt-app-01 | Inbound from host-only network only | DF-07 | Key-only, MaxAuthTries 3, fail2ban |
| 8080 | TCP / HTTP | zt-app `/secret-check` | Inbound from host-only network only | DF-07 | Returns length and SHA-256 prefix, never the value |
| 80, 443 | TCP | Ubuntu archive (unattended-upgrades) | Outbound via NAT | zt-app-01 | Egress not filtered (RISK-08) |
| 443 | TCP | AzureKeyVault, Storage service tags | Outbound from probe VM | Planned | NSG; Internet egress denied |
| 80 | TCP / HTTP | IMDS 169.254.169.254 | Link-local on probe VM | Planned | Platform endpoint |

## 9. Users, roles and privileges

### 9.1 Roles

| Role | Responsibilities |
|---|---|
| System Owner | Accountable for the system, accepts residual risk, approves this SSP and the POA&M |
| Authorizing Official | Not appointed; the lab is not authorized |
| ISSO | Maintains SSP, POA&M and risk register; reviews audit records and alerts |
| System Administrator | Deploys infrastructure, manages secrets, administers zt-app-01 |
| Change Approver | Required reviewer on GitHub environment `lab` |
| Incident Response Lead | Runs the incident response plan |

One individual holds every role. Separation of duties between people is therefore not achieved.
Separation between identities is: the workload, the administrator and the pipeline have different
principals with different rights, and no identity that uses the secret can change who may use it.

### 9.2 Users and non-person entities

| User | Type | Privilege | Authorized functions |
|---|---|---|---|
| Lab administrator (Entra ID user) | Internal | Privileged | Subscription Owner (RISK-05); Key Vault Secrets Officer on one vault; SSH and sudo on zt-app-01 |
| GitHub OIDC service principal | Internal, non-person | Privileged | Contributor and ABAC-limited RBAC Administrator on `rg-sc500-iam-zt-lab` |
| zt-app-01 Arc identity | Internal, non-person | Non-privileged | Key Vault Secrets User on `app-db-password` only |
| `sc500-mi-<suffix>` | Internal, non-person | Non-privileged | Key Vault Secrets User on `app-db-password` only |
| `ztapp` (local) | Internal, service account | Non-privileged | Runs zt-app; only non-root member of `himds` |
| `intern` (local) | Internal, test account | Non-privileged | No sudo; used for insider attack scenarios |

## 10. Inventory

| Component | Type | Version / SKU | Status |
|---|---|---|---|
| Key Vault `sc500kv<suffix>` | Azure PaaS | Standard | Operational |
| Managed identity `sc500-mi-<suffix>` | Azure identity | User-assigned | Operational |
| Log Analytics `sc500-law-<suffix>` | Azure PaaS | PerGB2018, 30 days, 0.15 GB/day cap | Operational |
| Alerts `sc500-alert-*` (5), action group `sc500-ag-<suffix>` | Azure Monitor | Activity-log alerts | Operational |
| Policy assignments `zt-*` (10) | Azure Policy | Built-in, audit effect | Operational |
| `zt-app-01` | VirtualBox VM | Ubuntu 24.04, 1 vCPU, Arc agent 1.69 | Operational |
| `zt-app` | Python service | Stdlib only, systemd unit | Operational |
| `deploy-lab`, `ci` workflows | GitHub Actions | ubuntu-latest runners | Operational |
| VNet, NSG, probe VM | Azure IaaS | B1s, Ubuntu 22.04, Trusted Launch | Planned |

## 11. Control origination

<!-- BEGIN GENERATED:origination -->
<!-- Do not edit: rendered by tools/render_docs.py from data/controls.json -->

| Origination | Meaning in this plan | Count | Controls |
|---|---|---|---|
| Inherited (provider) | Provided entirely by the cloud provider; the system only consumes the service | 1 | SC-8 |
| Shared (provider + system) | Provider supplies the mechanism; the system configures, scopes or reviews it | 14 | AC-3, AC-6(9), AU-9, AU-11, AU-12, CA-7, CM-6, CP-10, IA-2, IA-5, IA-9, RA-5, SC-7, SC-28 |
| System-specific | Implemented and operated by the system | 26 | AC-1, AC-2, AC-6, AC-6(1), AC-6(10), AC-7, AU-1, AU-2, AU-6, CA-5, CM-1, CM-2, CM-3, CM-7, CP-2, CP-4, IA-4, IA-5(7), IR-4, IR-8, PL-2, RA-3, SA-11, SI-4, SI-10, SR-3 |

<!-- END GENERATED:origination -->

Families inherited in full for the Azure-hosted components and not restated in section 13: physical
and environmental protection and maintenance of Azure data centers. They are **not** inherited for
zt-app-01, which runs on the administrator workstation; physical protection of that workstation is
out of scope and is a stated limitation.

Inheritance is described from provider documentation. No provider authorization package or SOC
report was reviewed for this lab.

## 12. Laws, assumptions and limitations

- No regulated data is stored or processed. The HIPAA crosswalk in
  [`crosswalk/hipaa-security-rule.md`](../crosswalk/hipaa-security-rule.md) is informational.
- Assumptions from the lab threat model apply: provider components behave as documented; the
  administrator workstation is not compromised; data is synthetic.
- Controls of the Moderate baseline that are not in section 13 are not addressed by this plan. This
  is a tailored lab plan, not a full baseline implementation.
- Residual risks RISK-01 to RISK-09 are tracked in [`poam/POAM.csv`](../poam/POAM.csv) and
  [`risk/risk-register.csv`](../risk/risk-register.csv).

## 13. Control implementation statements

Each statement gives the implementation status, origination, responsible role, how the control is
implemented in this system, how it is validated, and where the evidence is. Rows marked
"lab CSV" come from `controls/control-mapping.csv` in the lab repository; rows marked "this package"
are governance controls implemented by documents in this package.

<!-- BEGIN GENERATED:control-implementation -->
<!-- Do not edit: rendered by tools/render_docs.py from data/controls.json -->

| Control | Name | Status | Origination | Responsible role | Source |
|---|---|---|---|---|---|
| [AC-1](#ac-1-policy-and-procedures) | Policy and Procedures | Partially implemented | System-specific | System Owner | this package |
| [AC-2](#ac-2-account-management) | Account Management | Implemented | System-specific | System Administrator | lab CSV |
| [AC-3](#ac-3-access-enforcement) | Access Enforcement | Implemented | Shared (provider + system) | System Administrator | lab CSV |
| [AC-6](#ac-6-least-privilege) | Least Privilege | Implemented | System-specific | System Administrator | lab CSV |
| [AC-6(1)](#ac-61-authorize-access-to-security-functions) | Authorize Access to Security Functions | Implemented | System-specific | System Owner | lab CSV |
| [AC-6(9)](#ac-69-log-use-of-privileged-functions) | Log Use of Privileged Functions | Implemented | Shared (provider + system) | Information System Security Officer (ISSO) | lab CSV |
| [AC-6(10)](#ac-610-prohibit-non-privileged-users-from-executing-privileged-functions) | Prohibit Non-privileged Users from Executing Privileged Functions | Implemented | System-specific | System Administrator | lab CSV |
| [AC-7](#ac-7-unsuccessful-logon-attempts) | Unsuccessful Logon Attempts | Implemented | System-specific | System Administrator | lab CSV |
| [AU-1](#au-1-policy-and-procedures) | Policy and Procedures | Partially implemented | System-specific | System Owner | this package |
| [AU-2](#au-2-event-logging) | Event Logging | Implemented | System-specific | Information System Security Officer (ISSO) | lab CSV |
| [AU-6](#au-6-audit-record-review-and-analysis) | Audit Record Review and Analysis | Implemented | System-specific | Information System Security Officer (ISSO) | lab CSV |
| [AU-9](#au-9-protection-of-audit-information) | Protection of Audit Information | Implemented | Shared (provider + system) | Information System Security Officer (ISSO) | lab CSV |
| [AU-11](#au-11-audit-record-retention) | Audit Record Retention | Implemented | Shared (provider + system) | Information System Security Officer (ISSO) | this package |
| [AU-12](#au-12-audit-record-generation) | Audit Record Generation | Implemented | Shared (provider + system) | System Administrator | lab CSV |
| [CA-5](#ca-5-plan-of-action-and-milestones) | Plan of Action and Milestones | Implemented | System-specific | Information System Security Officer (ISSO) | this package |
| [CA-7](#ca-7-continuous-monitoring) | Continuous Monitoring | Implemented | Shared (provider + system) | Information System Security Officer (ISSO) | lab CSV |
| [CM-1](#cm-1-policy-and-procedures) | Policy and Procedures | Partially implemented | System-specific | System Owner | this package |
| [CM-2](#cm-2-baseline-configuration) | Baseline Configuration | Implemented | System-specific | System Administrator | lab CSV |
| [CM-3](#cm-3-configuration-change-control) | Configuration Change Control | Implemented | System-specific | Change Approver | this package |
| [CM-6](#cm-6-configuration-settings) | Configuration Settings | Implemented | Shared (provider + system) | Information System Security Officer (ISSO) | lab CSV |
| [CM-7](#cm-7-least-functionality) | Least Functionality | Implemented | System-specific | System Administrator | lab CSV |
| [CP-2](#cp-2-contingency-plan) | Contingency Plan | Partially implemented | System-specific | System Owner | this package |
| [CP-4](#cp-4-contingency-plan-testing) | Contingency Plan Testing | Planned | System-specific | System Administrator | this package |
| [CP-10](#cp-10-system-recovery-and-reconstitution) | System Recovery and Reconstitution | Implemented | Shared (provider + system) | System Administrator | lab CSV |
| [IA-2](#ia-2-identification-and-authentication-organizational-users) | Identification and Authentication (Organizational Users) | Partially implemented | Shared (provider + system) | System Administrator | lab CSV |
| [IA-4](#ia-4-identifier-management) | Identifier Management | Implemented | System-specific | System Administrator | lab CSV |
| [IA-5](#ia-5-authenticator-management) | Authenticator Management | Implemented | Shared (provider + system) | System Administrator | lab CSV |
| [IA-5(7)](#ia-57-no-embedded-unencrypted-static-authenticators) | No Embedded Unencrypted Static Authenticators | Implemented | System-specific | System Administrator | lab CSV |
| [IA-9](#ia-9-service-identification-and-authentication) | Service Identification and Authentication | Implemented | Shared (provider + system) | System Administrator | lab CSV |
| [IR-4](#ir-4-incident-handling) | Incident Handling | Partially implemented | System-specific | Incident Response Lead | lab CSV |
| [IR-8](#ir-8-incident-response-plan) | Incident Response Plan | Partially implemented | System-specific | Incident Response Lead | this package |
| [PL-2](#pl-2-system-security-and-privacy-plans) | System Security and Privacy Plans | Partially implemented | System-specific | Information System Security Officer (ISSO) | this package |
| [RA-3](#ra-3-risk-assessment) | Risk Assessment | Implemented | System-specific | Information System Security Officer (ISSO) | lab CSV |
| [RA-5](#ra-5-vulnerability-monitoring-and-scanning) | Vulnerability Monitoring and Scanning | Implemented | Shared (provider + system) | Information System Security Officer (ISSO) | lab CSV |
| [SA-11](#sa-11-developer-testing-and-evaluation) | Developer Testing and Evaluation | Implemented | System-specific | System Administrator | lab CSV |
| [SC-7](#sc-7-boundary-protection) | Boundary Protection | Implemented | Shared (provider + system) | System Administrator | lab CSV |
| [SC-8](#sc-8-transmission-confidentiality-and-integrity) | Transmission Confidentiality and Integrity | Implemented | Inherited (provider) | System Owner | lab CSV |
| [SC-28](#sc-28-protection-of-information-at-rest) | Protection of Information at Rest | Implemented | Shared (provider + system) | System Owner | lab CSV |
| [SI-4](#si-4-system-monitoring) | System Monitoring | Implemented | System-specific | Information System Security Officer (ISSO) | lab CSV |
| [SI-10](#si-10-information-input-validation) | Information Input Validation | Implemented | System-specific | System Administrator | lab CSV |
| [SR-3](#sr-3-supply-chain-controls-and-processes) | Supply Chain Controls and Processes | Implemented | System-specific | System Administrator | lab CSV |

### AC-1 Policy and Procedures

- **Implementation status:** Partially implemented
- **Control origination:** System-specific
- **Responsible role:** System Owner

The Access Control policy (policies/access-control-policy.md) states purpose, scope, roles and requirements mapped to AC and IA controls. Procedures are the lab scripts that apply and verify the policy: scripts/01-deploy.sh, scripts/02-verify.sh, scripts/05-oidc-github.sh. The policy is reviewed annually and after any change to infra/ or .github/workflows/. Partial: the policy has not been approved by an Authorizing Official and there is no workforce to disseminate it to.

| Component | Implementation |
|---|---|
| Access Control, Audit and Accountability, Configuration Management policies | Access Control policy, version 1.0. |

**Validation:** Examine policy and procedure scripts

**Evidence:** **PKG-POL**: [`policies/access-control-policy.md`](../policies/access-control-policy.md), [`policies/audit-and-accountability-policy.md`](../policies/audit-and-accountability-policy.md), [`policies/configuration-management-policy.md`](../policies/configuration-management-policy.md)

### AC-2 Account Management

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T03

Accounts are defined as code. The workload has one dedicated identity per execution context: user-assigned managed identity sc500-mi-&lt;suffix&gt; (Azure) and the Azure Arc system-assigned identity of zt-app-01 (on-premises). Both are created by deployment (infra/main.bicep, local-lab/arc-onboard.sh) and removed by scripts/99-teardown.sh. Account types in use are listed in the Users table (section 9). The pipeline identity is created by scripts/05-oidc-github.sh with a single federated credential and no client secret.

| Component | Implementation |
|---|---|
| User-assigned managed identity sc500-mi-&lt;suffix&gt; | Identity resource and its single role assignment are declared in infra/main.bicep; deleted with the resource group. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | Arc identity is created at onboarding and bound to the machine resource zt-app-01. |
| Bicep baseline and operations scripts | 02-verify.sh C1 counts role assignments for the workload identity and fails if the count is not 1. |

**Validation:** 02-verify.sh C1; test_workload_uses_user_assigned_managed_identity

**Evidence:** **EVD-004**: [`evidence/2026-10-28/EVD-004-workload-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004-workload-role-assignments.json), [`evidence/2026-10-28/EVD-004b-admin-vault-roles.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004b-admin-vault-roles.json)

### AC-3 Access Enforcement

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T03, T05

Key Vault sc500kv&lt;suffix&gt; uses the Azure RBAC permission model only (enableRbacAuthorization: true, zero access policies). Every data-plane call is authorized by Azure RBAC against the caller's token; the system configures the role assignments, the platform enforces them. Enforcement was observed from the workload: read of app-db-password returned 200, read of unrelated-team-secret returned 403 ForbiddenByRbac.

| Component | Implementation |
|---|---|
| Azure Key Vault sc500kv&lt;suffix&gt; | enableRbacAuthorization true; accessPolicies empty (02-verify.sh C3). |
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | Key Vault service evaluates RBAC on every request (inherited enforcement). |

**Validation:** 02-verify.sh C3; probes read_app_secret=200 read_decoy_secret=403

**Evidence:** **EVD-005**: [`evidence/2026-10-28/EVD-005-keyvault-config.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-005-keyvault-config.json); **EVD-007**: [`evidence/2026-10-28/EVD-007-verify-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-007-verify-run.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt)

### AC-6 Least Privilege

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T03, T04, T16

Workload identities hold exactly one role, Key Vault Secrets User, scoped to the single secret resource .../vaults/sc500kv&lt;suffix&gt;/secrets/app-db-password (role assignments workloadSecretReader and arcSecretReader in infra/main.bicep). They hold no vault-, resource-group- or subscription-level role. On zt-app-01 only the service account ztapp, besides root, belongs to group himds and can obtain the Arc token.

| Component | Implementation |
|---|---|
| User-assigned managed identity sc500-mi-&lt;suffix&gt; | Single assignment, scope = one secret. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | Arc identity has the same single secret-scoped assignment; token challenge file readable by root and himds only. |
| zt-app service | Runs as ztapp with no shell and an empty capability set. |

**Validation:** 02-verify.sh C1-C2; test_workload_role_is_scoped_to_a_single_secret

**Evidence:** **EVD-004**: [`evidence/2026-10-28/EVD-004-workload-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004-workload-role-assignments.json), [`evidence/2026-10-28/EVD-004b-admin-vault-roles.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004b-admin-vault-roles.json); **EVD-007**: [`evidence/2026-10-28/EVD-007-verify-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-007-verify-run.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt)

### AC-6(1) Authorize Access to Security Functions

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Owner
- **Threats addressed:** T04, T15

Access to security functions is limited per identity. The System Administrator's daily data-plane role is Key Vault Secrets Officer on vault sc500kv&lt;suffix&gt; only (adminSecretsOfficer). The pipeline service principal holds Contributor and Role Based Access Control Administrator on rg-sc500-iam-zt-lab; the RBAC Administrator assignment carries an ABAC condition that allows roleAssignments write and delete only for role definition 4633458b-17de-408a-b874-0445c86b69e6 (Key Vault Secrets User). The administrator also holds subscription Owner, which is tracked as RISK-05.

| Component | Implementation |
|---|---|
| GitHub Actions deploy-lab workflow with OIDC federation | ABAC condition recorded in EVD-010b. |
| Azure Key Vault sc500kv&lt;suffix&gt; | Secrets Officer assignment scoped to the vault (EVD-004b). |

**Validation:** test_admin_role_is_vault_scoped_and_optional; 05-oidc-github.sh

**Evidence:** **EVD-004**: [`evidence/2026-10-28/EVD-004-workload-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004-workload-role-assignments.json), [`evidence/2026-10-28/EVD-004b-admin-vault-roles.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004b-admin-vault-roles.json); **EVD-010**: [`evidence/2026-10-28/EVD-010-federated-credential.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010-federated-credential.json), [`evidence/2026-10-28/EVD-010b-ci-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010b-ci-role-assignments.json), [`evidence/2026-10-28/EVD-010c-ci-client-secrets-should-be-empty.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010c-ci-client-secrets-should-be-empty.json), [`evidence/2026-10-28/EVD-010d-pipeline-deploy-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010d-pipeline-deploy-run.txt)

### AC-6(9) Log Use of Privileged Functions

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T04, T07

Privileged control-plane operations are recorded in the Azure Activity Log (platform) and exported to sc500-law-&lt;suffix&gt; by diagnostic setting sc500-activity-to-law. Activity-log alerts notify on Microsoft.Authorization/roleAssignments/write and /delete. queries/rbac-changes.kql lists role assignment changes with caller, IP and scope.

| Component | Implementation |
|---|---|
| Subscription diagnostic setting sc500-activity-to-law | Administrative, Security, Policy, Alert categories exported. |
| Activity-log alerts sc500-alert-* and action group sc500-ag-&lt;suffix&gt; | Alerts on role assignment write and delete. |
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | Activity Log generation is inherited. |

**Validation:** rbac-changes.kql; test_tamper_alerts_cover_escalation_destruction_and_blinding

**Evidence:** **EVD-006**: [`evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json), [`evidence/2026-10-28/EVD-006b-activity-log-export.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006b-activity-log-export.json); **EVD-009**: [`evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json), [`evidence/2026-10-28/EVD-009-kql-kv-denied-access.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-denied-access.json), [`evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json), [`evidence/2026-10-28/EVD-009-kql-rbac-changes.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-rbac-changes.json), [`evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json), [`evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json)

### AC-6(10) Prohibit Non-privileged Users from Executing Privileged Functions

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T03, T06

Non-privileged workload identities cannot list, write or delete secrets, read the resource group, create role assignments or read the directory, because they hold no role granting those actions. This was tested from zt-app-01 with the Arc identity token: list_secrets, write_secret, delete_secret 403; arm_read_rg and arm_escalate_owner 403 AuthorizationFailed; graph_list_users 403; arm_list_rgs 200 with zero items (ARM filters list results).

| Component | Implementation |
|---|---|
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | Probes run with scripts/vm/probe.sh (EVD-013b). |
| Optional Azure probe VM, VNet and NSG (deployWorkload=true) | Same probes via 02-verify.sh C8 are planned once the Azure VM is deployed. |

**Validation:** probes list_secrets write_secret delete_secret arm_list_rgs graph_list_users all denied

**Evidence:** **EVD-007**: [`evidence/2026-10-28/EVD-007-verify-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-007-verify-run.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt)

### AC-7 Unsuccessful Logon Attempts

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T11

On zt-app-01, fail2ban bans a source address after 3 failed SSH attempts (lab ban time 2 minutes) and sshd offers no password authentication (key-only, MaxAuthTries 3). Configured by local-lab/cloud-init/user-data.yaml. Azure sign-in lockout for the administrator is provided by Entra ID smart lockout (inherited).

| Component | Implementation |
|---|---|
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | fail2ban sshd jail; sshd_config.d/10-zt-hardening.conf. |
| Microsoft Entra ID (security defaults) | Smart lockout (inherited, not separately tested). |

**Validation:** attacks/run-attacks.sh a06

**Evidence:** **EVD-013**: [`evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt), [`evidence/2026-10-28/SHA256SUMS.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/SHA256SUMS.txt)

### AU-1 Policy and Procedures

- **Implementation status:** Partially implemented
- **Control origination:** System-specific
- **Responsible role:** System Owner

The Audit and Accountability policy (policies/audit-and-accountability-policy.md) defines event types, retention, review cadence and protection of audit records. Procedures are queries/*.kql and scripts/04-evidence.sh. Partial for the same reason as AC-1: no formal approval.

| Component | Implementation |
|---|---|
| Access Control, Audit and Accountability, Configuration Management policies | Audit and Accountability policy, version 1.0. |

**Validation:** Examine policy

**Evidence:** **PKG-POL**: [`policies/access-control-policy.md`](../policies/access-control-policy.md), [`policies/audit-and-accountability-policy.md`](../policies/audit-and-accountability-policy.md), [`policies/configuration-management-policy.md`](../policies/configuration-management-policy.md)

### AU-2 Event Logging

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T08

Logged event types: Key Vault AuditEvent (every data-plane operation with caller object ID, app ID, IP and result) via diagnostic setting kv-audit-to-law; Activity Log categories Administrative, Security, Policy and Alert; on zt-app-01, auditd rules for identity files, sudoers changes and denied access to the Arc token directory (key access_denied). Event types were selected from the threat model: secret reads (T08), denials (T03), privilege changes (T04), logging changes (T07).

| Component | Implementation |
|---|---|
| Log Analytics workspace sc500-law-&lt;suffix&gt; and diagnostic setting kv-audit-to-law | kv-audit-to-law enables category AuditEvent. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | auditd rules from cloud-init. |

**Validation:** 02-verify.sh C5; test_key_vault_audit_logs_go_to_log_analytics

**Evidence:** **EVD-006**: [`evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json), [`evidence/2026-10-28/EVD-006b-activity-log-export.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006b-activity-log-export.json)

### AU-6 Audit Record Review and Analysis

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T02, T08

The ISSO reviews audit records with six KQL queries in queries/: kv-secret-reads-by-identity.kql, kv-denied-access.kql, kv-access-from-unexpected-network.kql, rbac-changes.kql, logging-and-vault-tampering.kql, policy-noncompliance.kql. scripts/04-evidence.sh runs all six against the workspace and stores redacted results. Review cadence is set in the Audit and Accountability policy.

| Component | Implementation |
|---|---|
| Log Analytics workspace sc500-law-&lt;suffix&gt; and diagnostic setting kv-audit-to-law | Queries run against sc500-law-&lt;suffix&gt;. |
| Bicep baseline and operations scripts | 04-evidence.sh executes queries/*.kql. |

**Validation:** 04-evidence.sh runs queries/*.kql

**Evidence:** **EVD-009**: [`evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json), [`evidence/2026-10-28/EVD-009-kql-kv-denied-access.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-denied-access.json), [`evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json), [`evidence/2026-10-28/EVD-009-kql-rbac-changes.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-rbac-changes.json), [`evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json), [`evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json)

### AU-9 Protection of Audit Information

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T07

Audit records are stored in workspace sc500-law-&lt;suffix&gt;, on which neither workload identity holds any role. Deletion of diagnostic settings raises an activity-log alert (Microsoft.Insights/diagnosticSettings/delete), and logging-and-vault-tampering.kql lists diagnostic-setting and vault write/delete operations. The platform retains the Activity Log for 90 days independent of the export (inherited).

| Component | Implementation |
|---|---|
| Log Analytics workspace sc500-law-&lt;suffix&gt; and diagnostic setting kv-audit-to-law | No workload role on the workspace. |
| Activity-log alerts sc500-alert-* and action group sc500-ag-&lt;suffix&gt; | Alert on diagnosticSettings/delete. |
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | Activity Log retention and storage integrity. |

**Validation:** logging-and-vault-tampering.kql

**Evidence:** **EVD-006**: [`evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json), [`evidence/2026-10-28/EVD-006b-activity-log-export.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006b-activity-log-export.json); **EVD-009**: [`evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json), [`evidence/2026-10-28/EVD-009-kql-kv-denied-access.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-denied-access.json), [`evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json), [`evidence/2026-10-28/EVD-009-kql-rbac-changes.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-rbac-changes.json), [`evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json), [`evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json)

### AU-11 Audit Record Retention

- **Implementation status:** Implemented
- **Control origination:** Shared (provider + system)
- **Responsible role:** Information System Security Officer (ISSO)

Workspace sc500-law-&lt;suffix&gt; retains records for 30 days (retentionInDays: 30 in infra/main.bicep). The Azure Activity Log is retained by the platform for 90 days. Evidence extracts are kept indefinitely in the lab repository under evidence/<date>/ with SHA-256 hashes. Not listed in the lab control-mapping.csv; added here because the setting exists in the Bicep baseline.

| Component | Implementation |
|---|---|
| Log Analytics workspace sc500-law-&lt;suffix&gt; and diagnostic setting kv-audit-to-law | retentionInDays 30. |
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | Activity Log 90-day retention (inherited). |

**Validation:** Examine infra/main.bicep and workspace properties

**Evidence:** **EVD-001**: [`evidence/2026-10-28/EVD-001-bicep-build.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-001-bicep-build.txt)

### AU-12 Audit Record Generation

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T08, T16

Audit generation is deployed as code: diagnostic setting kv-audit-to-law on the vault (infra/main.bicep) and sc500-activity-to-law on the subscription (infra/activity-log.bicep). On zt-app-01, auditd generates records for denied access to Arc key files and sudoers changes (cloud-init). Record generation by Key Vault and ARM is performed by the platform.

| Component | Implementation |
|---|---|
| Log Analytics workspace sc500-law-&lt;suffix&gt; and diagnostic setting kv-audit-to-law | Vault diagnostic setting. |
| Subscription diagnostic setting sc500-activity-to-law | Subscription diagnostic setting. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | auditd. |

**Validation:** 02-verify.sh C5; attacks a07

**Evidence:** **EVD-006**: [`evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006-keyvault-diagnostic-settings.json), [`evidence/2026-10-28/EVD-006b-activity-log-export.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-006b-activity-log-export.json); **EVD-013**: [`evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt), [`evidence/2026-10-28/SHA256SUMS.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/SHA256SUMS.txt)

### CA-5 Plan of Action and Milestones

- **Implementation status:** Implemented
- **Control origination:** System-specific
- **Responsible role:** Information System Security Officer (ISSO)

poam/POAM.csv tracks each weakness from the threat model residual risk register and from the assessment in assessment/SAP-and-SAR.md, with control, risk rating, milestones, scheduled completion and status. The ISSO updates it monthly and whenever an assessment or finding changes a row.

| Component | Implementation |
|---|---|
| SSP, POA&M, incident response plan, contingency plan | POA&M v1.0. |

**Validation:** Examine POA&M; CI consistency check

**Evidence:** **PKG-POAM**: [`poam/POAM.csv`](../poam/POAM.csv), [`poam/POAM.md`](../poam/POAM.md)

### CA-7 Continuous Monitoring

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T14

Configuration is monitored continuously by ten audit-effect Azure Policy assignments (zt-*) and the default Microsoft cloud security benchmark assignment from Defender for Cloud. Code is checked on every push by .github/workflows/ci.yml. The policy engine and Defender CSPM are provider services (inherited); the assignments and their review are system-specific. Continuous evidence for these controls is produced by the sibling project control-evidence-engine.

| Component | Implementation |
|---|---|
| Azure Policy assignments zt-* and Defender for Cloud foundational CSPM | zt-* assignments and MCSB. |
| GitHub Actions CI workflow and Dependabot | CI on push and pull request. |

**Validation:** 03-policy.sh report; GitHub Actions ci.yml

**Evidence:** **EVD-008**: [`evidence/2026-10-28/EVD-008-policy-states.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-008-policy-states.txt), [`evidence/2026-10-28/EVD-008b-policy-noncompliant.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-008b-policy-noncompliant.json); **EVD-003**: [`evidence/2026-10-28/EVD-003-iac-and-secret-scan.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-003-iac-and-secret-scan.txt)

### CM-1 Policy and Procedures

- **Implementation status:** Partially implemented
- **Control origination:** System-specific
- **Responsible role:** System Owner

The Configuration Management policy (policies/configuration-management-policy.md) defines the baseline, change control, settings monitoring and least functionality requirements. Procedures are scripts/01-deploy.sh (what-if then deploy), the deploy-lab workflow and scripts/03-policy.sh. Partial: no formal approval.

| Component | Implementation |
|---|---|
| Access Control, Audit and Accountability, Configuration Management policies | Configuration Management policy, version 1.0. |

**Validation:** Examine policy

**Evidence:** **PKG-POL**: [`policies/access-control-policy.md`](../policies/access-control-policy.md), [`policies/audit-and-accountability-policy.md`](../policies/audit-and-accountability-policy.md), [`policies/configuration-management-policy.md`](../policies/configuration-management-policy.md)

### CM-2 Baseline Configuration

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T14

infra/main.bicep and infra/activity-log.bicep are the baseline configuration for all Azure resources; local-lab/cloud-init/user-data.yaml is the baseline for zt-app-01. The Azure baseline is compiled and linted in CI with bicepconfig.json raising security rules to errors, and every deployment runs what-if first. The baseline version is the git commit of the lab repository.

| Component | Implementation |
|---|---|
| Bicep baseline and operations scripts | Bicep templates and bicepconfig.json. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | cloud-init user-data. |
| GitHub Actions CI workflow and Dependabot | Bicep build and lint job. |

**Validation:** CI bicep build and lint; 01-deploy.sh what-if

**Evidence:** **EVD-001**: [`evidence/2026-10-28/EVD-001-bicep-build.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-001-bicep-build.txt)

### CM-3 Configuration Change Control

- **Implementation status:** Implemented
- **Control origination:** System-specific
- **Responsible role:** Change Approver
- **Threats addressed:** T10, T14

Changes reach Azure through the deploy-lab workflow, which runs only on workflow_dispatch, waits for approval by the required reviewer on environment lab, and runs az deployment group what-if before az deployment group create. Pull requests cannot deploy: CI runs with contents: read and no id-token permission. Not listed in the lab control-mapping.csv; added because the mechanism is implemented and evidenced (EVD-010d shows the approval gate).

| Component | Implementation |
|---|---|
| GitHub Actions deploy-lab workflow with OIDC federation | workflow_dispatch, environment lab, what-if step. |
| GitHub Actions CI workflow and Dependabot | No Azure access from CI. |

**Validation:** test_deploy_uses_oidc_manual_trigger_and_environment

**Evidence:** **EVD-010**: [`evidence/2026-10-28/EVD-010-federated-credential.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010-federated-credential.json), [`evidence/2026-10-28/EVD-010b-ci-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010b-ci-role-assignments.json), [`evidence/2026-10-28/EVD-010c-ci-client-secrets-should-be-empty.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010c-ci-client-secrets-should-be-empty.json), [`evidence/2026-10-28/EVD-010d-pipeline-deploy-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010d-pipeline-deploy-run.txt); **EVD-002**: [`evidence/2026-10-28/EVD-002-pytest.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-002-pytest.txt)

### CM-6 Configuration Settings

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T13, T14

Required settings are checked by built-in audit policies assigned by scripts/03-policy.sh: RBAC permission model, deletion protection, soft delete, secret expiration, secret content type, Key Vault resource logs, Key Vault firewall, private link, custom RBAC role usage, and periodic update assessment. On zt-app-01 kernel and network sysctls are set by cloud-init (90-zt.conf).

| Component | Implementation |
|---|---|
| Azure Policy assignments zt-* and Defender for Cloud foundational CSPM | Ten zt-* assignments. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | Sysctl settings. |

**Validation:** 03-policy.sh

**Evidence:** **EVD-008**: [`evidence/2026-10-28/EVD-008-policy-states.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-008-policy-states.txt), [`evidence/2026-10-28/EVD-008b-policy-noncompliant.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-008b-policy-noncompliant.json)

### CM-7 Least Functionality

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T11, T18

Key Vault integrations enabledForDeployment, enabledForTemplateDeployment and enabledForDiskEncryption are false. No public IP is defined anywhere in the template. Arc agent runs in monitor mode, which disables remote extensions, run-command and SSH over Arc. zt-app runs under a systemd sandbox (NoNewPrivileges, empty CapabilityBoundingSet, ProtectSystem strict, SystemCallFilter @system-service). The SSRF-prone fetch endpoint in zt-app is disabled by default.

| Component | Implementation |
|---|---|
| Azure Key Vault sc500kv&lt;suffix&gt; | Integrations disabled (C3). |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | azcmagent config.mode monitor. |
| zt-app service | systemd sandbox. |

**Validation:** test_key_vault_least_functionality; test_no_public_ip_anywhere; azcmagent config list

**Evidence:** **EVD-005**: [`evidence/2026-10-28/EVD-005-keyvault-config.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-005-keyvault-config.json); **EVD-013**: [`evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt), [`evidence/2026-10-28/SHA256SUMS.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/SHA256SUMS.txt)

### CP-2 Contingency Plan

- **Implementation status:** Partially implemented
- **Control origination:** System-specific
- **Responsible role:** System Owner
- **Threats addressed:** T06

plans/contingency-plan.md documents the business impact analysis, recovery objectives, recovery strategies (soft-delete recovery, redeploy from Bicep, rebuild of zt-app-01 from cloud-init) and roles. Partial: the plan has not been exercised (CP-4).

| Component | Implementation |
|---|---|
| SSP, POA&M, incident response plan, contingency plan | Contingency plan v1.0. |

**Validation:** Examine plan

**Evidence:** **PKG-CP**: [`plans/contingency-plan.md`](../plans/contingency-plan.md)

### CP-4 Contingency Plan Testing

- **Implementation status:** Planned
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T06

A restore test procedure is defined in plans/contingency-plan.md section 6 (delete and recover a secret, redeploy from Bicep, verify with 02-verify.sh and the secret hash). It has not yet been executed. Tracked as POAM-012.

| Component | Implementation |
|---|---|
| SSP, POA&M, incident response plan, contingency plan | Restore test procedure. |

**Validation:** Execute the restore test

**Evidence:** **PKG-CP**: [`plans/contingency-plan.md`](../plans/contingency-plan.md)

### CP-10 System Recovery and Reconstitution

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T06

Vault sc500kv&lt;suffix&gt; has soft delete with 7-day retention and purge protection enabled, so a deleted vault or secret can be recovered with az keyvault recover or az keyvault secret recover and cannot be purged within the retention window, including by an Owner. The full Azure baseline can be reconstituted by redeploying infra/main.bicep, which regenerates both secret values. Soft-delete mechanics are provided by the platform.

| Component | Implementation |
|---|---|
| Azure Key Vault sc500kv&lt;suffix&gt; | enableSoftDelete, softDeleteRetentionInDays 7, enablePurgeProtection true. |
| Bicep baseline and operations scripts | Redeploy reconstitutes the baseline. |

**Validation:** test_key_vault_is_recoverable; 02-verify.sh C3

**Evidence:** **EVD-005**: [`evidence/2026-10-28/EVD-005-keyvault-config.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-005-keyvault-config.json)

### IA-2 Identification and Authentication (Organizational Users)

- **Implementation status:** Partially implemented (lab CSV: Partially implemented (no Conditional Access/PIM on free tier))
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T15

The System Administrator signs in to Azure with an Entra ID account; MFA is enforced by Entra ID security defaults (zero Conditional Access policies exist). Enforcement was observed: the first az login was refused with AADSTS50076 and four device-code sign-ins required MFA. On zt-app-01 the administrator authenticates with an SSH key only. Partial: no Conditional Access policy and no Privileged Identity Management, because both need Entra ID P1/P2.

| Component | Implementation |
|---|---|
| Microsoft Entra ID (security defaults) | Security defaults (inherited MFA mechanism). |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | Key-only SSH, AllowUsers. |

**Validation:** Manual: Entra admin center screenshot

**Evidence:** **EVD-011**: [`evidence/README.md`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/README.md)

### IA-4 Identifier Management

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T03

Resource identifiers are unique per deployment through the suffix parameter (instance of 2026-10-28: zt1028182). Each workload is identified by its own principal ID; identifiers are never shared between the workload, the administrator and the pipeline.

| Component | Implementation |
|---|---|
| Bicep baseline and operations scripts | Names built from suffix in infra/main.bicep. |
| User-assigned managed identity sc500-mi-&lt;suffix&gt; | Distinct principal ID. |

**Validation:** 02-verify.sh C1

**Evidence:** **EVD-004**: [`evidence/2026-10-28/EVD-004-workload-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004-workload-role-assignments.json), [`evidence/2026-10-28/EVD-004b-admin-vault-roles.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-004b-admin-vault-roles.json)

### IA-5 Authenticator Management

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T01, T09, T13

No static credential exists for any non-person identity. Managed identity and Arc tokens are issued and rotated by the platform. The pipeline signs in with OIDC federation bound to subject repo:<owner>@<id>/<repo>@<id>:environment:lab; its application has zero client secrets. Secrets in the vault expire 90 days after deployment, and every deployment generates new values (secure parameters defaulting to newGuid()).

| Component | Implementation |
|---|---|
| GitHub Actions deploy-lab workflow with OIDC federation | Federated credential github-lab-environment; client secret list empty (EVD-010c). |
| Azure Key Vault sc500kv&lt;suffix&gt; | exp attribute on both secrets. |
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | Token issuance and rotation (inherited). |

**Validation:** test_secrets_expire_and_have_content_type; 05-oidc-github.sh credential check

**Evidence:** **EVD-002**: [`evidence/2026-10-28/EVD-002-pytest.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-002-pytest.txt); **EVD-010**: [`evidence/2026-10-28/EVD-010-federated-credential.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010-federated-credential.json), [`evidence/2026-10-28/EVD-010b-ci-role-assignments.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010b-ci-role-assignments.json), [`evidence/2026-10-28/EVD-010c-ci-client-secrets-should-be-empty.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010c-ci-client-secrets-should-be-empty.json), [`evidence/2026-10-28/EVD-010d-pipeline-deploy-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-010d-pipeline-deploy-run.txt)

### IA-5(7) No Embedded Unencrypted Static Authenticators

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T01

Secret values are generated as @secure() parameters inside the deployment and are never written to the repository, parameter files or logs. Gitleaks scans full git history on every push and tests/test_repo_hygiene.py fails the build on credential patterns.

| Component | Implementation |
|---|---|
| GitHub Actions CI workflow and Dependabot | Gitleaks job and hygiene tests. |
| Bicep baseline and operations scripts | Secure parameters. |

**Validation:** test_no_credentials_in_repository; CI Gitleaks

**Evidence:** **EVD-003**: [`evidence/2026-10-28/EVD-003-iac-and-secret-scan.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-003-iac-and-secret-scan.txt)

### IA-9 Service Identification and Authentication

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T01, T02, T16

Services authenticate with platform identities. zt-app on zt-app-01 obtains tokens from the local Arc endpoint (HIMDS, localhost:40342) through a challenge-response: a 401 response names a key file readable only by root and group himds, and the token request must present its content. The optional Azure VM uses IMDS for sc500-mi-&lt;suffix&gt;.

| Component | Implementation |
|---|---|
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | HIMDS challenge-response. |
| zt-app service | Token request implemented in zt_app.py. |
| Optional Azure probe VM, VNet and NSG (deployWorkload=true) | IMDS path (planned). |

**Validation:** probe imds_token=200 read_app_secret=200; attacks a04

**Evidence:** **EVD-007**: [`evidence/2026-10-28/EVD-007-verify-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-007-verify-run.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt); **EVD-013**: [`evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt), [`evidence/2026-10-28/SHA256SUMS.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/SHA256SUMS.txt)

### IR-4 Incident Handling

- **Implementation status:** Partially implemented (lab CSV: Documented)
- **Control origination:** System-specific
- **Responsible role:** Incident Response Lead
- **Threats addressed:** T02, T04, T07

Incident handling follows plans/incident-response-plan.md and the lab runbook docs/incident-runbook.md, which cover suspected token theft, unexpected role assignment, diagnostic-setting deletion and vault deletion. Detection inputs are the activity-log alerts and the KQL queries. Partial: the tabletop exercise has not been run.

| Component | Implementation |
|---|---|
| SSP, POA&M, incident response plan, contingency plan | IR plan with Key Vault exfiltration playbook. |
| Activity-log alerts sc500-alert-* and action group sc500-ag-&lt;suffix&gt; | Alert notifications start the process. |

**Validation:** docs/incident-runbook.md tabletop

**Evidence:** **EVD-009**: [`evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json), [`evidence/2026-10-28/EVD-009-kql-kv-denied-access.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-denied-access.json), [`evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json), [`evidence/2026-10-28/EVD-009-kql-rbac-changes.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-rbac-changes.json), [`evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json), [`evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json); **PKG-IRP**: [`plans/incident-response-plan.md`](../plans/incident-response-plan.md)

### IR-8 Incident Response Plan

- **Implementation status:** Partially implemented
- **Control origination:** System-specific
- **Responsible role:** Incident Response Lead

plans/incident-response-plan.md defines scope, roles, severity levels, phases, communication and a playbook for a Key Vault secret exfiltration attempt. Partial: not yet tested or approved.

| Component | Implementation |
|---|---|
| SSP, POA&M, incident response plan, contingency plan | IR plan v1.0. |

**Validation:** Examine plan

**Evidence:** **PKG-IRP**: [`plans/incident-response-plan.md`](../plans/incident-response-plan.md)

### PL-2 System Security and Privacy Plans

- **Implementation status:** Partially implemented
- **Control origination:** System-specific
- **Responsible role:** Information System Security Officer (ISSO)

This SSP (ssp/SSP.md, rendered to OSCAL in oscal/ssp.json) describes the boundary, categorization, components, data flows and control implementations, and is regenerated from data/controls.json. CI fails if the OSCAL file is stale. Partial: not reviewed or approved by an Authorizing Official.

| Component | Implementation |
|---|---|
| SSP, POA&M, incident response plan, contingency plan | SSP v1.0. |

**Validation:** tools/check_oscal.py; tools/check_consistency.py

**Evidence:** **PKG-SSP**: [`ssp/SSP.md`](../ssp/SSP.md), [`oscal/ssp.json`](../oscal/ssp.json)

### RA-3 Risk Assessment

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T01, T15

threat-model.md is the risk assessment: STRIDE per element over a data-flow diagram, likelihood and impact scored 1-3 before and after controls, threats T01-T18 mapped to ATT&CK, and a residual risk register RISK-01 to RISK-09. tests/test_traceability.py fails the build if a threat has no control. risk/risk-register.csv in this package restates the risks in cause, event, consequence form.

| Component | Implementation |
|---|---|
| GitHub Actions CI workflow and Dependabot | Traceability tests. |
| SSP, POA&M, incident response plan, contingency plan | risk/risk-register.csv. |

**Validation:** threat-model.md; test_traceability.py

**Evidence:** **EVD-002**: [`evidence/2026-10-28/EVD-002-pytest.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-002-pytest.txt)

### RA-5 Vulnerability Monitoring and Scanning

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** Shared (provider + system)
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T14

Checkov scans the compiled ARM template in CI and uploads SARIF to the repository Security tab; four checks are skipped with written justification in .checkov.yaml, each tied to a residual risk. Defender for Cloud foundational CSPM assesses the resource group against the Microsoft cloud security benchmark. No host vulnerability scanner runs on zt-app-01.

| Component | Implementation |
|---|---|
| GitHub Actions CI workflow and Dependabot | Checkov job. |
| Azure Policy assignments zt-* and Defender for Cloud foundational CSPM | Defender CSPM. |

**Validation:** CI checkov job; 03-policy.sh report

**Evidence:** **EVD-003**: [`evidence/2026-10-28/EVD-003-iac-and-secret-scan.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-003-iac-and-secret-scan.txt); **EVD-012**: [`evidence/2026-10-28/EVD-012-defender-recommendations.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-012-defender-recommendations.txt)

### SA-11 Developer Testing and Evaluation

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T14

43 pytest tests run in CI: design tests on the compiled ARM template (role scope, firewall, purge protection, no public IP, NSG rules), repository hygiene, traceability and the zt-app SSRF guard. A mutation check (break the template, confirm tests fail) is recorded in the lab journal.

| Component | Implementation |
|---|---|
| GitHub Actions CI workflow and Dependabot | tests job. |

**Validation:** pytest in CI

**Evidence:** **EVD-002**: [`evidence/2026-10-28/EVD-002-pytest.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-002-pytest.txt)

### SC-7 Boundary Protection

- **Implementation status:** Implemented (lab CSV: Implemented (RISK-01 RISK-02 accepted))
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Administrator
- **Threats addressed:** T05, T11, T12

The vault firewall denies by default (defaultAction Deny, bypass None) and allows only the IP rule for the administrator and on-premises egress address; publicNetworkAccess remains Enabled because no Private Endpoint is deployed (RISK-01). On zt-app-01, ufw allows inbound only from the host-only network on TCP 22 and 8080; outbound traffic is not filtered (RISK-08). For the optional Azure VM, sc500-nsg-&lt;suffix&gt; denies all inbound and denies Internet egress, allowing only AzureKeyVault and Storage on 443 (RISK-02 for Storage); that path is defined in IaC but was not deployed.

| Component | Implementation |
|---|---|
| Azure Key Vault sc500kv&lt;suffix&gt; | networkAcls in EVD-005. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | ufw default deny inbound. |
| Optional Azure probe VM, VNet and NSG (deployWorkload=true) | NSG rules (planned). |

**Validation:** test_key_vault_firewall_default_deny; probe internet_egress=000

**Evidence:** **EVD-005**: [`evidence/2026-10-28/EVD-005-keyvault-config.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-005-keyvault-config.json); **EVD-007**: [`evidence/2026-10-28/EVD-007-verify-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-007-verify-run.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt)

### SC-8 Transmission Confidentiality and Integrity

- **Implementation status:** Implemented (lab CSV: Inherited)
- **Control origination:** Inherited (provider)
- **Responsible role:** System Owner
- **Threats addressed:** T05

Key Vault, ARM, Entra ID and Azure Arc endpoints accept only TLS 1.2 or later; this is enforced by the provider and inherited. The app-to-HIMDS call is HTTP on localhost only. The zt-app /secret-check endpoint is plain HTTP on the host-only network and returns only length and hash prefix, never the secret.

| Component | Implementation |
|---|---|
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | TLS enforcement on service endpoints (inherited). |
| zt-app service | HTTP on host-only network (POAM-013). |

**Validation:** Inherited from Azure

**Evidence:** **EVD-007**: [`evidence/2026-10-28/EVD-007-verify-run.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-007-verify-run.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt)

### SC-28 Protection of Information at Rest

- **Implementation status:** Implemented (lab CSV: Implemented (RISK-04 accepted))
- **Control origination:** Shared (provider + system)
- **Responsible role:** System Owner
- **Threats addressed:** T05

Secrets are stored in Key Vault, which encrypts them at rest (provider-managed keys). Managed disks of the optional Azure VM are platform-encrypted at rest; encryption at host is not enabled (RISK-04). The zt-app-01 virtual disk on the administrator workstation is not covered by this control statement.

| Component | Implementation |
|---|---|
| Azure Key Vault sc500kv&lt;suffix&gt; | Secret storage. |
| Microsoft Azure platform (ARM, Key Vault service, Azure Monitor, Azure Arc service) | Encryption at rest (inherited). |

**Validation:** 02-verify.sh C3

**Evidence:** **EVD-005**: [`evidence/2026-10-28/EVD-005-keyvault-config.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-005-keyvault-config.json)

### SI-4 System Monitoring

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** Information System Security Officer (ISSO)
- **Threats addressed:** T02, T04, T06, T07

Five activity-log alerts (sc500-alert-*) notify on role assignment write/delete, vault write/delete and diagnostic-setting delete. KQL hunts detect secret reads from a previously unseen IP per identity (kv-access-from-unexpected-network.kql, 7-day baseline) and denied data-plane calls (kv-denied-access.kql). On zt-app-01, auditd and the zt-app journal (ssrf_fetch events) provide host monitoring.

| Component | Implementation |
|---|---|
| Activity-log alerts sc500-alert-* and action group sc500-ag-&lt;suffix&gt; | Five alerts. |
| Log Analytics workspace sc500-law-&lt;suffix&gt; and diagnostic setting kv-audit-to-law | Hunt queries. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | auditd, journald. |

**Validation:** Alert rules in main.bicep; queries/*.kql

**Evidence:** **EVD-009**: [`evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-secret-reads-by-identity.json), [`evidence/2026-10-28/EVD-009-kql-kv-denied-access.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-denied-access.json), [`evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-kv-access-from-unexpected-network.json), [`evidence/2026-10-28/EVD-009-kql-rbac-changes.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-rbac-changes.json), [`evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-logging-and-vault-tampering.json), [`evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-009-kql-policy-noncompliance.json)

### SI-10 Information Input Validation

- **Implementation status:** Implemented (lab CSV: Implemented (finding tracked in lab journal))
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T17

The zt-app fetch endpoint is disabled by default. When enabled for testing it allows only http and https, resolves the host and blocks loopback, link-local, private and other internal addresses, and does not follow redirects (fix for finding F-005). The Arc identity endpoint additionally requires an Authorization header that an SSRF cannot set. Residual: a DNS-rebinding race between check and fetch (POAM-009).

| Component | Implementation |
|---|---|
| zt-app service | URL validation in zt_app.py; tests/test_app_ssrf_guard.py. |

**Validation:** attacks/run-attacks.sh a03

**Evidence:** **EVD-013**: [`evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013-attacks-20261028T144241.txt), [`evidence/2026-10-28/EVD-013b-arc-server-probes.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-013b-arc-server-probes.txt), [`evidence/2026-10-28/SHA256SUMS.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/SHA256SUMS.txt)

### SR-3 Supply Chain Controls and Processes

- **Implementation status:** Implemented (lab CSV: Implemented)
- **Control origination:** System-specific
- **Responsible role:** System Administrator
- **Threats addressed:** T10

Dependabot proposes weekly updates for GitHub Actions and pip dependencies. Deployment is restricted to the protected environment lab. The Ubuntu cloud image for zt-app-01 was verified by SHA-256 and the GPG signature of SHA256SUMS before import. Third-party providers are assessed with vendor/third-party-risk-questionnaire.md.

| Component | Implementation |
|---|---|
| GitHub Actions CI workflow and Dependabot | dependabot.yml. |
| GitHub Actions deploy-lab workflow with OIDC federation | Environment protection. |
| zt-app-01 on-premises server (Ubuntu 24.04, Azure Arc agent in monitor mode) | Image verification. |

**Validation:** .github/dependabot.yml; test_deploy_uses_oidc_manual_trigger_and_environment

**Evidence:** **EVD-002**: [`evidence/2026-10-28/EVD-002-pytest.txt`](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab/blob/4228b2e024690c520c5f317aac56666e8805a142/evidence/2026-10-28/EVD-002-pytest.txt)


<!-- END GENERATED:control-implementation -->

## 14. Attachments

| Attachment | Location |
|---|---|
| OSCAL SSP | [`oscal/ssp.json`](../oscal/ssp.json) |
| POA&M | [`poam/POAM.md`](../poam/POAM.md), [`poam/POAM.csv`](../poam/POAM.csv) |
| Risk register | [`risk/risk-register.csv`](../risk/risk-register.csv) |
| Policies | [`policies/`](../policies) |
| Incident response plan | [`plans/incident-response-plan.md`](../plans/incident-response-plan.md) |
| Contingency plan | [`plans/contingency-plan.md`](../plans/contingency-plan.md) |
| Security assessment plan and report | [`assessment/SAP-and-SAR.md`](../assessment/SAP-and-SAR.md) |
| HIPAA Security Rule crosswalk | [`crosswalk/hipaa-security-rule.md`](../crosswalk/hipaa-security-rule.md) |
| Threat model | lab `threat-model.md` |
| Evidence index | lab `evidence/README.md` |
