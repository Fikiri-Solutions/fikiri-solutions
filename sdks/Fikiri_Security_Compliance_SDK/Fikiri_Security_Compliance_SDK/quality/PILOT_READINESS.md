# Fikiri internal pilot acceptance contract (proposed, not approved)

Scope: owned Fikiri staging environment first, with synthetic data and separate credentials. No live access or deployment authorized. The current SDK is an offline assessment library, not a WAF, IAM, SIEM, or compliance certification engine. A public marketing site is not a representative test of a multi-tenant CRM, payments, or healthcare. Add an isolated representative service with API, database, roles, file handling and workers before claiming those properties.

## Release gates
All mandatory gates must have named owners, actual artifacts, dates, deployed version, scope, expected and observed outcomes, and reviewer. Unknown or missing evidence blocks relevant release. No critical/high exploitable unresolved findings; medium/low findings require documented risk acceptance, owner and expiry. No exceptions to mandatory legal obligations. These are proposed internal criteria, not regulatory thresholds.

| Gate | Acceptance | Current status |
|---|---|---|
| Scope and inventory | Approved asset/data flows, vendors, authorization and threat model | Unassessed |
| Build | All mandatory regression/adversarial tests pass; critical mutations killed; pinned dependencies, SBOM and current vulnerability review | Partial lab only |
| Trust | Controlled key custody, revocation, trusted execution, authenticated policy, externally protected state/clock and recovery | Partial lab only |
| App | Applicable OWASP ASVS 5 requirements tested, target role/resource matrix including negative access, API/file/job paths | Unassessed |
| Data | Synthetic-to-real transition approved; retention, deletion, encryption, secret and log handling verified | Unassessed |
| Operations | Alerts reach owner; failure injection; rollback and restore verified; RTO/RPO approved and measured | Unassessed |
| Performance | Measure expected peak and proposed 2x peak for 30 min; no invariant violations; latency/error/resource budgets defined from target SLO; test saturation and recovery | Unassessed |
| Compliance | Applicable obligations mapped to exact authoritative text, owner, examine/interview/test evidence and qualified review where necessary | Unassessed |
| Pilot | Approved change window, rollback, read-only observation first, no customer data, documented exit review | Not authorized |

Suggested operating observation: 30 days after controlled pilot with weekly evidence review; duration is a proposed planning parameter, not assurance or a compliance period. A successful pilot does not qualify other environments.

## Enterprise procurement readiness
Maintain scope/architecture and data flow diagrams; control matrix and assessment reports; vulnerability remediation and disclosure procedures; access and employee lifecycle; incident response and notification process; vendor/subprocessor register and shared responsibility; backup/restore evidence; accurate privacy notice and applicable DPA/BAA; retention and deletion schedules; business continuity; security contact and customer questionnaire responses. For each question report implemented/verified, partial, not assessed, not applicable with justification, or external dependency. Do not claim SOC 2 examination, ISO certification, PCI validation, or legal compliance based on internal testing. Independent assurance and specialist legal review remain necessary when required by law, contract or customer procurement.

References: https://csrc.nist.gov/pubs/sp/800/53/a/r5/final ; https://owasp.org/projects/asvs/ ; https://www.cisa.gov/securebydesign . Informative references; not a full requirement mapping.
