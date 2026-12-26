#!/usr/bin/env python3
"""Plan-only Windmill automation installer. No deploy, activate, or live providers."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SDK_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SDK_ROOT.parents[2]
BLUEPRINT_DIR = SDK_ROOT / "blueprints"


def _load_blueprint(module: str) -> dict:
    path = BLUEPRINT_DIR / f"{module}.yaml"
    if not path.is_file():
        raise SystemExit(f"unknown module: {module}")
    data = {}
    current_list = None
    current_map = None
    for raw in path.read_text().splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if line.startswith("  - ") and current_list is not None:
            data[current_list].append(line[4:].strip())
            continue
        if line.startswith("  ") and current_map is not None and ":" in line:
            key, value = line.strip().split(":", 1)
            data[current_map][key] = _coerce(value.strip())
            continue
        current_list = None
        current_map = None
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value == "":
            if key in ("scripts", "required_local_files"):
                data[key] = []
                current_list = key
            else:
                data[key] = {}
                current_map = key
        else:
            data[key] = _coerce(value)
    return data


def _coerce(value: str):
    if value in ("true", "false"):
        return value == "true"
    return value


def _wmill_json(args):
    try:
        proc = subprocess.run(
            ["wmill", *args, "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "wmill failed").strip().splitlines()
        return None, err[-1] if err else "wmill failed"
    text = proc.stdout.strip()
    if not text:
        return [], None
    try:
        return json.loads(text), None
    except json.JSONDecodeError:
        return None, "wmill json parse failed"


def plan(module: str, workspace: str, client: str) -> dict:
    blueprint = _load_blueprint(module)
    missing = [
        rel
        for rel in blueprint.get("required_local_files", [])
        if not (REPO_ROOT / rel).is_file()
    ]
    scripts, scripts_err = _wmill_json(["script", "list", "--workspace", workspace])
    flows, flows_err = _wmill_json(["flow", "list", "--workspace", workspace])
    remote_scripts = {
        item.get("path") for item in (scripts or []) if isinstance(item, dict)
    }
    remote_flows = {item.get("path") for item in (flows or []) if isinstance(item, dict)}
    conflicts = []
    for path in blueprint.get("scripts", []):
        if path in remote_scripts:
            conflicts.append({"path": path, "kind": "script", "state": "already_deployed"})
    flow_path = blueprint.get("flow_path")
    if flow_path in remote_flows:
        conflicts.append({"path": flow_path, "kind": "flow", "state": "already_deployed"})

    return {
        "mode": "plan",
        "client": client,
        "package": f"{blueprint.get('id')} v{blueprint.get('version')}",
        "target_workspace": workspace,
        "missing_local_files": missing,
        "required_crm_integration": blueprint.get("config", {}).get("crm_adapter"),
        "config": blueprint.get("config", {}),
        "remote_lookup_error": scripts_err or flows_err,
        "conflicts": conflicts,
        "production_activation": "Not approved",
        "external_messages": "Disabled",
        "deployment_changes": "None — plan only",
        "wmill_yaml_present": (REPO_ROOT / "wmill.yaml").is_file(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plan-only Fikiri automation installer")
    parser.add_argument("--client", default="unspecified")
    parser.add_argument("--module", required=True)
    parser.add_argument("--workspace", default="fikiri-dev")
    parser.add_argument("--mode", default="plan", choices=["plan"])
    args = parser.parse_args(argv)
    report = plan(args.module, args.workspace, args.client)
    print("Fikiri Automation Installer")
    print("Planning mode")
    print(json.dumps(report, indent=2))
    if report["missing_local_files"] or report["remote_lookup_error"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
