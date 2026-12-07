# GRC SSP Package: Azure IAM Zero Trust Lab

[![ci](https://github.com/Saivignesh-1177/grc-ssp-package/actions/workflows/ci.yml/badge.svg)](https://github.com/Saivignesh-1177/grc-ssp-package/actions/workflows/ci.yml) [![license](https://img.shields.io/github/license/Saivignesh-1177/grc-ssp-package)](LICENSE)

A System Security Plan and its supporting documents, written for a system that actually exists:
my [Azure IAM Zero Trust Lab](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab).
Every control statement names the resource, scope, query or script that implements it and links to
the evidence file that proves it.

## The problem

Most SSPs I have read are copied from a template and edited until the control text sounds right. They
say "the organization employs least privilege" without naming a role, a scope or a test. They drift
from the system the day after they are approved, because nothing connects a sentence in the plan to
the configuration it describes. An assessor then has to rediscover the system from scratch.

I wanted the opposite: a plan where each statement can be checked against code and evidence, where
the machine-readable version (OSCAL) is generated from the same data as the prose, and where CI fails
if the two drift apart or if a POA&M item cites a control the plan does not contain.

## What's in the package

| Path | What it is |
|---|---|
| [`ssp/SSP.md`](ssp/SSP.md) | The SSP: identifier, FIPS 199 categorization, boundary diagram, data flows, ports and services, roles, inventory, inherited/shared/system-specific origination, 41 control statements |
| [`oscal/ssp.json`](oscal/ssp.json) | The same SSP as an OSCAL 1.1.2 `system-security-plan` (generated, do not edit) |
| [`data/controls.json`](data/controls.json) | Single source for the control catalog, components, roles and evidence index |
| [`data/lab-control-mapping.csv`](data/lab-control-mapping.csv) | The lab's control mapping, copied verbatim at lab commit `4228b2e` |
| [`poam/`](poam) | POA&M (CSV is authoritative, Markdown explains it): 15 items |
| [`risk/risk-register.csv`](risk/risk-register.csv) | 12 risks in cause, event, consequence form with inherent and residual scores |
| [`policies/`](policies) | Access Control, Audit and Accountability, Configuration Management |
| [`plans/incident-response-plan.md`](plans/incident-response-plan.md) | IR plan with a Key Vault secret exfiltration playbook built on the lab's KQL |
| [`plans/contingency-plan.md`](plans/contingency-plan.md) | BIA with RTO/RPO targets and a restore test procedure |
| [`assessment/SAP-and-SAR.md`](assessment/SAP-and-SAR.md) | Assessment plan and report: method per control, results from the lab's evidence run |
| [`crosswalk/hipaa-security-rule.md`](crosswalk/hipaa-security-rule.md) | Implemented controls mapped to 45 CFR 164.308/310/312, gaps included |
| [`vendor/third-party-risk-questionnaire.md`](vendor/third-party-risk-questionnaire.md) | SIG-lite style questionnaire and vendor tiering for this system |
| [`templates/`](templates) | Blank versions of every artifact above |
| [`tools/`](tools) | Generators and checks (Python 3 standard library only) |
| [`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md) | How I would walk an interviewer or auditor through this, plus exercises |

## How the documents trace to code and evidence

Each control follows the same chain: **control → implementation in the lab → validation → evidence
file**. One example, AC-6 Least Privilege:

| Step | Where |
|---|---|
| Control statement | [SSP section 13, AC-6](ssp/SSP.md#ac-6-least-privilege) |
| Implementation | Role assignment `workloadSecretReader` in lab `infra/main.bicep`, scope `.../secrets/app-db-password` |
| Validation | Lab `scripts/02-verify.sh` checks C1 and C2; test `test_workload_role_is_scoped_to_a_single_secret` |
| Evidence | Lab `evidence/2026-10-28/EVD-004-workload-role-assignments.json`, `EVD-013b-arc-server-probes.txt` |
| Assessment result | [SAR row AC-6](assessment/SAP-and-SAR.md) |
| Residual risk | None open for AC-6 on the workload; related admin-side risk in POAM-005 |

Evidence links in the SSP and OSCAL point at the lab repository pinned to commit
`4228b2e024690c520c5f317aac56666e8805a142`, so they keep pointing at the files that were assessed.

How the pieces are generated:

```
data/lab-control-mapping.csv ──(derived, checked)──▶ data/controls.json
                                                       │
                     tools/build_oscal.py ◀────────────┤────────────▶ tools/render_docs.py
                              │                                            │
                       oscal/ssp.json                    ssp/SSP.md §11, §13 and the SAR results table
```

Continuous evidence for these controls is produced by a sibling project, `control-evidence-engine`.
This package is the plan; that project keeps the evidence fresh.

## Regenerate and check

```bash
python3 tools/build_oscal.py        # data/controls.json -> oscal/ssp.json
python3 tools/render_docs.py        # data/controls.json -> generated sections of SSP.md and SAR
python3 tools/check_oscal.py        # required OSCAL fields, references, every CSV control present
python3 tools/check_consistency.py  # control IDs in POA&M/policies/plans exist; CSV agreement; risk math
python3 tools/check_links.py        # relative Markdown links resolve
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs all five and fails if regenerating
changes `oscal/ssp.json` or the rendered Markdown, so a stale generated file cannot be merged.

To change a control, edit `data/controls.json`, run the two generators, and commit the data and the
generated files together.

## Numbers

| | |
|---|---|
| Controls in the SSP | 41: all 31 rows of the lab CSV plus 10 governance controls this package implements (AC-1, AU-1, AU-11, CA-5, CM-1, CM-3, CP-2, CP-4, IR-8, PL-2) |
| Assessment outcomes | 31 Satisfied, 9 Partially satisfied, 1 To be executed |
| FIPS 199 | Moderate (C Moderate, I Moderate, A Low) |
| POA&M | 15 items: 3 High, 5 Moderate, 7 Low |

The lab README says "29 controls"; its CSV has 31 rows. This package follows the CSV.

## Limitations

- **It is a lab, not an authorized system.** There is no Authorizing Official and no ATO. Approval
  fields say so rather than being left blank.
- **One person holds every role.** Separation of duties between identities is enforced by RBAC;
  separation between people is not possible here, and the plan says so.
- **Self-assessment.** The SAR reports results produced by the lab's own scripts on 2026-10-28. It is
  not an independent assessment. Where a test was not run, the SAR says "To be executed" or "Not
  recorded" rather than assuming a pass.
- **Tailored, not a full baseline.** The OSCAL file imports the NIST 800-53 Rev 5 Moderate profile,
  but only 41 controls are implemented. The rest of the baseline is not addressed.
- **OSCAL validation is structural.** `check_oscal.py` checks the fields the OSCAL 1.1 SSP model
  requires and internal references. I did not run the official NIST JSON schema against the file,
  because the check runs offline with the standard library only. Running it through `oscal-cli` or a
  JSON Schema validator is the next step before anyone relies on the file.
- **Inherited controls are described, not attested.** I did not review Microsoft's or GitHub's
  authorization packages or SOC reports for this lab.
- **Mappings are informational.** The HIPAA crosswalk shows what the controls would support; the lab
  holds no ePHI and no compliance claim is made.
- **SP 800-60 provisional impact values** are taken from SP 800-60 Vol. 2 Rev 1 and should be
  rechecked against the current revision before reuse.
- No personal data is included. People are referred to by role title only.
