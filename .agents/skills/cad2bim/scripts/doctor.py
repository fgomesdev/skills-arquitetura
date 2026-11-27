#!/usr/bin/env python3
"""Report CAD2BIM export and review capabilities without changing anything."""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path
import platform
import shutil
import sys


MODULES = {
    "ifcopenshell": ("ifcopenshell", "ifcopenshell"),
    "Pillow": ("PIL.Image", "Pillow"),
    "PyMuPDF": ("fitz", "PyMuPDF"),
    "ezdxf": ("ezdxf", "ezdxf"),
}


def import_status(module_name: str) -> dict[str, str | bool]:
    try:
        module = importlib.import_module(module_name)
    except Exception as error:  # Native wheels can exist but still fail to import.
        return {
            "available": False,
            "error": f"{type(error).__name__}: {error}",
        }
    return {
        "available": True,
        "version": str(
            getattr(module, "__version__", getattr(module, "version", "unknown"))
        ),
    }


def input_requirement(path: Path | None, modules: dict[str, dict[str, str | bool]]) -> dict:
    if path is None:
        return {
            "path": None,
            "supported": None,
            "reason": "No input path supplied; pass --input to check its preparation path.",
        }
    suffix = path.suffix.lower()
    exists = path.is_file()
    if suffix == ".pdf":
        supported = bool(
            modules["PyMuPDF"]["available"] or shutil.which("pdftoppm")
        )
        requirement = "PyMuPDF or pdftoppm"
    elif suffix == ".dxf":
        supported = bool(modules["ezdxf"]["available"])
        requirement = "ezdxf"
    elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        supported = bool(modules["Pillow"]["available"])
        requirement = "Pillow"
    else:
        supported = False
        requirement = "DXF, PDF, PNG, JPG, JPEG, or WEBP input"
    return {
        "path": str(path),
        "exists": exists,
        "format": suffix or None,
        "supported": bool(exists and supported),
        "requires": requirement,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, help="Drawing to check")
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Always exit zero after printing capabilities",
    )
    args = parser.parse_args()

    modules = {
        label: import_status(import_name)
        for label, (import_name, _package_name) in MODULES.items()
    }
    commands = {
        "blender": shutil.which("blender") is not None,
        "freecadcmd": shutil.which("FreeCADCmd") is not None,
        "pdftoppm": shutil.which("pdftoppm") is not None,
    }
    input_check = input_requirement(args.input, modules)
    python_supported = sys.version_info >= (3, 10)
    runtime_path = Path(__file__).resolve().parent.parent / "cad2bim_runtime"
    bundled_exporter = (runtime_path / "exporter.py").is_file()
    ready_for_mesh_exports = bool(python_supported and bundled_exporter)
    ready_for_ifc = bool(
        ready_for_mesh_exports and modules["ifcopenshell"]["available"]
    )
    ready_for_export_bundle = bool(ready_for_ifc and ready_for_mesh_exports)
    ready_for_render_review = bool(
        ready_for_ifc
        and modules["Pillow"]["available"]
        and (commands["blender"] or commands["freecadcmd"])
    )
    blockers = []
    warnings = []
    if not python_supported:
        blockers.append(
            "Python 3.10 or newer is required by the bundled exporter and "
            "current IfcOpenShell wheels."
        )
    if not bundled_exporter:
        blockers.append("The bundled CAD2BIM exporter is missing from this Skill.")
    if not modules["ifcopenshell"]["available"]:
        blockers.append(
            "IfcOpenShell is required for the IFC delivery path. "
            "Install with: python3 -m pip install ifcopenshell"
        )
    if args.input is not None and not input_check["supported"]:
        blockers.append(
            f"Input preparation is unavailable for {args.input}. "
            f"Required: {input_check['requires']}."
        )
    if ready_for_ifc and not ready_for_render_review:
        warnings.append(
            "IFC/GLB/OBJ/STL export is ready, but a mechanical renderer is "
            "still required before claiming visually-reviewed. "
            "Install Pillow plus Blender or FreeCADCmd, or provide an equivalent "
            "host-approved renderer."
        )

    report = {
        "python": {
            "version": platform.python_version(),
            "supported": python_supported,
        },
        "modules": modules,
        "commands": commands,
        "input": input_check,
        "policy": {
            "vision_required": True,
            "semantic_fallback_allowed": False,
            "exporter_reads_drawings": False,
        },
        "bundled_exporter": bundled_exporter,
        "supported_exports": ["ifc", "glb", "obj", "stl"],
        "ready_for_mesh_exports": ready_for_mesh_exports,
        "ready_for_ifc": ready_for_ifc,
        "ready_for_export_bundle": ready_for_export_bundle,
        "ready_for_render_review": ready_for_render_review,
        "blockers": blockers,
        "warnings": warnings,
    }
    print(json.dumps(report, indent=2))
    return 0 if args.report_only or not blockers else 1


if __name__ == "__main__":
    raise SystemExit(main())
