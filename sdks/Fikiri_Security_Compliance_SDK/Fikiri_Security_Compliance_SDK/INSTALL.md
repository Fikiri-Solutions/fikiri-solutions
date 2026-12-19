# Installation and handoff — v0.1.3

This is the packaged general-purpose offline assessment foundation, not a production-approved enforcement engine. All use remains synthetic. See quality/FINAL_RELEASE.md for the actual scope and residual risks. The recommended offline API is security_sdk.assurance; older APIs are retained for laboratory reproduction only.

## Install on macOS or Linux

Extract the source bundle and enter its root directory. Create an isolated Python environment (Python 3.11+; packaging verification used Python 3.13.5):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-deps dist/fikiri_security_compliance_sdk-0.1.3-py3-none-any.whl
python -m security_sdk.demo
python -m unittest discover -s tests -p test_core.py -v
```

The core has no third-party runtime dependency. For the signed **isolated laboratory** path only, reproduce the documented crypto dependency and run the full tests:

```sh
python -m pip install -r requirements-lab.txt
python -m unittest discover -s tests -v
```

The dependency has known later security fixes. Do not deploy the lab pin. Updating and independently verifying the dependency is an outstanding deployment gate. Installation of that dependency requires access to a trusted package source or a separately provisioned wheel; it is not bundled.

## Historical audits

From the source root, with the lab dependency available:

```sh
PYTHONPATH=.:tests python audit/audit.py
PYTHONPATH=.:tests python audit/pilot_v012/sweep.py
python audit/final_mutations.py
```

These historical campaigns deliberately reproduce known legacy weaknesses. Their existing evidence is preserved; the packaging pass reran the 95 unit/regression/security tests, not the separate campaigns.

## Integrity and packaging evidence

From the extracted root before generating additional files:

```sh
shasum -a 256 -c evidence/manifest.sha256
```

The manifest checks consistency, not publisher identity. The pre-packaging manifest and its verification are preserved in evidence/packaging. The packaged wheel was built without network access, installed into a fresh virtual environment with system site packages enabled to reuse the existing laboratory dependency, and tested from a separate working directory against the installed library. The installed path and results are in evidence/packaging. This does not establish a clean-room dependency installation or macOS compatibility. All library source and original tests are byte-for-byte unchanged from the v0.1.3 archive. Packaging-only additions and historical README clarifications do not change the SDK version.
