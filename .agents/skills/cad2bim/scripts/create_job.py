#!/usr/bin/env python3
"""Create an isolated, traceable CAD2BIM job without interpreting the source."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    source = args.source.expanduser().resolve()
    out = args.out.expanduser().resolve()
    if not source.is_file():
        parser.error(f"source is not a file: {source}")
    if out.exists() and any(out.iterdir()):
        parser.error(f"output directory is not empty: {out}")

    for relative in (
        "source",
        "evidence",
        "reconstruction",
        "output",
        "review",
    ):
        (out / relative).mkdir(parents=True, exist_ok=True)

    copied = out / "source" / source.name
    shutil.copy2(source, copied)
    manifest = {
        "schema_version": "0.1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "original_name": source.name,
            "job_path": str(copied.relative_to(out)),
            "extension": source.suffix.lower(),
            "bytes": source.stat().st_size,
            "sha256": sha256(source),
        },
        "semantic_interpretation": "not_performed",
    }
    (out / "evidence" / "input-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    (out / "review" / "review-history.jsonl").touch()
    print(
        json.dumps(
            {"job": str(out), "manifest": "evidence/input-manifest.json"},
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
