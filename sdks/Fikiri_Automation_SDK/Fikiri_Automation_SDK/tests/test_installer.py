"""Plan-only installer checks. No deploy."""

import importlib.util
from pathlib import Path

INSTALLER = Path(__file__).resolve().parents[1] / "deployment" / "install_automation.py"


def _load():
    spec = importlib.util.spec_from_file_location("install_automation", INSTALLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_plan_finds_local_lead_intake_files():
    installer = _load()
    report = installer.plan("lead_intake", "fikiri-dev", "synthetic_client")
    assert report["mode"] == "plan"
    assert report["missing_local_files"] == []
    assert report["deployment_changes"] == "None — plan only"
    assert report["external_messages"] == "Disabled"
    assert report["production_activation"] == "Not approved"
    assert report["config"]["schedules_enabled"] is False


def test_plan_finds_interactive_intake_reference_files():
    installer = _load()
    report = installer.plan("interactive_intake", "fikiri-dev", "synthetic_client")
    assert report["mode"] == "plan"
    assert report["missing_local_files"] == []
    assert report["deployment_changes"] == "None — plan only"
    assert report["external_messages"] == "Disabled"
    assert report["config"]["ai_enabled"] is False
    assert report["config"]["windmill_suspend_for_customer_replies"] is False


def test_unknown_module_fails():
    installer = _load()
    try:
        installer.plan("does_not_exist", "fikiri-dev", "synthetic_client")
    except SystemExit as exc:
        assert "unknown module" in str(exc)
    else:
        raise AssertionError("expected unknown module failure")
