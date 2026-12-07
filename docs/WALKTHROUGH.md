# Walkthrough

My notes for presenting this package: how it is organised, the questions I expect from a GRC
interviewer or an auditor, and three exercises that keep the skills sharp.

## 1. How the package is organised

I think of it in three layers.

1. **Source data.** `data/lab-control-mapping.csv` is the lab's own control mapping, copied unchanged.
   `data/controls.json` extends it: for each control it holds status, origination, responsible role,
   the implementation statement, per-component detail, validation, evidence IDs and the assessment
   outcome. Ten governance controls that the lab CSV does not contain (policies, plans, POA&M) are
   added there and marked `"source": "package"`.
2. **Generated artifacts.** `tools/build_oscal.py` turns the data into `oscal/ssp.json`.
   `tools/render_docs.py` writes the control statements (SSP section 13), the origination table
   (section 11) and the SAR results table. I never edit those blocks by hand.
3. **Hand-written documents.** The rest of the SSP (categorization, boundary, data flows, ports),
   the POA&M, risk register, policies, plans, crosswalk and vendor questionnaire.

The checks hold the layers together. `check_consistency.py` is the one I would show first: it fails if
a policy cites a control that is not in the SSP, if the data disagrees with the lab CSV, if a POA&M
rating does not match its risk-register score, or if a control assessed as anything other than
"Satisfied" has no open POA&M item.

Reading order for a reviewer: README, SSP sections 3 and 5, one control in section 13 (AC-6 is the
best example), its row in the SAR, then the POA&M.

## 2. Questions I expect, and my answers

### Q1. How did you choose the impact level?

I started from the information types, not the system. Using SP 800-60 Vol. 2 I picked three:
Information Security (C.3.5.5) for the secret and the access configuration, System and Network
Monitoring (C.3.5.8) for the logs, and Lifecycle/Change Management (C.3.5.2) for the code and pipeline.
I accepted the provisional values except one: confidentiality of Information Security goes from Low to
Moderate, because the secret is an authenticator for a downstream data store, and SP 800-60 Vol. 1
calls out authentication information as a reason to adjust. The high-water mark is C Moderate, I
Moderate, A Low, so Moderate overall.

I did not go to High because the data is synthetic and an outage harms nothing beyond the lab. I
wrote down the condition that would change that: if the downstream store held ePHI for many people,
confidentiality should be reassessed at High. `check_oscal.py` also checks that the system-level impact
equals the high-water mark of the information types, so the two cannot disagree silently.

### Q2. What is the difference between your inherited, shared and system-specific controls?

Inherited means the provider does all of it and the system only consumes it: SC-8, TLS on Azure
endpoints. Shared means the provider supplies the mechanism and I configure, scope or review it.
AC-3 is a good example: Azure enforces RBAC on every Key Vault call, but whether the workload can read
one secret or the whole vault is my role assignment. System-specific means the system does it alone,
like the secret-scoped role assignment itself (AC-6) or the SSRF guard (SI-10).

The part people get wrong is assuming inheritance follows the cloud. Physical protection is inherited
for the Azure resources, but zt-app-01 runs on my workstation, so nothing is inherited for it, and the
SSP says that rather than claiming PE controls by default. I also did not review Microsoft's
authorization package, so the plan describes inherited controls instead of attesting to them.

### Q3. How would you keep the SSP current?

By making drift fail a build. The control statements live in one data file; the OSCAL file and the
Markdown statements are generated from it, and CI regenerates both and fails if the committed copies
differ. The lab repository already fails its own build if a threat loses its control. The remaining
gap is between the plan and the deployed configuration: that is what the sibling
`control-evidence-engine` project is for, producing fresh evidence on a schedule so a statement like
"the workload has exactly one role assignment" is re-proven, not remembered.

Process triggers are in SSP section 2: any change to `infra/`, the workflows, the cloud-init file or the
lab's control mapping means an SSP review, plus an annual review.

