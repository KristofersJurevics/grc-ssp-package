# Third-Party Risk Questionnaire (SIG-lite style)

| Field | Value |
|---|---|
| Version | 1.0 / 2026-12-07 |
| Owner | ISSO |
| Supports | SR-3 |
| Blank copy | [`../templates/third-party-risk-questionnaire-template.md`](../templates/third-party-risk-questionnaire-template.md) |

This is a short questionnaire in the spirit of the Shared Assessments SIG Lite. It is not the SIG and
does not reuse its question text. It is sized for a vendor whose service sits in the path of
credentials or audit data.

## Part A: Vendors in scope for AIZT-LAB-01

Tier sets how much assurance is requested. Tier 1: vendor processes credentials or audit records
for the system. Tier 2: vendor supplies software that runs inside the boundary. Tier 3: no access to
system data.

| Vendor / service | What it does for the system | Data it can see | Tier | Assurance to request | Status |
|---|---|---|---|---|---|
| Microsoft (Entra ID, Azure Key Vault, Azure Monitor, Azure Arc, Azure Policy) | Identity, secret storage, logging, hybrid identity | Secret values, tokens, audit records | 1 | Current SOC 2 Type 2 and ISO/IEC 27001 certificate from the provider's trust portal; shared-responsibility documentation | Not collected for the lab |
| GitHub (repository, Actions, OIDC issuer) | Source, CI/CD, issues the OIDC token the pipeline trades for Azure access | Code (public), workflow logs, OIDC tokens | 1 | SOC 2 Type 2 report; OIDC token claim documentation | Not collected for the lab |
| Canonical (Ubuntu image and archive) | OS for zt-app-01 and its security updates | None directly; code runs as root on the server | 2 | Signed images and archive (verified by SHA-256 and GPG at import); security notice process | Image signature verified at build |
| Oracle (VirtualBox) | Hypervisor for zt-app-01 on the administrator workstation | Full access to the VM | 2 | Vendor security advisories; installer signature | Not assessed |
| GitHub Marketplace actions (`actions/*`, `azure/login`, `gitleaks/gitleaks-action`, `github/codeql-action`) | Run inside workflows | Workflow token, OIDC token in the deploy job | 2 | Pinned versions, Dependabot updates, publisher verification | Dependabot enabled |

Answers in Part B are requested from the vendor. For the cloud providers, they are normally
satisfied by their published reports; this package does not record answers on their behalf.

## Part B: Questionnaire

Answer each question Yes, No or N/A, with a short explanation and the document that supports it.

### B1. Governance and assurance

| # | Question | Evidence requested |
|---|---|---|
| B1.1 | Do you hold a current independent attestation (SOC 2 Type 2, ISO/IEC 27001, FedRAMP) covering the service we use? | Report or certificate, scope statement |
| B1.2 | Does the attestation scope include the regions and service components we use? | Scope section |
| B1.3 | Were there exceptions or qualified opinions in the most recent report? How were they remediated? | Management response |
| B1.4 | Who is our security contact, and how do you notify customers of security issues? | Contact and process |

### B2. Access control and identity

| # | Question | Evidence requested |
|---|---|---|
| B2.1 | Is administrative access by your staff to customer data restricted, approved per request and logged? | Policy summary, customer lockbox or equivalent |
| B2.2 | Is MFA required for all of your staff with production access? | Policy |
| B2.3 | Can we restrict and audit access to our data with our own identities and roles? | Product documentation |
| B2.4 | Do you support workload identity federation or managed identities so we hold no long-lived secrets? | Product documentation |

### B3. Data protection

| # | Question | Evidence requested |
|---|---|---|
| B3.1 | Is customer data encrypted in transit (TLS 1.2 or later) and at rest? Who manages the keys? | Documentation |
| B3.2 | In which countries is our data stored and processed? | Data residency statement |
| B3.3 | Is deleted data recoverable for a period, and is it irreversibly destroyed afterwards? | Retention and deletion documentation |
| B3.4 | Will you sign a business associate agreement if the data includes ePHI? | BAA availability |

### B4. Logging and monitoring

| # | Question | Evidence requested |
|---|---|---|
| B4.1 | Do you provide customer-accessible logs of access to our resources, including by your own staff? | Log documentation |
| B4.2 | How long are platform logs available to us, and can we export them? | Retention documentation |

### B5. Incident response

| # | Question | Evidence requested |
|---|---|---|
| B5.1 | What is your contractual notification time for a security incident affecting our data? | Contract clause |
| B5.2 | Do you test your incident response plan at least annually? | Attestation coverage |

### B6. Resilience

| # | Question | Evidence requested |
|---|---|---|
| B6.1 | What availability commitment applies to the service? | SLA |
| B6.2 | Is the business continuity plan tested at least annually? | Attestation coverage |

### B7. Software supply chain

| # | Question | Evidence requested |
|---|---|---|
| B7.1 | Are releases signed, and do you publish checksums? | Signing documentation |
| B7.2 | Do you publish security advisories with fixed versions? | Advisory feed |
| B7.3 | Do you have a vulnerability disclosure program? | Policy |

### B8. Subprocessors

| # | Question | Evidence requested |
|---|---|---|
| B8.1 | Which subprocessors can access our data, and how are we told about changes? | Subprocessor list |

## Part C: Scoring and decision

| Result | Rule | Decision |
|---|---|---|
| Acceptable | All B1 and B2 answers Yes with evidence; no open high-severity exception | Approve; review annually |
| Acceptable with conditions | Gaps with compensating controls on our side | Approve with POA&M entry and review in 6 months |
| Not acceptable | No independent assurance for a Tier 1 vendor, or unresolved exception affecting our data | Do not onboard; find an alternative |
