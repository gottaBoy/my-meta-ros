#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required; install the Ubuntu package python3-yaml.", file=sys.stderr)
    raise SystemExit(2)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MATRIX = REPO_ROOT / "config" / "compliance-matrix.yaml"
BUILD_MATRIX = REPO_ROOT / "config" / "build-matrix.yaml"
VALID_STANDARD_STATUSES = {"effective", "upcoming"}
VALID_GATE_RESULTS = {"pending", "pass", "fail", "not-applicable", "waived"}


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"file not found: {path}") from None
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"top-level YAML object must be a mapping: {path}")
    return data


def parse_date(value: Any, field: str, errors: list[str]) -> dt.date | None:
    if value in (None, ""):
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        errors.append(f"{field} must use YYYY-MM-DD: {value}")
        return None


def validate_gate_refs(
    owner_id: str,
    item: dict[str, Any],
    gates: dict[str, Any],
    errors: list[str],
) -> None:
    gate_refs = item.get("gates")
    if not isinstance(gate_refs, list) or not gate_refs:
        errors.append(f"{owner_id}: gates must be a non-empty list")
        return
    for gate_id in gate_refs:
        if gate_id not in gates:
            errors.append(f"{owner_id}: unknown release gate {gate_id}")


def validate_matrix(matrix: dict[str, Any], build_matrix: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    as_of = parse_date(matrix.get("as_of"), "as_of", errors)
    if as_of is None:
        as_of = dt.date.today()

    gates = matrix.get("release_gates")
    if not isinstance(gates, dict) or not gates:
        errors.append("release_gates must be a non-empty mapping")
        gates = {}

    for gate_id, gate in gates.items():
        if not isinstance(gate, dict):
            errors.append(f"{gate_id}: gate definition must be a mapping")
            continue
        for required_field in ("owner", "execution", "required_evidence"):
            if not gate.get(required_field):
                errors.append(f"{gate_id}: missing {required_field}")
        if not isinstance(gate.get("required_evidence"), list):
            errors.append(f"{gate_id}: required_evidence must be a list")

    valid_products = set(build_matrix.get("products", {}))
    standards = matrix.get("standards")
    if not isinstance(standards, dict) or not standards:
        errors.append("standards must be a non-empty mapping")
        standards = {}

    for standard_id, standard in standards.items():
        if not isinstance(standard, dict):
            errors.append(f"{standard_id}: standard definition must be a mapping")
            continue

        status = standard.get("status")
        if status not in VALID_STANDARD_STATUSES:
            errors.append(f"{standard_id}: unsupported status {status}")

        effective_date = parse_date(
            standard.get("effective_date"), f"{standard_id}.effective_date", errors
        )
        if status == "effective" and effective_date and effective_date > as_of:
            errors.append(f"{standard_id}: marked effective before its effective date")
        if status == "upcoming":
            if effective_date is None:
                errors.append(f"{standard_id}: upcoming standard requires effective_date")
            elif effective_date <= as_of:
                errors.append(f"{standard_id}: upcoming effective date is not after as_of")

        products = standard.get("products")
        if not isinstance(products, list) or not products:
            errors.append(f"{standard_id}: products must be a non-empty list")
        else:
            unknown_products = sorted(set(products) - valid_products)
            if unknown_products:
                errors.append(
                    f"{standard_id}: unknown products {', '.join(unknown_products)}"
                )

        evidence = standard.get("evidence_families")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{standard_id}: evidence_families must be a non-empty list")

        if not standard.get("clause_mapping"):
            errors.append(f"{standard_id}: clause_mapping status is required")

        validate_gate_refs(standard_id, standard, gates, errors)

    for section_name in ("regulations", "international_benchmarks"):
        section = matrix.get(section_name, {})
        if not isinstance(section, dict):
            errors.append(f"{section_name} must be a mapping")
            continue
        for item_id, item in section.items():
            if not isinstance(item, dict):
                errors.append(f"{item_id}: definition must be a mapping")
                continue
            validate_gate_refs(item_id, item, gates, errors)
            if section_name == "regulations":
                products = item.get("products")
                if not isinstance(products, list) or not products:
                    errors.append(f"{item_id}: products must be a non-empty list")
                else:
                    unknown_products = sorted(set(products) - valid_products)
                    if unknown_products:
                        errors.append(
                            f"{item_id}: unknown products {', '.join(unknown_products)}"
                        )

    mandatory_effective = [
        standard_id
        for standard_id, standard in standards.items()
        if standard.get("category") == "mandatory-national-standard"
        and standard.get("status") == "effective"
    ]
    if not mandatory_effective:
        warnings.append("no effective mandatory national standards are configured")

    return errors, warnings


def applicable_gates(matrix: dict[str, Any], product: str) -> set[str]:
    result = {"G-PROCESS", "G-BUILD-REPRO", "G-SUPPLY-CHAIN", "G-RELEASE"}
    for standard in matrix.get("standards", {}).values():
        if product in standard.get("products", []):
            result.update(standard.get("gates", []))
    for regulation in matrix.get("regulations", {}).values():
        if product in regulation.get("products", []):
            result.update(regulation.get("gates", []))
    return result


def validate_release(
    release: dict[str, Any],
    matrix: dict[str, Any],
    build_matrix: dict[str, Any],
    require_closed: bool,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    for field in ("release_id", "product", "release", "machine", "approval_status"):
        if not release.get(field):
            errors.append(f"release evidence: missing {field}")

    if require_closed and release.get("approval_status") != "approved":
        errors.append("release evidence: approval_status must be approved")

    product = release.get("product")
    if product and product not in build_matrix.get("products", {}):
        errors.append(f"release evidence: unknown product {product}")

    release_name = release.get("release")
    if release_name and release_name not in build_matrix.get("releases", {}):
        errors.append(f"release evidence: unknown release {release_name}")

    for section, fields in {
        "configuration": ("source_manifest", "build_manifest", "product_configuration"),
        "supply_chain": ("sbom", "cve_report", "license_manifest", "build_provenance"),
        "verification": ("test_report", "ota_test_report"),
    }.items():
        section_data = release.get(section)
        if not isinstance(section_data, dict):
            errors.append(f"release evidence: missing section {section}")
            continue
        for field in fields:
            if not section_data.get(field):
                errors.append(f"release evidence: missing {section}.{field}")

    gate_results = release.get("release_gates")
    if not isinstance(gate_results, dict):
        errors.append("release evidence: release_gates must be a mapping")
        gate_results = {}

    if product:
        for gate_id in sorted(applicable_gates(matrix, product)):
            if gate_id not in gate_results:
                errors.append(f"release evidence: applicable gate missing: {gate_id}")

    for gate_id, result in gate_results.items():
        if gate_id not in matrix.get("release_gates", {}):
            errors.append(f"release evidence: unknown gate {gate_id}")
        if result not in VALID_GATE_RESULTS:
            errors.append(f"release evidence: invalid result for {gate_id}: {result}")
        if result in {"pending", "fail"}:
            message = f"release gate is not closed: {gate_id}={result}"
            if require_closed:
                errors.append(message)
            else:
                warnings.append(message)

    return errors, warnings


def print_messages(errors: list[str], warnings: list[str]) -> None:
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate the compliance matrix and optional release evidence index."
    )
    parser.add_argument("--matrix", type=Path, default=DEFAULT_MATRIX)
    parser.add_argument("--release", type=Path)
    parser.add_argument(
        "--require-closed",
        action="store_true",
        help="fail unless the release is approved and every applicable gate is closed",
    )
    args = parser.parse_args()

    try:
        matrix = load_yaml(args.matrix)
        build_matrix = load_yaml(BUILD_MATRIX)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors, warnings = validate_matrix(matrix, build_matrix)

    if args.release:
        try:
            release = load_yaml(args.release)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        release_errors, release_warnings = validate_release(
            release, matrix, build_matrix, args.require_closed
        )
        errors.extend(release_errors)
        warnings.extend(release_warnings)

    print_messages(errors, warnings)
    print(
        "Compliance configuration summary: "
        f"{len(matrix.get('standards', {}))} standards, "
        f"{len(matrix.get('regulations', {}))} regulations, "
        f"{len(matrix.get('release_gates', {}))} release gates."
    )
    print("This check validates engineering evidence structure; it does not certify compliance.")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
