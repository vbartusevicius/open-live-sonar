#!/usr/bin/env python3
"""Top-level CLI wrapper for Colorlight i9 v7.2 (32ch / 128ch) Verilog export and ECP5 synthesis."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fls_fpga.build import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
