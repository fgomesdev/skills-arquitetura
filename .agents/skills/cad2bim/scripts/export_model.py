#!/usr/bin/env python3
"""Portable entry point bundled with the CAD2BIM Agent Skill."""

from __future__ import annotations

from pathlib import Path
import sys


SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT))

from cad2bim_runtime.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
