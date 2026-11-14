#!/usr/bin/env python3
"""Run the HW5 model checker from the project root."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from hw5_mc.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
