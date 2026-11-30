#!/usr/bin/env python3
"""Check the runtime, pinned numerical packages and mode-specific free memory."""
import argparse
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Python >=3.11 is required, including for evidence verification.")
from resources import preflight

ROOT = Path(__file__).resolve().parents[1]
# Allowances include headroom; they are not measured process RSS.
MEMORY_GIB = dict(evidence=1, paper=1, **{"paper-search": 1},
                  check=8, smoke=8, paper22=2.5,
                  interleaved28=70, codeswitch28=112, full28=112)
ANALYTICAL = {"evidence", "paper", "paper-search"}
PINNED_PYTHON = {"numpy": "2.4.1", "scipy": "1.17.0"}


def check_packages():
    versions = {}
    for name, expected in PINNED_PYTHON.items():
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as error:
            raise RuntimeError(f"missing {name}; run bash artifact/setup.sh") from error
        if versions[name] != expected:
            raise RuntimeError(f"{name} {expected} required; found {versions[name]}")
    return versions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MEMORY_GIB, default="smoke")
    parser.add_argument("--skip-python-packages", action="store_true")
    parser.add_argument("--check-binaries", action="store_true")
    args = parser.parse_args()
    if sys.platform not in ("linux", "darwin"):
        parser.error("native execution supports Linux/WSL and macOS; use WSL or Docker on Windows")
    receipt = dict(platform=platform.platform(), machine=platform.machine(),
                   python=sys.version.split()[0], mode=args.mode,
                   memory=preflight(int(MEMORY_GIB[args.mode] * (1 << 30))))
    if args.mode not in ANALYTICAL:
        for tool in ("rustc", "cargo"):
            if shutil.which(tool) is None:
                raise RuntimeError(f"{tool} missing; install Rust 1.92.0 with rustup")
            version = subprocess.check_output([tool, "--version"], cwd=ROOT, text=True).strip()
            if version.split()[1] != "1.92.0":
                raise RuntimeError(f"Rust/Cargo 1.92.0 required, got: {version}")
            receipt[tool] = version
        if shutil.which("cc") is None:
            raise RuntimeError("C toolchain missing; install build-essential (Linux) or Xcode command line tools (macOS)")
        if args.check_binaries and args.mode != "check":
            for name in ("interleaved_iopp", "compare_iopps"):
                if not (ROOT / "target/release" / name).is_file():
                    raise RuntimeError(f"missing release binary {name}; run bash artifact/setup.sh")
    if args.mode != "evidence" and not args.skip_python_packages:
        receipt["python_packages"] = check_packages()
    receipt["rustup_toolchain_override"] = os.environ.get("RUSTUP_TOOLCHAIN")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Preflight failed: {error}") from error
