#!/usr/bin/env python3
"""Validate CAD2BIM spec structure and traceability, never semantic correctness."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
from typing import Any


CLAIM_STATES = {"observed", "inferred", "assumed", "unknown"}
CONFIDENCE_LABELS = {"low", "medium", "high"}
STATUSES = {
    "draft",
    "built",
    "visually-reviewed",
    "needs-confirmation",
    "blocked",
}
UNITS = {"mm", "cm", "m", "in", "ft"}
IFC_CLASS = re.compile(r"^Ifc[A-Z][A-Za-z0-9_]*$")
SOURCE_REFERENCE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:.+$")
RELATION_SCALAR_REFERENCES = {
    "from",
    "to",
    "source",
    "target",
    "relating",
    "related",
    "source_id",
    "target_id",
    "relating_id",
    "related_id",
    "parent_id",
    "child_id",
    "host_id",
    "opening_id",
    "filling_id",
    "type_id",
    "level_id",
}
RELATION_LIST_REFERENCES = {
    "sources",
    "targets",
    "related_ids",
    "element_ids",
    "children_ids",
}
MISSING = object()


def finite_numbers(value: Any, path: str, errors: list[str]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            errors.append(f"{path}: non-finite number")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            finite_numbers(item, f"{path}[{index}]", errors)
    elif isinstance(value, dict):
        for key, item in value.items():
            finite_numbers(item, f"{path}.{key}", errors)


def is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def require_dict(value: Any, path: str, errors: list[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        errors.append(f"{path}: expected object")
        return {}
    return value


def require_string(
    value: Any,
    path: str,
    errors: list[str],
    *,
    non_empty: bool = True,
) -> str | None:
    if not isinstance(value, str):
        errors.append(f"{path}: expected string")
        return None
    if non_empty and not value.strip():
        errors.append(f"{path}: expected non-empty string")
        return None
    return value


def add_strict(
    message: str,
    strict: bool,
    errors: list[str],
    warnings: list[str],
) -> None:
    (errors if strict else warnings).append(message)


def validate_string_list(
    value: Any,
    path: str,
    errors: list[str],
    *,
    require_non_empty: bool = False,
) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{path}: expected array of strings")
        return []
    result: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(value):
        item_path = f"{path}[{index}]"
        text = require_string(item, item_path, errors)
        if text is None:
            continue
        if text in seen:
            errors.append(f"{item_path}: duplicate value {text!r}")
            continue
        seen.add(text)
        result.append(text)
    if require_non_empty and not result:
        errors.append(f"{path}: expected at least one non-empty string")
    return result


def validate_source_refs(
    value: Any,
    path: str,
    strict: bool,
    errors: list[str],
    warnings: list[str],
) -> list[str]:
    refs = validate_string_list(value, path, errors)
    for index, ref in enumerate(refs):
        if not SOURCE_REFERENCE.fullmatch(ref):
            add_strict(
                f"{path}[{index}]: expected a stable source reference with a prefix",
                strict,
                errors,
                warnings,
            )
    return refs


def validate_confidence(value: Any, path: str, errors: list[str]) -> None:
    if isinstance(value, str):
        if value not in CONFIDENCE_LABELS:
            errors.append(
                f"{path}: expected low, medium, high, or a number between 0 and 1"
            )
        return
    if not is_finite_number(value) or not 0 <= float(value) <= 1:
        errors.append(
            f"{path}: expected low, medium, high, or a number between 0 and 1"
        )


def validate_traceability(
    obj: dict[str, Any],
    path: str,
    strict: bool,
    errors: list[str],
    warnings: list[str],
) -> None:
    refs = validate_source_refs(
        obj.get("source_refs", []),
        f"{path}.source_refs",
        strict,
        errors,
        warnings,
    )

    assumption_value = obj.get("assumption", "")
    assumption = require_string(
        assumption_value,
        f"{path}.assumption",
        errors,
        non_empty=False,
    )
    has_assumption = bool(assumption and assumption.strip())

    claim_value = obj.get("claim_state", MISSING)
    claim_state: str | None = None
    if claim_value is MISSING:
        if has_assumption:
            add_strict(
                f"{path}.claim_state: required when an assumption is present",
                strict,
                errors,
                warnings,
            )
        elif refs:
            warnings.append(
                f"{path}.claim_state: omitted; legacy source-backed item accepted"
            )
            claim_state = "observed"
    elif not isinstance(claim_value, str) or claim_value not in CLAIM_STATES:
        errors.append(
            f"{path}.claim_state: expected one of {sorted(CLAIM_STATES)}"
        )
    else:
        claim_state = claim_value

    confidence = obj.get("confidence", MISSING)
    confidence_required = has_assumption or claim_state in {
        "inferred",
        "assumed",
        "unknown",
    }
    if confidence is MISSING:
        if confidence_required:
            add_strict(
                f"{path}.confidence: required for inferred, assumed, or unknown claims",
                strict,
                errors,
                warnings,
            )
    else:
        validate_confidence(confidence, f"{path}.confidence", errors)

    if not refs and not has_assumption:
        add_strict(
            f"{path}: source_refs or assumption required",
            strict,
            errors,
            warnings,
        )
    if claim_state in {"observed", "inferred"} and not refs:
        add_strict(
            f"{path}.source_refs: required for {claim_state} claims",
            strict,
            errors,
            warnings,
        )
    if claim_state == "observed" and has_assumption:
        errors.append(f"{path}: observed claims cannot also declare an assumption")
    if claim_state in {"assumed", "unknown"} and not has_assumption:
        add_strict(
            f"{path}.assumption: required for {claim_state} claims",
            strict,
            errors,
            warnings,
        )


def object_items(
    value: Any,
    path: str,
    errors: list[str],
    *,
    require_non_empty: bool = False,
) -> list[tuple[int, dict[str, Any]]]:
    if not isinstance(value, list):
        errors.append(f"{path}: expected array")
        return []
    if require_non_empty and not value:
        errors.append(f"{path}: expected at least one item")
    result: list[tuple[int, dict[str, Any]]] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            errors.append(f"{path}[{index}]: expected object")
            continue
        result.append((index, item))
    return result


def relation_reference_fields(
    relation: dict[str, Any],
) -> list[tuple[str, Any, bool]]:
    fields: list[tuple[str, Any, bool]] = []
    for key, value in relation.items():
        if key == "id":
            continue
        if key in RELATION_LIST_REFERENCES or key.endswith("_ids"):
            fields.append((key, value, True))
        elif (
            key in RELATION_SCALAR_REFERENCES
            or (key.endswith("_id") and key != "id")
        ):
            fields.append((key, value, False))
    return fields


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    try:
        data = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(
            json.dumps(
                {
                    "valid": False,
                    "mode": "strict" if args.strict else "standard",
                    "mechanical_validation_only": True,
                    "errors": [str(error)],
                    "warnings": [],
                },
                indent=2,
            )
        )
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    root = require_dict(data, "$", errors)

    for key in (
        "schema_version",
        "status",
        "project",
        "source",
        "levels",
        "elements",
        "relationships",
    ):
        if key not in root:
            errors.append(f"$.{key}: required")

    require_string(root.get("schema_version"), "$.schema_version", errors)
    status = require_string(root.get("status"), "$.status", errors)
    if status is not None and status not in STATUSES:
        errors.append(f"$.status: expected one of {sorted(STATUSES)}")

    project = require_dict(root.get("project"), "$.project", errors)
    project_name = project.get("name", MISSING)
    if project_name is MISSING:
        add_strict(
            "$.project.name: required",
            args.strict,
            errors,
            warnings,
        )
    elif not isinstance(project_name, str):
        errors.append("$.project.name: expected string")
    elif not project_name.strip():
        add_strict(
            "$.project.name: expected non-empty string",
            args.strict,
            errors,
            warnings,
        )
    if project.get("units") not in UNITS:
        errors.append(f"$.project.units: expected one of {sorted(UNITS)}")
    if "coordinate_notes" in project:
        require_string(
            project["coordinate_notes"],
            "$.project.coordinate_notes",
            errors,
            non_empty=False,
        )

    source = require_dict(root.get("source"), "$.source", errors)
    manifest = source.get("manifest", MISSING)
    if manifest is MISSING:
        add_strict(
            "$.source.manifest: required",
            args.strict,
            errors,
            warnings,
        )
    else:
        require_string(manifest, "$.source.manifest", errors)
    for key in ("scale_evidence", "limitations"):
        value = source.get(key, MISSING)
        if value is MISSING:
            add_strict(
                f"$.source.{key}: required",
                args.strict,
                errors,
                warnings,
            )
        elif not isinstance(value, list):
            errors.append(f"$.source.{key}: expected array")

    levels = object_items(
        root.get("levels"),
        "$.levels",
        errors,
        require_non_empty=True,
    )
    elements = object_items(root.get("elements"), "$.elements", errors)
    relationships = object_items(
        root.get("relationships"),
        "$.relationships",
        errors,
    )

    seen_ids: dict[str, str] = {}
    level_ids: set[str] = set()
    element_ids: set[str] = set()
    relationship_ids: set[str] = set()

    def register_id(
        obj: dict[str, Any],
        path: str,
        collection: set[str],
        *,
        required: bool = True,
    ) -> str | None:
        value = obj.get("id", MISSING)
        if value is MISSING and not required:
            return None
        item_id = require_string(value, f"{path}.id", errors)
        if item_id is None:
            return None
        if item_id in seen_ids:
            errors.append(
                f"{path}.id: duplicate {item_id!r}; first used at {seen_ids[item_id]}"
            )
        else:
            seen_ids[item_id] = f"{path}.id"
            collection.add(item_id)
        return item_id

    for index, obj in levels:
        register_id(obj, f"$.levels[{index}]", level_ids)
    for index, obj in elements:
        register_id(obj, f"$.elements[{index}]", element_ids)
    for index, obj in relationships:
        path = f"$.relationships[{index}]"
        if "id" not in obj:
            add_strict(
                f"{path}.id: required",
                args.strict,
                errors,
                warnings,
            )
        else:
            register_id(obj, path, relationship_ids)

    for index, obj in levels:
        path = f"$.levels[{index}]"
        name = obj.get("name", MISSING)
        if name is MISSING:
            add_strict(
                f"{path}.name: required",
                args.strict,
                errors,
                warnings,
            )
        else:
            require_string(name, f"{path}.name", errors)
        elevation = obj.get("elevation", MISSING)
        if elevation is MISSING:
            add_strict(
                f"{path}.elevation: required",
                args.strict,
                errors,
                warnings,
            )
        elif not is_finite_number(elevation):
            errors.append(f"{path}.elevation: expected finite number")
        height = obj.get("height", MISSING)
        if height is not MISSING and height is not None:
            if not is_finite_number(height) or float(height) < 0:
                errors.append(f"{path}.height: expected null or non-negative number")
        validate_traceability(obj, path, args.strict, errors, warnings)

    for index, obj in elements:
        path = f"$.elements[{index}]"
        ifc_class = require_string(obj.get("ifc_class"), f"{path}.ifc_class", errors)
        if ifc_class is not None and not IFC_CLASS.fullmatch(ifc_class):
            errors.append(f"{path}.ifc_class: expected an IFC class such as IfcWall")

        geometry = obj.get("geometry", MISSING)
        if geometry is MISSING:
            errors.append(f"{path}.geometry: required")
        elif not isinstance(geometry, dict) or not geometry:
            errors.append(f"{path}.geometry: expected non-empty object")

        level_id = obj.get("level_id", MISSING)
        if level_id is MISSING:
            add_strict(
                f"{path}.level_id: required",
                args.strict,
                errors,
                warnings,
            )
        else:
            level_text = require_string(level_id, f"{path}.level_id", errors)
            if level_text is not None and level_text not in level_ids:
                errors.append(
                    f"{path}.level_id: unresolved level reference {level_text!r}"
                )
        validate_traceability(obj, path, args.strict, errors, warnings)

    known_object_ids = level_ids | element_ids
    for index, obj in relationships:
        path = f"$.relationships[{index}]"
        relation_type = obj.get(
            "type",
            obj.get("relationship_type", obj.get("ifc_class", MISSING)),
        )
        if relation_type is MISSING:
            add_strict(
                f"{path}.type: required",
                args.strict,
                errors,
                warnings,
            )
        else:
            require_string(relation_type, f"{path}.type", errors)

        if "source_refs" in obj:
            validate_source_refs(
                obj["source_refs"],
                f"{path}.source_refs",
                args.strict,
                errors,
                warnings,
            )

        references: list[str] = []
        for key, value, is_list in relation_reference_fields(obj):
            field_path = f"{path}.{key}"
            if is_list:
                references.extend(
                    validate_string_list(
                        value,
                        field_path,
                        errors,
                        require_non_empty=True,
                    )
                )
            else:
                ref = require_string(value, field_path, errors)
                if ref is not None:
                    references.append(ref)

        if len(references) < 2:
            add_strict(
                f"{path}: expected at least two object reference fields",
                args.strict,
                errors,
                warnings,
            )
        relation_id = obj.get("id")
        for reference in references:
            if reference == relation_id:
                errors.append(f"{path}: relationship cannot reference itself")
            elif reference not in known_object_ids:
                errors.append(
                    f"{path}: unresolved relationship reference {reference!r}"
                )

    for key in ("assumptions", "unresolved_questions"):
        if key in root and not isinstance(root[key], list):
            errors.append(f"$.{key}: expected array")

    finite_numbers(root, "$", errors)
    result = {
        "valid": not errors,
        "mode": "strict" if args.strict else "standard",
        "mechanical_validation_only": True,
        "counts": {
            "levels": len(levels),
            "elements": len(elements),
            "relationships": len(relationships),
        },
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(result, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
