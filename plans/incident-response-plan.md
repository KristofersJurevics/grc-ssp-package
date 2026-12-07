# Incident Response Plan: AIZT-LAB-01

| Field | Value |
|---|---|
| Version / date | 1.0 / 2026-12-07 |
| Plan owner | Incident Response Lead |
| Approved by | Not approved (lab system) |
| Implements | IR-8; supports IR-4 |
| Related | Lab `docs/incident-runbook.md` (command-level runbook, four scenarios) |
| Test status | Not yet exercised. Tabletop scheduled 2026-12-19 (POAM-010) |

## 1. Purpose and scope

This plan defines how incidents affecting AIZT-LAB-01 are detected, handled and closed. It covers the
Azure resources in `rg-sc500-iam-zt-lab`, the subscription Activity Log export, zt-app-01 and the
`deploy-lab` pipeline. Incidents in Microsoft or GitHub services are handled by those providers; this
plan covers only the system's response to them.

## 2. Roles

| Role | Duties |
|---|---|
| Incident Response Lead | Declares the incident, sets severity, directs containment, owns the record |
| ISSO | Runs queries, preserves evidence, keeps the timeline |
| System Administrator | Executes containment and recovery commands |
| System Owner | Approves actions that cause downtime, decides on external notification |

In this lab one person holds all roles. The plan keeps them separate so the record shows which
decision was taken in which capacity.

## 3. Severity

| Level | Definition | Example | Target to contain |
|---|---|---|---|
| SEV-1 | Confirmed read of the secret by an unauthorized party, or privilege escalation to Owner/User Access Administrator | Secret read from an unknown IP with the workload identity | 1 hour |
| SEV-2 | Attempted access or tampering that controls blocked, with signs of a compromised identity | Workload identity denied on the decoy secret outside a test window | 4 hours |
| SEV-3 | Suspicious activity with a likely benign cause | Policy drift, single failed SSH source | 1 business day |

## 4. Detection sources

| Source | Mechanism |
|---|---|
| Activity-log alerts `sc500-alert-*` | Email on role assignment write/delete, vault write/delete, diagnostic setting delete |
| KQL queries in lab `queries/` | Run weekly and after alerts (Audit and Accountability policy 4.8) |
| zt-app-01 host logs | `ausearch -k access_denied`, `fail2ban-client status sshd`, `journalctl -u zt-app` |
| Azure Policy / Defender | Monthly review, or on alert |

## 5. Phases

1. **Detect and analyze.** Confirm the signal, scope the affected identities and resources, assign severity.
2. **Contain.** Remove access first, then preserve evidence. Speed beats completeness for SEV-1.
3. **Eradicate.** Remove the attacker's foothold and invalidate anything they could have copied.
4. **Recover.** Redeploy from the baseline, re-verify, watch for recurrence.
5. **Post-incident.** Lessons learned within five working days; update the threat model, the SSP
   statement, detections and the POA&M.

Evidence handling: query results and command output are saved under `.state/` during the incident
and redacted into `evidence/<date>/` with SHA-256 hashes afterwards. Nothing is edited after capture.

## 6. Playbook PB-01: Key Vault secret exfiltration attempt

**Threats:** T02 (token theft and replay), T03 (enumeration of other secrets), T04 (privilege
escalation to reach the secret), T07 (blinding the logs first). **Controls exercised:** AU-6, SI-4,
AC-6, SC-7, IR-4.

### 6.1 Triggers

| Signal | Query or alert | What it suggests |
|---|---|---|
| A | `kv-denied-access.kql`: 403 from a workload identity on `unrelated-team-secret`, `SecretList`, `SecretSet` or `SecretDelete` outside a test window | Code running as the workload is exploring the vault (compromised workload) |
| B | `kv-access-from-unexpected-network.kql`: `SecretGet` on `app-db-password` from an IP not seen for that identity in the previous 7 days | Token replay from attacker infrastructure |
| C | `kv-secret-reads-by-identity.kql`: `app-db-password` read by an identity other than the workload identities, or at an unusual volume | Another principal has been granted access, or the administrator account is misused |
| D | Alert on `Microsoft.Authorization/roleAssignments/write`, confirmed with `rbac-changes.kql` | Attacker granting itself a role on the vault or secret |
| E | Alert on `Microsoft.Insights/diagnosticSettings/delete`, or `logging-and-vault-tampering.kql` | Attacker removing visibility before acting |

Signal A alone is SEV-2. B, C or D with a successful read is SEV-1. E is SEV-1 until proven benign,
because the logs for the window after it may be missing.

### 6.2 Analyze (target: 30 minutes)

```bash
source .state/env.sh
VAULT=$OUT_keyVaultName; WS=$OUT_workspaceCustomerId; MI=$OUT_identityPrincipalId; RG=rg-sc500-iam-zt-lab
for q in kv-secret-reads-by-identity kv-denied-access kv-access-from-unexpected-network rbac-changes logging-and-vault-tampering; do
  az monitor log-analytics query -w "$WS" --timespan P2D -o table --analytics-query "$(cat queries/$q.kql)"
done
```

