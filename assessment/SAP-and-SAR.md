# Security Assessment Plan and Report: AIZT-LAB-01

| Field | Value |
|---|---|
| System | Azure IAM Zero Trust Lab (AIZT-LAB-01) |
| Assessment type | Initial self-assessment against the SSP control set |
| Assessor | ISSO (self-assessment; not independent) |
| Assessment window | Test execution 2026-10-28 (lab evidence run); document review 2026-12-07 |
| Method reference | NIST SP 800-53A Rev 5 assessment methods: Examine, Interview, Test |
| Source of results | Lab repository commit `4228b2e`, `evidence/2026-10-28/` (hashes in `SHA256SUMS.txt`) |

## Part 1: Security Assessment Plan

### 1.1 Scope

All 41 controls in section 13 of the [SSP](../ssp/SSP.md): the 31 controls of the lab control mapping
and 10 governance controls implemented by this package. Components in scope are those inside the
authorization boundary (SSP section 5). Inherited provider controls are examined only to confirm the
system uses the service as described; provider implementations are not tested.

### 1.2 Methods

| Method | What it means here |
|---|---|
| Examine | Read the Bicep template, compiled ARM, scripts, configuration exports in `evidence/`, and the documents in this package |
| Interview | Question the role holder about the procedure (in this lab, a structured self-interview recorded in the SAR) |
| Test | Run a script or attack scenario and compare observed results with expected results |

### 1.3 Test tools and procedures

| Tool | Procedure | Controls exercised |
|---|---|---|
| `scripts/02-verify.sh` | C1 role count and scope, C2 no privileged roles, C3 vault hardening, C4 secret expiry, C5 logging, C6 manual off-network call, C7 VM exposure, C8 in-VM probes | AC-2, AC-3, AC-6, AC-6(10), AU-2, AU-12, CM-7, CP-10, IA-4, SC-7, SC-28 |
| `scripts/vm/probe.sh` | 1 allowed and 10 forbidden calls with the workload token | AC-3, AC-6, AC-6(10), IA-9, SC-7 |
| `attacks/run-attacks.sh` | Scenarios A01-A08 against zt-app-01 | AC-6, AC-7, AU-12, CM-7, IA-5(7), IA-9, SI-10 |
| `pytest` (43 tests) | Design, hygiene, traceability and SSRF guard tests | SA-11, RA-3, IA-5, IA-5(7), CM-3 |
| Checkov, Gitleaks | IaC and secret scanning in CI | RA-5, IA-5(7) |
| `scripts/03-policy.sh report` | Policy compliance and Defender recommendations | CA-7, CM-6, RA-5 |
| `scripts/04-evidence.sh` | Runs the six KQL queries and packages redacted evidence | AU-6, AU-9, SI-4, AC-6(9) |
| Tabletop | Walk the Key Vault exfiltration playbook in the IR plan | IR-4, IR-8, AU-9 |
| Restore test | Contingency plan section 6 | CP-4, CP-10 |

### 1.4 Rules of engagement

- Tests target only the lab subscription, the lab resource group and zt-app-01.
- Secret values are never displayed; probes print length and a 12-character SHA-256 prefix.
- A failed test stays failed in the record. It becomes a finding and a POA&M item; the re-test is kept
  alongside the original (lab `EVIDENCE_POLICY.md`).

### 1.5 Limitations of this plan

- The assessor and the implementer are the same person. Results are a self-assessment, not an
  independent assessment as required for an authorization decision.
- The 2026-10-28 deployment did not include the optional Azure VM, so C7 and C8 could not run.
  The same probe script was run on zt-app-01 with the Arc identity instead (EVD-013b).

## Part 2: Security Assessment Report

### 2.1 Summary

Most system-specific controls were tested with a positive and a negative case and held. Gaps are
in governance (no approval, no tabletop, no restore test), in the network boundary on the
on-premises side (no egress filtering, shared NAT address), and in privileged access (standing
Owner, no PIM). No result below is stronger than the evidence in the lab repository supports.

