# Security policy

## Reporting a vulnerability

Please report security problems privately through GitHub Security Advisories:
[open a private report](https://github.com/Saivignesh-1177/grc-ssp-package/security/advisories/new)
(Security tab, then "Report a vulnerability"). Do not open a public issue for a suspected vulnerability.

A useful report has the commit or release you tested, the steps or input file that reproduce the problem,
and what you observed.

## Scope

This repository is a System Security Plan package with generated OSCAL. It is a portfolio project, not a hosted service.

In scope:

- The generators and checks in `tools/`.
- Sensitive data published by mistake in any document, such as a secret, token, tenant or subscription identifier.

Out of scope:

- A control statement that is wrong or overstated is not a vulnerability. Please open an ordinary issue for it.
- The Azure lab the plan describes lives in its own repository and has its own security policy.

## What to expect

- An acknowledgement within 5 business days.
- A first assessment within 14 days, with a severity and a plan.
- A fix, or a written decision to accept the risk, published as a GitHub Security Advisory. You are credited
  unless you ask not to be.

Only the `main` branch and the latest release are supported. There is no bug bounty.