Single timeline across data plane and control plane:

```kql
let window = 2d;
union
  (AzureDiagnostics
   | where TimeGenerated > ago(window) and ResourceProvider == "MICROSOFT.KEYVAULT" and Category == "AuditEvent"
   | project TimeGenerated, Plane = "data", Who = identity_claim_oid_g, FromIP = CallerIPAddress,
             What = OperationName, Target = id_s, Result = tostring(httpStatusCode_d)),
  (AzureActivity
   | where TimeGenerated > ago(window) and ResourceGroup =~ "rg-sc500-iam-zt-lab"
   | project TimeGenerated, Plane = "control", Who = Caller, FromIP = CallerIpAddress,
             What = OperationNameValue, Target = _ResourceId, Result = ActivityStatusValue)
| order by TimeGenerated asc
```

Questions to answer and record:

1. Which object ID made the calls? The zt-app-01 Arc identity, `sc500-mi-<suffix>`, the administrator,
   the pipeline, or something else?
2. From which IP? Is it the allow-listed address? Remember RISK-08: a replay from another device
   behind the same NAT address looks identical to the workload. If the identity is the workload and
   the IP is the home address, check zt-app-01 itself (`journalctl -u zt-app`, `ausearch`) before
   concluding it was the workload.
3. Did any read of `app-db-password` succeed (200)? If yes, treat the value as disclosed.
4. Did a role assignment change precede the reads? Who created it (`createdBy`)?
5. Is there a gap in AuditEvent data? If so, use the platform Activity Log, which is retained for 90
   days independent of the export: `az monitor activity-log list -g "$RG" --offset 7d`.

### 6.3 Contain (SEV-1 target: 1 hour)

In this order:

```bash
# 1. Cut the identity off from the secret
az role assignment delete --assignee "$MI" --role "Key Vault Secrets User" \
  --scope "$OUT_keyVaultId/secrets/$OUT_appSecretName"
#    (for the Arc identity, use its principal ID from: az resource show -g $RG -n zt-app-01
#     --resource-type Microsoft.HybridCompute/machines --query identity.principalId -o tsv)

# 2. Disable the current secret version so a copied value stops working wherever it is checked
az keyvault secret set-attributes --vault-name "$VAULT" -n "$OUT_appSecretName" --enabled false

# 3. Remove any unexpected role assignment found in 6.2
az role assignment delete --ids <assignment-id>

# 4. Confirm the vault firewall holds only the expected rule
az keyvault network-rule list -n "$VAULT"

# 5. If the pipeline identity is involved, remove its federation
az ad app federated-credential delete --id "$GH_APP_ID" --federated-credential-id github-lab-environment

# 6. If zt-app-01 is suspected, stop the service and block egress (keeps the disk for analysis)
ssh ... ztadmin@192.168.56.10 "sudo systemctl stop zt-app && sudo ufw default deny outgoing"
```

If diagnostic settings were deleted (signal E), restore them before anything else is changed:
`./scripts/01-deploy.sh` redeploys `kv-audit-to-law` from the baseline.

### 6.4 Eradicate

- Rotate the secret and the real credential it represents. Redeploying `infra/main.bicep` generates a
  new value for `app-db-password`; the downstream system must also change the matching password.
- Find how the identity was misused: code on zt-app-01 (`ausearch`, `journalctl`, package changes),
  pipeline runs in the period, administrator sign-ins.
- Rebuild zt-app-01 from `local-lab/create-vm.ps1` and cloud-init if any code execution as `ztapp` or
  root is confirmed. Do not reuse the old Arc machine resource.

### 6.5 Recover

```bash
./scripts/01-deploy.sh          # restores role assignments and diagnostic settings from the baseline
./scripts/02-verify.sh          # C1-C5 must pass
```

Then confirm zt-app serves the new hash on `/secret-check`, and watch
`kv-access-from-unexpected-network.kql` and `kv-denied-access.kql` daily for 7 days.

### 6.6 Close

Record in the lessons-learned table below: time to detect, time to contain, which control held,
which did not, threat-model rows to change, new detection or test added, POA&M items opened.

## 7. Communication

| Audience | When | Channel |
|---|---|---|
| System Owner | SEV-1 and SEV-2 at declaration | Direct |
| Downstream data-store owner | Any SEV-1 where the secret may be disclosed | Direct, with rotation request |
| External parties | Not applicable: synthetic data. If the system held regulated data, the System Owner would assess notification duties (for ePHI, 45 CFR 164.400-414) | |

## 8. Lessons-learned record

| Field | Entry |
|---|---|
| Incident ID and severity | |
| Timeline (UTC) | |
| Detection source and time to detect | |
| Time to contain | |
| Controls that held / failed | |
| Threat-model and SSP updates | |
| New detections or tests | |
| POA&M items opened | |

## 9. Testing and maintenance

The plan is tested annually by tabletop and by one live drill (delete and restore a diagnostic
setting in the lab and measure time to alert). It is updated after each test, each incident and each
change to detections.
