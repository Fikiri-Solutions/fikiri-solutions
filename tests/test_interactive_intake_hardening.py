"""Release-candidate checks for interactive intake trust, replay, and packaging."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "f" / "interactive_intake" / "handle_event.py"
BUILDER = (
    ROOT
    / "sdks"
    / "Fikiri_Automation_SDK"
    / "Fikiri_Automation_SDK"
    / "deployment"
    / "build_interactive_intake_bundle.py"
)


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    monkeypatch.setenv("FIKIRI_AUTOMATION_LAB_DIR", str(tmp_path))
    return _load(BUNDLE, "interactive_intake_handle_event")


def _event(**fields):
    payload = {
        "client_id": "synthetic",
        "profile_id": "generic_lead",
        "channel": "web",
        "contact_key": "web:harden-1",
    }
    payload.update(fields)
    return payload


def test_bundle_matches_canonical_sdk_modules():
    builder = _load(BUILDER, "build_interactive_intake_bundle")
    builder.main(["--check"])


def test_bundle_rejects_missing_client_and_untrusted_fields(bundle, tmp_path):
    missing = bundle.main(
        {
            "event_id": "no-client",
            "profile_id": "generic_lead",
            "channel": "web",
            "contact_key": "web:harden-1",
            "fields": {"name": "Jordan Mitchell"},
        }
    )
    assert missing["accepted"] is False
    assert missing["reason"] == "client_id required"
    rejected = bundle.main(_event(event_id="bad-path", store_path=str(tmp_path / "escape.db")))
    assert rejected["reason"] == "untrusted_parameter"
    assert not (tmp_path / "escape.db").exists()
    clock = bundle.main(_event(event_id="bad-now", now=1000))
    assert clock["reason"] == "untrusted_parameter"


def test_bundle_persists_across_reload_and_suppresses_stale_duplicate_prompt(bundle, tmp_path):
    first = bundle.main(
        _event(event_id="h1", fields={"name": "Jordan Mitchell"})
    )
    assert first["status"] == "needs_info"
    reloaded = _load(BUNDLE, "interactive_intake_handle_event_reload")
    second = reloaded.main(
        _event(
            event_id="h2",
            pending_request_id=first["pending_request_id"],
            fields={"email": "jordan.mitchell@example.com"},
        )
    )
    assert second["status"] == "validated"
    replay = reloaded.main(_event(event_id="h1", fields={"name": "Jordan Mitchell"}))
    assert replay["duplicate_event"] is True
    assert replay["status"] == "validated"
    assert replay["prompt"] is None
    assert (tmp_path / "interactive_intake.db").is_file()


def test_bundle_reply_without_pending_request_id_is_rejected(bundle):
    first = bundle.main(_event(event_id="c1", fields={"name": "Jordan Mitchell"}))
    rejected = bundle.main(
        _event(event_id="c2", fields={"email": "jordan.mitchell@example.com"})
    )
    assert first["status"] == "needs_info"
    assert rejected["accepted"] is False
    assert rejected["reason"] == "missing_pending_request_id"
