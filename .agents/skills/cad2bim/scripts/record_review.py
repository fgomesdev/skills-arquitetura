#!/usr/bin/env python3
"""Validate and append a model-authored visual review record."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any


DECISIONS = {"continue", "refine-spec", "refine-code", "request-input", "stop"}
SEVERITIES = {"low", "medium", "high"}
SCORE_KEYS = {
    "scale_and_alignment",
    "envelope",
    "primary_structure",
    "openings",
    "vertical_geometry",
    "spaces_and_adjacency",
    "source_traceability",
}
COMPARISON_KINDS = {"comparison", "comparison-sheet"}
SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
RENDER_SUFFIXES = {".jpeg", ".jpg", ".pdf", ".png", ".svg", ".webp"}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def has_render_signature(path: Path) -> bool:
    prefix = path.read_bytes()[:512]
    suffix = path.suffix.lower()
    if suffix == ".png":
        return prefix.startswith(b"\x89PNG\r\n\x1a\n")
    if suffix in {".jpg", ".jpeg"}:
        return prefix.startswith(b"\xff\xd8\xff")
    if suffix == ".pdf":
        return prefix.startswith(b"%PDF-")
    if suffix == ".webp":
        return len(prefix) >= 12 and prefix[:4] == b"RIFF" and prefix[8:12] == b"WEBP"
    if suffix == ".svg":
        text = prefix.lstrip().lower()
        return text.startswith(b"<svg") or (
            text.startswith(b"<?xml") and b"<svg" in text
        )
    return False


def non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def finite_score(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and 0 <= float(value) <= 10
    )


def string_list(
    value: Any,
    path: str,
    errors: list[str],
    *,
    allowed: set[str] | None = None,
    require_non_empty: bool = False,
) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{path}: expected array of strings")
        return []
    result: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(value):
        if not non_empty_string(item):
            errors.append(f"{path}[{index}]: expected non-empty string")
            continue
        if item in seen:
            errors.append(f"{path}[{index}]: duplicate value {item!r}")
            continue
        if allowed is not None and item not in allowed:
            errors.append(f"{path}[{index}]: expected one of {sorted(allowed)}")
            continue
        seen.add(item)
        result.append(item)
    if require_non_empty and not result:
        errors.append(f"{path}: expected at least one value")
    return result


def inside_job(job: Path, path: Path) -> bool:
    try:
        path.relative_to(job)
    except ValueError:
        return False
    return True


def validate_render_evidence(
    job: Path,
    value: Any,
    errors: list[str],
) -> list[dict[str, str]]:
    if not isinstance(value, list) or not value:
        errors.append("render_evidence: expected a non-empty array")
        return []

    verified: list[dict[str, str]] = []
    seen_paths: set[str] = set()
    comparison_present = False

    for index, item in enumerate(value):
        path = f"render_evidence[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path}: expected object")
            continue

        kind = item.get("kind")
        relative = item.get("path")
        expected_hash = item.get("sha256")
        if not non_empty_string(kind):
            errors.append(f"{path}.kind: expected non-empty string")
        elif kind in COMPARISON_KINDS:
            comparison_present = True
        if not non_empty_string(relative):
            errors.append(f"{path}.path: expected non-empty relative path")
            continue
        if relative in seen_paths:
            errors.append(f"{path}.path: duplicate render path {relative!r}")
            continue
        seen_paths.add(relative)
        if Path(relative).is_absolute():
            errors.append(f"{path}.path: must be relative to the job directory")
            continue
        if not non_empty_string(expected_hash) or not SHA256.fullmatch(expected_hash):
            errors.append(f"{path}.sha256: expected a 64-character SHA-256 hex digest")
            continue

        candidate = (job / relative).resolve()
        if not inside_job(job, candidate):
            errors.append(f"{path}.path: resolves outside the job directory")
            continue
        if candidate.suffix.lower() not in RENDER_SUFFIXES:
            errors.append(f"{path}.path: unsupported render file extension")
            continue
        if not candidate.is_file():
            errors.append(f"{path}.path: render file does not exist")
            continue
        if not has_render_signature(candidate):
            errors.append(
                f"{path}.path: file signature does not match a supported render"
            )
            continue

        actual_hash = file_sha256(candidate)
        if actual_hash.lower() != expected_hash.lower():
            errors.append(f"{path}.sha256: does not match the current render file")
            continue
        verified.append(
            {
                "kind": str(kind),
                "path": str(relative),
                "sha256": actual_hash,
            }
        )

    if not comparison_present:
        errors.append(
            "render_evidence: include a current comparison or comparison-sheet render"
        )
    return verified


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("job", type=Path)
    parser.add_argument("review", type=Path)
    args = parser.parse_args()

    job = args.job.expanduser().resolve()
    errors: list[str] = []
    if not job.is_dir():
        errors.append(f"job: directory does not exist: {job}")

    try:
        record_value = json.loads(args.review.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"review: {error}")
        record_value = {}

    if not isinstance(record_value, dict):
        errors.append("review: expected a JSON object")
        record: dict[str, Any] = {}
    else:
        record = record_value

    decision = record.get("decision")
    if decision not in DECISIONS:
        errors.append(f"decision: expected one of {sorted(DECISIONS)}")
    if not non_empty_string(record.get("pass")):
        errors.append("pass: expected non-empty string")
    if not non_empty_string(record.get("reviewer")):
        errors.append("reviewer: expected non-empty string")
    if not non_empty_string(record.get("summary")):
        errors.append("summary: expected non-empty string")

    scores_value = record.get("scores")
    scores: dict[str, float] = {}
    if not isinstance(scores_value, dict):
        errors.append("scores: expected object")
    else:
        score_names = set(scores_value)
        for missing in sorted(SCORE_KEYS - score_names):
            errors.append(f"scores.{missing}: required")
        for unknown in sorted(score_names - SCORE_KEYS):
            errors.append(f"scores.{unknown}: unknown score key")
        for name in sorted(SCORE_KEYS & score_names):
            value = scores_value[name]
            if not finite_score(value):
                errors.append(f"scores.{name}: expected finite number from 0 to 10")
            else:
                scores[name] = float(value)

    pass_targets = string_list(
        record.get("pass_targets"),
        "pass_targets",
        errors,
        allowed=SCORE_KEYS,
        require_non_empty=True,
    )

    issues_value = record.get("issues")
    issues: list[dict[str, Any]] = []
    if not isinstance(issues_value, list):
        errors.append("issues: expected array")
    else:
        for index, issue in enumerate(issues_value):
            path = f"issues[{index}]"
            if not isinstance(issue, dict):
                errors.append(f"{path}: expected object")
                continue
            issues.append(issue)
            if issue.get("severity") not in SEVERITIES:
                errors.append(f"{path}.severity: expected low, medium, or high")
            if not non_empty_string(issue.get("region")):
                errors.append(f"{path}.region: expected non-empty source region")
            string_list(issue.get("element_ids"), f"{path}.element_ids", errors)
            if not non_empty_string(issue.get("observation")):
                errors.append(f"{path}.observation: expected non-empty string")
            if not non_empty_string(issue.get("action")):
                errors.append(f"{path}.action: expected non-empty string")

    verified_renders = validate_render_evidence(
        job,
        record.get("render_evidence"),
        errors,
    )

    if decision == "continue":
        if any(issue.get("severity") == "high" for issue in issues):
            errors.append("decision: continue is not allowed with a high-severity issue")
        if scores.get("scale_and_alignment", -1) < 8:
            errors.append(
                "decision: continue requires scale_and_alignment score of at least 8"
            )
        if scores.get("envelope", -1) < 8:
            errors.append("decision: continue requires envelope score of at least 8")
        for target in pass_targets:
            if scores.get(target, -1) < 7:
                errors.append(
                    f"decision: continue requires target score {target} of at least 7"
                )

    if errors:
        print(
            json.dumps(
                {
                    "recorded": False,
                    "errors": errors,
                    "verified_render_count": len(verified_renders),
                },
                indent=2,
            )
        )
        return 1

    record["recorded_at"] = datetime.now(timezone.utc).isoformat()
    record["render_evidence"] = verified_renders
    history = job / "review" / "review-history.jsonl"
    history.parent.mkdir(parents=True, exist_ok=True)
    with history.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, separators=(",", ":")) + "\n")
    print(
        json.dumps(
            {
                "recorded": True,
                "history": str(history),
                "verified_render_count": len(verified_renders),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
