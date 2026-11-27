"""Command-line interface for the CAD2BIM deterministic exporter."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .exporter import ExportError, SUPPORTED_FORMATS, export_bundle


def parse_formats(value: str) -> tuple[str, ...]:
    formats = tuple(item.strip().lower() for item in value.split(",") if item.strip())
    unknown = sorted(set(formats) - set(SUPPORTED_FORMATS))
    if unknown:
        raise argparse.ArgumentTypeError(
            f"unsupported format(s): {', '.join(unknown)}; "
            f"choose from {', '.join(SUPPORTED_FORMATS)}"
        )
    if not formats:
        raise argparse.ArgumentTypeError("at least one export format is required")
    return tuple(dict.fromkeys(formats))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cad2bim-export",
        description=(
            "Serialize an explicit LLM/VLM-authored model spec to IFC, GLB, "
            "OBJ, and STL. This command never reads or interprets drawings."
        ),
    )
    parser.add_argument("spec", type=Path, help="Explicit model-spec.json")
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output directory",
    )
    parser.add_argument(
        "--formats",
        type=parse_formats,
        default=SUPPORTED_FORMATS,
        metavar="ifc,glb,obj,stl",
        help="Comma-separated formats; defaults to all four",
    )
    parser.add_argument(
        "--stem",
        default="model",
        help="Output filename stem; defaults to model",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        summary = export_bundle(
            args.spec,
            args.out,
            formats=args.formats,
            stem=args.stem,
        )
    except (ExportError, OSError, ValueError) as error:
        print(
            json.dumps(
                {
                    "exported": False,
                    "error": str(error),
                    "semantic_inference": False,
                },
                indent=2,
            )
        )
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