### 2.2 Results by control

<!-- BEGIN GENERATED:sar-results -->
<!-- Do not edit: rendered by tools/render_docs.py from data/controls.json -->

| Control | Method | Evidence | Outcome | Result and notes |
|---|---|---|---|---|
| AC-1 | Examine | PKG-POL | Partially satisfied | Policy exists and maps to implemented controls. No approval record. |
| AC-2 | Examine, Test | EVD-004 | Satisfied | C1 PASS: 1 assignment. Test passed in EVD-002. |
| AC-3 | Examine, Test | EVD-005, EVD-007 | Satisfied | C3 PASS. Probes on zt-app-01: read_app_secret 200, read_decoy_secret 403 ForbiddenByRbac. |
| AC-6 | Examine, Test | EVD-004, EVD-007 | Satisfied | C1 and C2 PASS. Attack A01 (insider asks for Arc token) denied; A04 (root) reached one secret only. |
| AC-6(1) | Examine, Test | EVD-004, EVD-010 | Satisfied | Role exports match design. Standing Owner for the administrator remains open in POA&M (POAM-005). |
| AC-6(9) | Examine, Test | EVD-006, EVD-009 | Satisfied | Activity Log export present (EVD-006b); rbac-changes.kql returned results (EVD-009). |
| AC-6(10) | Test | EVD-007 | Satisfied | All forbidden probes denied on zt-app-01. Azure VM path (C8) not executed; see POAM-011. |
| AC-7 | Test | EVD-013 | Satisfied | A06: password not offered, unknown keys refused, source banned. |
| AU-1 | Examine | PKG-POL | Partially satisfied | Policy exists; no approval record. |
| AU-2 | Examine, Test | EVD-006 | Satisfied | C5 PASS: AuditEvent and Activity Log exported. |
| AU-6 | Examine, Test | EVD-009 | Satisfied | EVD-009: reads, 10 denials and new-IP hunt populated. Known limit: replay from the same NAT address is indistinguishable (RISK-08). |
| AU-9 | Examine, Test | EVD-006, EVD-009 | Satisfied | Query ran (EVD-009). Alert firing on a real deletion has not been exercised; included in the IR tabletop (POAM-010). |
| AU-11 | Examine | EVD-001 | Satisfied | Setting present in the template that built EVD-001. Workspace export not captured as separate evidence. |
| AU-12 | Examine, Test | EVD-006, EVD-013 | Satisfied | C5 PASS; A07 produced 6 access_denied audit records (after finding F-007 was fixed). |
| CA-5 | Examine | PKG-POAM | Satisfied | POA&M present; every control ID in it resolves to this SSP (tools/check_consistency.py). |
| CA-7 | Examine | EVD-008, EVD-003 | Satisfied | 7 Key Vault policies compliant; 2 expected non-compliant (RISK-01, RISK-09). |
| CM-1 | Examine | PKG-POL | Partially satisfied | Policy exists; no approval record. |
| CM-2 | Examine, Test | EVD-001 | Satisfied | EVD-001: build and lint clean. |
| CM-3 | Examine, Test | EVD-010, EVD-002 | Satisfied | EVD-010d: deploy ran after human approval. The System Administrator can still deploy directly with 01-deploy.sh; that path is recorded in the Activity Log but not gated. |
| CM-6 | Examine | EVD-008 | Satisfied | EVD-008. In-guest settings on zt-app-01 are not visible to Azure Policy (RISK-09). |
| CM-7 | Examine, Test | EVD-005, EVD-013 | Satisfied | C3 PASS; tests passed; monitor mode recorded in EVD-013 transcripts. |
| CP-2 | Examine | PKG-CP | Partially satisfied | Plan documented; not exercised. |
| CP-4 | Test | PKG-CP | To be executed | Not executed. |
| CP-10 | Examine, Test | EVD-005 | Satisfied | Configuration verified (C3). An actual recovery has not been performed (CP-4). |
| IA-2 | Test, Interview | EVD-011 | Partially satisfied | MFA enforcement observed by behaviour; configuration screenshot not captured. CA/PIM absent (POAM-005). |
| IA-4 | Examine | EVD-004 | Satisfied | C1 PASS. |
| IA-5 | Examine, Test | EVD-002, EVD-010 | Satisfied | EVD-010c empty; C4 PASS (both secrets expire 2027-01-26). |
| IA-5(7) | Examine, Test | EVD-003 | Satisfied | EVD-003 clean; attack A02 found no credential on zt-app-01. |
| IA-9 | Test | EVD-007, EVD-013 | Satisfied | EVD-013b: token 200, read_app_secret 200 with matching hash. |
| IR-4 | Examine, Interview | EVD-009, PKG-IRP | Partially satisfied | Procedures documented; tabletop to be executed (POAM-010). |
| IR-8 | Examine | PKG-IRP | Partially satisfied | Plan documented. |
| PL-2 | Examine | PKG-SSP | Partially satisfied | Document complete and machine-checked; no approval. |
| RA-3 | Examine | EVD-002 | Satisfied | Traceability tests passed in EVD-002. |
| RA-5 | Examine, Test | EVD-003, EVD-012 | Satisfied | Checkov 20 passed, 0 failed; 6 Defender findings, each explained (EVD-012). |
| SA-11 | Test | EVD-002 | Satisfied | 43 passed. |
| SC-7 | Examine, Test | EVD-005, EVD-007 | Partially satisfied | Firewall config verified. internet_egress returned 200 on zt-app-01 (expected: no egress filter on-premises). The 000 result applies to the Azure VM path, which was not executed. C6 manual off-network check not recorded. |
| SC-8 | Examine | EVD-007 | Satisfied | Inherited. Provider attestation not collected for this lab. |
| SC-28 | Examine | EVD-005 | Satisfied | Inherited mechanism; vault configuration verified. |
| SI-4 | Examine, Test | EVD-009 | Satisfied | EVD-009 populated. Alert delivery not recorded as evidence. |
| SI-10 | Test | EVD-013 | Satisfied | A03 found F-005; after the fix A08 blocked 8/8 internal targets. |
| SR-3 | Examine | EVD-002 | Satisfied | Configuration present; test passed. |