### Q4. Walk me through the POA&M lifecycle.

A weakness comes from four places: the assessment, a scan, a finding in the lab journal, or the threat
model's residual risks. I add a row with a control, a rating taken from the risk register's residual
score, milestones with dates, a responsible role and compensating controls. The System Owner then
decides: remediate, or accept. Accepted is not closed; the item keeps a review date. Monthly I update
status and escalate anything overdue. An item closes only when the verify step or test is re-run and the
output is stored as evidence; then the SSP statement changes in `controls.json`, the OSCAL is
regenerated, and the row is marked Closed, not deleted.

Concrete example: POAM-008 (shared NAT address, unfiltered egress) came from RISK-08 and was confirmed
by attack A05, where a token replayed from my workstation read the secret. Milestone 1 is a free egress
allow-list on the server; milestone 2 is a dedicated egress address or VPN with a Private Endpoint.

### Q5. Why OSCAL, and how much do you trust your file?

OSCAL makes the SSP data instead of a document. An assessor's tool can read which controls are
implemented, by which component, with which evidence, and diff two versions of the plan. FedRAMP
accepts OSCAL submissions, so it is also where the field is going.

On trust: I generate it deterministically (UUIDv5 from stable names, timestamp from the data), and
`check_oscal.py` checks required fields, valid enumerations, that every component and evidence
reference resolves, and that every CSV control has an implemented requirement. I have **not** run the
official NIST schema against it, because the tooling here is offline and standard-library only. I say
that in the README; running `oscal-cli` validation is the next step.

## 3. Exercises

### Exercise 1: Add SI-2 Flaw Remediation end to end

zt-app-01 runs `unattended-upgrades`, which the lab's `local-lab/README.md` maps to SI-2, but SI-2 is
not in the lab's control CSV or in this SSP.

1. Decide status and origination. Is it fully implemented when Azure cannot see the patch state?
2. Add an entry to `data/controls.json` with statement, components, validation, evidence and outcome.
3. Run the two generators and the checks.
4. Link the visibility gap to the existing POA&M item, or open a new one.

Hints: the evidence is the on-box check in the EVD-013 transcripts; RISK-09 and POAM-015 describe why
Azure Policy reports the server as non-compliant. Because SI-2 is not in the lab CSV, mark the
source as `package` and say why in the statement, as AU-11 and CM-3 do. `check_consistency.py` will
tell you if the outcome is not "Satisfied" and no POA&M item covers it.

### Exercise 2: Close POAM-012 by running the restore test

1. Run the restore test in `plans/contingency-plan.md` section 6 against the lab.
2. Store the outputs as a new evidence ID in the lab repository.
3. Update CP-4 (status, outcome, result, evidence), CP-2 and CP-10 in `controls.json`, regenerate, and
   set POAM-012 to Closed with the evidence reference.
4. Replace the RTO targets in the BIA with measured values.

Hints: watch step T1.6, whether the secret-scoped role assignment survives delete and recover. If it
does not, that is a new finding, and the contingency plan needs a redeploy step. Add the evidence to
the `evidence` map in `controls.json` before referencing it, or `check_oscal.py` will fail on the
unresolved link.

### Exercise 3: Recategorize for ePHI

Assume the downstream data store now holds ePHI for 50,000 patients.

1. Re-score the Information Security type. Does confidentiality go to High? Does integrity?
2. Change the categorization in `controls.json` and rebuild. What does `check_oscal.py` say if the
   system-level impact no longer matches the information types?
3. Which import profile would you point at, and roughly which control families would you now have to
   add to the plan?
4. Which HIPAA crosswalk rows move from informational to required work?

Hints: the impact level drives the baseline, so a change to High pulls in the High profile and
enhancements the lab does not have (PIM-style privileged access, a Private Endpoint, independent
assessment). Start the answer to step 4 with the "Not addressed" rows in the crosswalk, especially
emergency access and the physical safeguards for the on-premises server.
