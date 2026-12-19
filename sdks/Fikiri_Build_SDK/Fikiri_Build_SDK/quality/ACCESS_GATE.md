# Accounts and permissions
- Matrix: role x resource x read/create/update/delete; explicitly include owner, tenant, group/family, assignment restrictions where relevant.
- Server-side checks on list/detail/write/export, media and signed URL creation; anti-IDOR tests.
- Secure sessions, reset/verification, MFA where warranted; rate limits and audit trails for privileged mutations.
- Validate personal data handling, retention and deletion; segregate test credentials, use least privilege.
