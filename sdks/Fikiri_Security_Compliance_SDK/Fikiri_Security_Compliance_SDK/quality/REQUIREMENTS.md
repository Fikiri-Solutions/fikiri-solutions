# Initial requirement and test matrix
These are internal prototype requirements, not a standards certification matrix.

| ID | Expected outcome | Tests in test_core.py |
|---|---|---|
| R1 | Unknown facts remain unknown; false facts remain declared only; malformed facts rejected | test_unknown, test_false, test_bad_boolean, test_unknown_fact, test_conflicting_facts |
| R2 | Evidence cannot cross tenant, system or build | test_tenant, test_build, test_system |
| R3 | Evidence bytes must match the declared digest | test_tamper, test_missing_blob |
| R4 | Duplicate, future, unknown or wrong-method evidence rejected | test_duplicate, test_future, test_unknown_control, test_method, test_naive_time |
| R5 | Fresh complete methods required; failures override passes and exclusions | test_pass, test_missing, test_stale, test_boundary, test_conflict, test_stale_failure, test_false_with_failure, test_inconclusive, test_all_methods, test_permutation |
| R6 | Legal review cannot be cleared by a synthetic passing assertion | test_legal, test_legal_not_cleared_by_pass |
| R7 | No production approval | test_production_rejected, test_no_approval |
| R8 | Evidence payload excluded from result; invalid JSON rejected | test_no_blob_leak, test_json_duplicates, test_json_nan, test_json_size |
| R9 | Unique starter control identifiers | test_registry_unique |

## Remaining production gates (not passed)
Trusted evidence producers and signature verification, authorization and immutable storage, verified clock and inventory provenance, approved legal mappings, control-specific test specifications, remediation and exception lifecycle, protection of evidence at rest, real integrations and independent end-to-end validation, bounded resource tests, review of existing SDK compatibility, and authorized deployment acceptance. A passing prototype test does not demonstrate client confidentiality, actual tenant isolation, or compliance. The test suite exercises metadata isolation, not an application database.
