#!/usr/bin/env python3
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required; install python3-yaml.", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES = ROOT / "config" / "sdv-capability-domains.yaml"
MAPPING = ROOT / "config" / "autosar-module-mapping.yaml"

VALID_CLASSIFICATIONS = {
    "direct-capability",
    "adapter-required",
    "adaptive-application",
    "classic-safety-island",
    "outside-autosar",
}
VALID_AI_AGE_ROLES = {
    "vehicle-platform",
    "data-flywheel",
    "ai-runtime",
    "autonomous-system",
    "embodied-agent",
    "engineering-governance",
}
LIST_FIELDS = {
    "adaptive_clusters",
    "classic_modules",
    "foundation_or_protocols",
    "gaps",
}


def load(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"top-level mapping required: {path}")
    return data


def main() -> int:
    try:
        capabilities = load(CAPABILITIES)
        benchmark = load(MAPPING)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []
    capability_modules = capabilities.get("modules", {})
    mapped_modules = benchmark.get("modules", {})
    if not isinstance(capability_modules, dict) or not capability_modules:
        errors.append("capability model must contain modules")
        capability_modules = {}
    if not isinstance(mapped_modules, dict) or not mapped_modules:
        errors.append("AUTOSAR mapping must contain modules")
        mapped_modules = {}

    missing = sorted(set(capability_modules) - set(mapped_modules))
    extra = sorted(set(mapped_modules) - set(capability_modules))
    if missing:
        errors.append(f"modules missing AUTOSAR mapping: {missing}")
    if extra:
        errors.append(f"unknown modules in AUTOSAR mapping: {extra}")

    policy = benchmark.get("mapping_policy", {})
    if policy.get("compliance_claim") is not False:
        errors.append("mapping_policy.compliance_claim must be false")

    for module_id, mapping in mapped_modules.items():
        if not isinstance(mapping, dict):
            errors.append(f"{module_id}: mapping must be a mapping")
            continue

        classification = mapping.get("classification")
        if classification not in VALID_CLASSIFICATIONS:
            errors.append(f"{module_id}: invalid classification {classification}")

        ai_age_role = mapping.get("ai_age_role")
        if ai_age_role not in VALID_AI_AGE_ROLES:
            errors.append(f"{module_id}: invalid ai_age_role {ai_age_role}")

        for field in LIST_FIELDS:
            value = mapping.get(field)
            if not isinstance(value, list):
                errors.append(f"{module_id}: {field} must be a list")

        if not mapping.get("foundation_or_protocols"):
            errors.append(f"{module_id}: foundation_or_protocols cannot be empty")
        if not mapping.get("gaps"):
            errors.append(f"{module_id}: gaps cannot be empty")
        if not isinstance(mapping.get("replacement_strategy"), str) or not mapping.get(
            "replacement_strategy", ""
        ).strip():
            errors.append(f"{module_id}: replacement_strategy is required")

        adaptive_clusters = mapping.get("adaptive_clusters", [])
        classic_modules = mapping.get("classic_modules", [])
        if classification == "direct-capability" and not adaptive_clusters:
            errors.append(
                f"{module_id}: direct-capability requires an Adaptive cluster"
            )
        if classification == "classic-safety-island" and not classic_modules:
            errors.append(
                f"{module_id}: classic-safety-island requires Classic modules"
            )
        if classification == "outside-autosar" and not isinstance(
            mapping.get("rationale"), str
        ):
            errors.append(f"{module_id}: outside-autosar requires rationale")

        capability = capability_modules.get(module_id, {})
        if (
            capability.get("domain") == "Control"
            and capability.get("safety_class") == "safety-critical"
            and not classic_modules
        ):
            errors.append(
                f"{module_id}: safety-critical Control capability requires a Classic/safety-island mapping"
            )

    classifications = Counter(
        item.get("classification")
        for item in mapped_modules.values()
        if isinstance(item, dict)
    )
    ai_roles = Counter(
        item.get("ai_age_role")
        for item in mapped_modules.values()
        if isinstance(item, dict)
    )

    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    class_summary = ", ".join(
        f"{name}={classifications.get(name, 0)}"
        for name in sorted(VALID_CLASSIFICATIONS)
    )
    role_summary = ", ".join(
        f"{name}={ai_roles.get(name, 0)}" for name in sorted(VALID_AI_AGE_ROLES)
    )
    print(
        f"AUTOSAR capability mapping summary: {len(mapped_modules)} modules; "
        f"{class_summary}."
    )
    print(f"AI-age role summary: {role_summary}.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