Totals: Partially satisfied: 9, Satisfied: 31, To be executed: 1 (of 41).

<!-- END GENERATED:sar-results -->

### 2.3 Deviations from expected results

| Test | Expected | Observed | Disposition |
|---|---|---|---|
| Probe `internet_egress` | `http=000` (NSG denies Internet egress) | `http=200` on zt-app-01 | Expected for the on-prem host, which has no egress filter. The NSG control applies to the planned Azure VM only. RISK-08, POAM-008 |
| Probe `arm_list_rgs` | 403 | 200 with 0 items | Test assumption wrong: ARM filters list results. Probe changed to count items, Owner-escalation probe added (lab finding F-006) |
| Attack A03 SSRF | No access to identity material | `file://` read the Arc challenge key | Finding F-005, fixed; A08 re-test blocked 8/8. Residual DNS-rebinding race: POAM-009 |
| Attack A05 token replay | Works from same NAT address | 200 from the workstation; decoy still 403 | RISK-08 confirmed with data; POAM-008 |
| C6 off-network vault call | `ForbiddenByFirewall` | Not recorded | To be executed; POAM-011 |
| C7, C8 on Azure VM | Pass | Not run (VM not deployed) | To be executed when deployed; POAM-011 |

### 2.4 Findings carried to the POA&M

Every outcome other than "Satisfied" has a POA&M item. See [`poam/POAM.md`](../poam/POAM.md).

### 2.5 Assessor's statement

The results above were produced by the scripts and scenarios named in the SAP on 2026-10-28 and are
reproducible from the lab repository. They are not an independent assessment and do not support an
authorization decision on their own.
