# Plan of Action and Milestones: AIZT-LAB-01

| Field | Value |
|---|---|
| System | Azure IAM Zero Trust Lab (AIZT-LAB-01) |
| Version / date | 1.0 / 2026-12-07 |
| Maintained by | ISSO |
| Machine-readable copy | [`POAM.csv`](POAM.csv) (authoritative; this page explains it) |
| Sources | Lab `threat-model.md` section 6 (RISK-01 to RISK-09), assessment results in [`../assessment/SAP-and-SAR.md`](../assessment/SAP-and-SAR.md) |

## How items are rated and closed

- **Risk rating** uses the residual score from [`../risk/risk-register.csv`](../risk/risk-register.csv):
  likelihood × impact on a 1-3 scale; 1-2 Low, 3-4 Moderate, 6-9 High.
- **Status values:** Open; Open (component not deployed); Risk accepted; Risk accepted with milestones
  open; Closed.
- **Risk accepted** means the System Owner has decided to operate with the weakness, with the
  compensating controls listed, and the item is reviewed at least annually. It does not mean resolved.
- **Closing an item** requires evidence: the control's verify step or test is re-run and its output is
  added to the lab `evidence/<date>/` folder. The row keeps its history; it is not deleted.

## Summary

| Rating | Open | Risk accepted | Total |
|---|---|---|---|
| High | 3 (POAM-002, -005, -008) | 0 | 3 |
| Moderate | 3 (POAM-007, -010, -012) | 2 (POAM-001, -006) | 5 |
| Low | 4 (POAM-004, -009, -011, -013) | 3 (POAM-003, -014, -015) | 7 |

## Items

| ID | Weakness | Controls | Rating | Scheduled completion | Status |
|---|---|---|---|---|---|
| POAM-001 | Vault public endpoint enabled; no Private Endpoint | SC-7 | Moderate | 2027-03-31 | Risk accepted (cost); milestones open |
| POAM-002 | Planned VM may egress to any storage account via the Storage tag | SC-7 | High | 2027-02-28 | Open (component not deployed) |
| POAM-003 | VM extensions allowed for run-command | CM-7 | Low | 2027-03-31 | Risk accepted |
| POAM-004 | No encryption at host on planned VM | SC-28 | Low | 2027-02-28 | Open (component not deployed) |
| POAM-005 | Standing Owner, no PIM or Conditional Access; MFA config not captured | IA-2, AC-6(1) | High | 2027-02-28 | Open |
| POAM-006 | Bearer tokens valid up to about 24 hours | IA-5 | Moderate | 2027-10-28 | Risk accepted (platform) |
| POAM-007 | Passwordless sudo for ztadmin on zt-app-01 | AC-6 | Moderate | 2027-01-31 | Open |
| POAM-008 | Shared NAT address and unfiltered egress on zt-app-01 | SC-7, AU-6 | High | 2027-06-30 | Open |
| POAM-009 | DNS-rebinding race in the SSRF guard | SI-10 | Low | 2027-01-15 | Open |
| POAM-010 | IR tabletop not run; alert delivery not evidenced | IR-4, IR-8, AU-9, SI-4 | Moderate | 2026-12-19 | Open |
| POAM-011 | C6 not recorded; C7/C8 not run | SC-7, AC-6(10) | Low | 2027-02-28 | Open |
| POAM-012 | Contingency plan not exercised | CP-2, CP-4, CP-10 | Moderate | 2027-01-15 | Open |
| POAM-013 | `/secret-check` over plain HTTP on host-only network | SC-8 | Low | 2027-01-31 | Open |
| POAM-014 | Governance documents not approved; one person holds all roles | AC-1, AU-1, CM-1, PL-2 | Low | 2027-12-07 | Risk accepted (lab) |
| POAM-015 | In-guest compliance invisible to Azure Policy | CA-7, CM-6 | Low | 2027-02-28 | Risk accepted; milestone open |

Milestones, detection dates, compensating controls and the linked risk-register entry for each item
are in the CSV.

## Priorities for the next 30 days

1. POAM-010 and POAM-012: both are free and only need time. They turn two "Partially satisfied"
   results into tested ones.
2. POAM-005 milestone 2: move standing Owner off the daily account. Free, and it removes the
   highest-impact path in the attack tree (phished administrator).
3. POAM-008 milestone 1: an egress allow-list on zt-app-01 closes the open exfiltration path for
   the workload that actually runs today.

## Lifecycle

1. A weakness is found (assessment, scan, finding in the lab journal, threat model change).
2. The ISSO adds a row with a new ID, links it to a risk-register entry and to SSP controls.
   `tools/check_consistency.py` fails CI if a control ID does not exist in the SSP.
3. The System Owner decides: remediate (milestones and date) or accept (compensating controls and
   review date).
4. Monthly review: update status and milestones; overdue items are escalated to the System Owner.
5. On remediation, the related SSP statement is updated in `data/controls.json`, the OSCAL file is
   regenerated, and the row is set to Closed with the evidence reference.
