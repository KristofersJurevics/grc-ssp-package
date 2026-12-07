# System Security Plan: <System Name>

| Field | Value |
|---|---|
| System name | |
| Short name | |
| System identifier | |
| Document version | |
| Date | |
| Control baseline | NIST SP 800-53 Rev 5, <Low / Moderate / High> |
| Machine-readable version | `oscal/ssp.json` |
| Operational status | <Operational / Under development / Major modification / Disposition> |
| Authorization | <ATO date and Authorizing Official role, or "None"> |

## 1. Purpose and scope of this plan

## 2. Document control

| Version | Date | Change | Approved by |
|---|---|---|---|
| | | | |

Review triggers:

## 3. System categorization (FIPS 199)

### 3.1 Information types (NIST SP 800-60 Vol. 2)

| Information type | SP 800-60 ID | C (provisional → selected) | I | A |
|---|---|---|---|---|
| | | | | |

Adjustments and justification:

### 3.2 Result

| Security objective | Impact |
|---|---|
| Confidentiality | |
| Integrity | |
| Availability | |
| **Overall (high-water mark)** | |

## 4. System description

### 4.1 Purpose
### 4.2 Environment
### 4.3 System type

## 5. Authorization boundary

Inside the boundary:

Outside the boundary (external services):

Planned components:

```mermaid
flowchart TB
  subgraph AB["Authorization boundary"]
    A[Component]
  end
  EXT[(External service)]
  A -- "DF-01" --> EXT
```

## 6. Data flows

| ID | From → To | Data | Protocol / port | Protection |
|---|---|---|---|---|
| DF-01 | | | | |

## 7. Interconnections and external services

| Service | Provider | Purpose | Connection | Agreement (ISA / MOU / terms) |
|---|---|---|---|---|
| | | | | |

## 8. Ports, protocols and services

| Port | Protocol | Service | Direction | Used by | Notes |
|---|---|---|---|---|---|
| | | | | | |

## 9. Users, roles and privileges

### 9.1 Roles

| Role | Responsibilities |
|---|---|
| System Owner | |
| Authorizing Official | |
| ISSO | |
| System Administrator | |

### 9.2 Users and non-person entities

| User | Type | Privilege | Authorized functions |
|---|---|---|---|
| | | | |

## 10. Inventory

| Component | Type | Version / SKU | Status |
|---|---|---|---|
| | | | |

## 11. Control origination

| Origination | Meaning | Controls |
|---|---|---|
| Inherited | | |
| Shared | | |
| System-specific | | |

## 12. Laws, assumptions and limitations

## 13. Control implementation statements

### <CONTROL-ID> <Control name>

- **Implementation status:** <Implemented / Partially implemented / Planned / Alternative / Not applicable>
- **Control origination:** <System-specific / Shared / Inherited>
- **Responsible role:**

<How the control is implemented in this system: resource names, scopes, settings, query or script names.>

| Component | Implementation |
|---|---|
| | |

**Validation:** <script, test or procedure>

**Evidence:** <evidence ID and path>

## 14. Attachments
