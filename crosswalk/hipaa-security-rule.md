# Crosswalk: Implemented NIST SP 800-53 Controls to the HIPAA Security Rule

| Field | Value |
|---|---|
| System | AIZT-LAB-01 |
| Version / date | 1.0 / 2026-12-07 |
| Rule text | 45 CFR Part 164, Subpart C (164.308, 164.310, 164.312), as currently in force |
| Reference | NIST SP 800-66 Rev 2 (implementing the HIPAA Security Rule) |

**Read this first.** AIZT-LAB-01 stores no ePHI and is not operated by a covered entity or business
associate. This crosswalk is informational: it shows which HIPAA implementation specifications the
controls in this SSP would support if the same design protected access to an ePHI data store.
Supporting a specification is not the same as complying with it; compliance is judged across the
whole organization. HHS published proposed changes to the Security Rule in January 2025 (including
removal of the required/addressable distinction); this table uses the rule as currently in force.

Legend: **R** required, **A** addressable. Coverage: **Supports** (the control does what the
specification asks, for this system's scope), **Partial** (some of it), **Not addressed** (no control
in this SSP; listed so the gap is visible).

## 164.308 Administrative safeguards

| Specification | R/A | SSP controls | Coverage | Notes |
|---|---|---|---|---|
| (a)(1)(ii)(A) Risk analysis | R | RA-3 | Supports | STRIDE threat model with scoring and residual risk register |
| (a)(1)(ii)(B) Risk management | R | RA-3, CA-5 | Supports | Risk register and POA&M with owners and dates |
| (a)(1)(ii)(C) Sanction policy | R | none | Not addressed | No workforce |
| (a)(1)(ii)(D) Information system activity review | R | AU-6, SI-4 | Supports | Weekly KQL review and activity-log alerts |
| (a)(2) Assigned security responsibility | R | PL-2 | Partial | Roles defined in the SSP; one person holds all of them |
| (a)(3)(ii)(A) Authorization and/or supervision | A | AC-2, AC-6 | Partial | Covers identities and scopes; no workforce supervision |
| (a)(3)(ii)(B) Workforce clearance procedure | A | none | Not addressed | No workforce |
| (a)(3)(ii)(C) Termination procedures | A | AC-2 | Partial | Non-person identities are removed by teardown; no procedure for people |
| (a)(4)(ii)(B) Access authorization | A | AC-6, AC-6(1), AC-1 | Supports | Least privilege by policy, approval of elevated roles by System Owner |
| (a)(4)(ii)(C) Access establishment and modification | A | AC-2, AC-6(9), CM-3 | Supports | Access defined in code, changed by approved deployment, logged and alerted |
| (a)(5)(ii)(A) Security reminders | A | none | Not addressed | No workforce |
| (a)(5)(ii)(B) Protection from malicious software | A | none | Not addressed | No anti-malware on zt-app-01 |
| (a)(5)(ii)(C) Log-in monitoring | A | AC-7, AU-6 | Partial | SSH failures on zt-app-01; Entra sign-in logs are not exported |
| (a)(5)(ii)(D) Password management | A | IA-5, IA-5(7) | Supports | No passwords for non-person identities; secrets expire in 90 days |
| (a)(6)(ii) Response and reporting | R | IR-4, IR-8 | Partial | Plan and playbook documented; not exercised (POAM-010) |
| (a)(7)(ii)(A) Data backup plan | R | CP-10 | Partial | Soft delete and purge protection give 7-day recovery; there is no independent backup copy |
| (a)(7)(ii)(B) Disaster recovery plan | R | CP-2, CP-10 | Partial | Contingency plan documented; not tested |
| (a)(7)(ii)(C) Emergency mode operation plan | R | none | Not addressed | |
| (a)(7)(ii)(D) Testing and revision procedures | A | CP-4 | Partial | Procedure written, not executed (POAM-012) |
| (a)(7)(ii)(E) Applications and data criticality analysis | A | CP-2 | Supports | Business impact analysis in the contingency plan |
| (a)(8) Evaluation | R | CA-7, RA-5, CA-5 | Partial | Continuous technical evaluation; the assessment is a self-assessment |
| (b)(1) Business associate contracts | R | SR-3 | Partial | Questionnaire asks about BAA availability; no BAA exists for the lab |

## 164.310 Physical safeguards

| Specification | R/A | SSP controls | Coverage | Notes |
|---|---|---|---|---|
| (a)(1) Facility access controls | A (sub-specs) | none | Not addressed | Azure data centers are the provider's responsibility. zt-app-01 runs on the administrator workstation, which is outside the SSP scope |
| (b) Workstation use | R | none | Not addressed | Administrator workstation out of scope (threat-model assumption) |
| (c) Workstation security | R | none | Not addressed | As above |
| (d)(1) Device and media controls | R/A (sub-specs) | none | Not addressed | No media handling procedures; the zt-app-01 disk is not encrypted by this system |

## 164.312 Technical safeguards

| Specification | R/A | SSP controls | Coverage | Notes |
|---|---|---|---|---|
| (a)(2)(i) Unique user identification | R | IA-2, IA-4, AC-2 | Supports | Every human and workload has its own identity |
| (a)(2)(ii) Emergency access procedure | R | none | Not addressed | No break-glass procedure yet; POAM-005 milestone 2 creates the account |
| (a)(2)(iii) Automatic logoff | A | none | Not addressed | |
| (a)(2)(iv) Encryption and decryption | A | SC-28 | Supports | Secret stored encrypted in Key Vault (provider-managed keys) |
| (b) Audit controls | R | AU-2, AU-12, AU-6, AU-9, AU-11 | Supports | Data-plane and control-plane logging, protected and reviewed |
| (c)(1) Integrity | R | AU-9, CM-3 | Partial | Protects audit records and configuration; there is no ePHI whose integrity to protect |
| (c)(2) Mechanism to authenticate ePHI | A | none | Not addressed | No ePHI |
| (d) Person or entity authentication | R | IA-2, IA-9, IA-5 | Supports | MFA for the administrator; platform-issued tokens for services |
| (e)(2)(i) Integrity controls (transmission) | A | SC-8 | Supports | TLS on provider endpoints (inherited) |
| (e)(2)(ii) Encryption (transmission) | A | SC-8, SC-7 | Partial | TLS to all Azure endpoints; `/secret-check` on the host-only network is plain HTTP (POAM-013) |

## Summary

| Coverage | Count |
|---|---|
| Supports | 12 |
| Partial | 12 |
| Not addressed | 12 |

The gaps cluster in two places: people-related safeguards (sanctions, workforce, training,
emergency access), which a one-person lab cannot meet, and physical safeguards for the on-premises
server. A real deployment would add an organizational HIPAA program and move the workload off a
personal workstation.
