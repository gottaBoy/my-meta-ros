#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required; install python3-yaml.", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES = ROOT / "config" / "sdv-capability-domains.yaml"
BUILD_MATRIX = ROOT / "config" / "build-matrix.yaml"
COMPLIANCE_MATRIX = ROOT / "config" / "compliance-matrix.yaml"
VALID_DEPLOYMENTS = {"cloud", "native", "app-container", "safety-mcu"}
VALID_UPDATE_CHANNELS = {"none", "system", "app", "model"}
VALID_SAFETY_CLASSES = {"quality-managed", "safety-related", "safety-critical"}
VALID_STATUSES = {"planned", "scaffolded", "optional", "implemented", "validated"}


def load(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"top-level mapping required: {path}")
    return data


def main() -> int:
    try:
        model = load(CAPABILITIES)
        build = load(BUILD_MATRIX)
        compliance = load(COMPLIANCE_MATRIX)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    domains = model.get("capability_domains", {})
    expected_domains = {"Cloud", "Connectivity", "Compute", "Control"}
    if set(domains) != expected_domains:
        errors.append(f"capability_domains must be exactly {sorted(expected_domains)}")

    prefixes = {name: data.get("prefix") for name, data in domains.items()}
    products = set(build.get("products", {}))
    machines = set(build.get("machines", {}))
    gates = set(compliance.get("release_gates", {}))
    modules = model.get("modules", {})

    if not isinstance(modules, dict) or not modules:
        errors.append("modules must be a non-empty mapping")
        modules = {}

    for module_id, module in modules.items():
        if not isinstance(module, dict):
            errors.append(f"{module_id}: module must be a mapping")
            continue
        domain = module.get("domain")
        if domain not in expected_domains:
            errors.append(f"{module_id}: invalid domain {domain}")
            continue
        prefix = prefixes.get(domain)
        if not module_id.startswith(f"{prefix}-"):
            errors.append(f"{module_id}: expected prefix {prefix}- for {domain}")

        for field in ("owner", "deployment", "update_channel", "safety_class", "status"):
            if not module.get(field):
                errors.append(f"{module_id}: missing {field}")

        if module.get("deployment") not in VALID_DEPLOYMENTS:
            errors.append(f"{module_id}: invalid deployment {module.get('deployment')}")
        if module.get("update_channel") not in VALID_UPDATE_CHANNELS:
            errors.append(
                f"{module_id}: invalid update_channel {module.get('update_channel')}"
            )
        if module.get("safety_class") not in VALID_SAFETY_CLASSES:
            errors.append(f"{module_id}: invalid safety_class {module.get('safety_class')}")
        if module.get("status") not in VALID_STATUSES:
            errors.append(f"{module_id}: invalid status {module.get('status')}")

        module_products = module.get("products")
        if not isinstance(module_products, list) or not module_products:
            errors.append(f"{module_id}: products must be a non-empty list")
        else:
            unknown_products = sorted(set(module_products) - products)
            if unknown_products:
                errors.append(f"{module_id}: unknown products {unknown_products}")

        module_gates = module.get("release_gates")
        if not isinstance(module_gates, list) or not module_gates:
            errors.append(f"{module_id}: release_gates must be a non-empty list")
        else:
            unknown_gates = sorted(set(module_gates) - gates)
            if unknown_gates:
                errors.append(f"{module_id}: unknown release gates {unknown_gates}")

        responsibilities = module.get("responsibilities")
        if not isinstance(responsibilities, list) or not responsibilities:
            errors.append(f"{module_id}: responsibilities must be a non-empty list")

        if module.get("safety_class") == "safety-critical" and module.get(
            "deployment"
        ) not in {"native", "safety-mcu"}:
            errors.append(
                f"{module_id}: safety-critical module cannot use {module.get('deployment')}"
            )

        if module.get("actuator_access") and module.get("domain") != "Control":
            errors.append(f"{module_id}: actuator access is allowed only in Control")
        if module.get("actuator_access") and module.get("deployment") not in {
            "native",
            "safety-mcu",
        }:
            errors.append(f"{module_id}: actuator access requires native or safety-mcu")

    profiles = model.get("product_profiles", {})
    if set(profiles) != products:
        errors.append("product_profiles must match build-matrix products exactly")
    for product, profile in profiles.items():
        required = profile.get("required_modules") if isinstance(profile, dict) else None
        if not isinstance(required, list) or not required:
            errors.append(f"{product}: required_modules must be a non-empty list")
            continue
        unknown = sorted(set(required) - set(modules))
        if unknown:
            errors.append(f"{product}: unknown required modules {unknown}")
        for module_id in required:
            module = modules.get(module_id, {})
            if product not in module.get("products", []):
                errors.append(f"{product}: {module_id} does not declare this product")

        represented_domains = {modules[module_id]["domain"] for module_id in required if module_id in modules}
        if product != "base" and represented_domains != expected_domains:
            missing = sorted(expected_domains - represented_domains)
            errors.append(f"{product}: missing 4C domains {missing}")

    hardware = model.get("hardware_roles", {})
    if set(hardware) != machines:
        errors.append("hardware_roles must match build-matrix machines exactly")
    for machine, role in hardware.items():
        for field in ("primary_roles", "simulated_roles", "restrictions"):
            if not isinstance(role.get(field), list):
                errors.append(f"{machine}: {field} must be a list")
        declared_roles = set(role.get("primary_roles", [])) | set(role.get("simulated_roles", []))
        unknown_roles = sorted(declared_roles - expected_domains)
        if unknown_roles:
            errors.append(f"{machine}: unknown 4C roles {unknown_roles}")

    scaffolded = [
        module_id for module_id, module in modules.items() if module.get("status") == "scaffolded"
    ]
    planned = [
        module_id for module_id, module in modules.items() if module.get("status") == "planned"
    ]
    if not scaffolded:
        warnings.append("no scaffolded modules are declared")

    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    print(
        f"SDV capability summary: {len(modules)} modules, {len(scaffolded)} scaffolded, "
        f"{len(planned)} planned, {len(profiles)} product profiles, {len(hardware)} machines."
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
