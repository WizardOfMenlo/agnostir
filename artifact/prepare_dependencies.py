#!/usr/bin/env python3
"""Build the archived dependency tree from a retained vendor bundle and Cargo.lock.

No dependency resolution or upgrades occur. Optional wheel acquisition uses
official PyPI release metadata and verifies its published SHA-256 digests.
"""
import argparse
import hashlib
import json
import shutil
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {"numpy": "2.4.1", "scipy": "1.17.0"}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--from-directory", type=Path, required=True,
                        help="retained dependencies/ containing vendor, wheels and notices")
    parser.add_argument("--download-linux-wheels", action="store_true")
    args = parser.parse_args()
    source, out = args.from_directory.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    lock = tomllib.loads((ROOT / "Cargo.lock").read_text())
    expected = {(p["name"], p["version"]): p for p in lock["package"] if "source" in p}
    copied = set()
    for directory in sorted((source / "vendor").iterdir()):
        manifest = directory / "Cargo.toml"
        if not manifest.is_file():
            continue
        package = tomllib.loads(manifest.read_text())["package"]
        key = package["name"], package["version"]
        if key not in expected:
            continue
        checksum = json.loads((directory / ".cargo-checksum.json").read_text())
        if "checksum" in expected[key] and checksum["package"] != expected[key]["checksum"]:
            raise SystemExit(f"vendor package checksum differs from lock: {key}")
        shutil.copytree(directory, out / "vendor" / directory.name)
        copied.add(key)
    if copied != set(expected):
        raise SystemExit(f"missing locked packages: {set(expected) - copied}")
    shutil.copyfile(source / "cargo-config.toml", out / "cargo-config.toml")
    shutil.copytree(ROOT / "artifact/dependency-licenses", out / "licenses")
    wheels = out / "wheels"
    wheels.mkdir()
    for wheel in sorted((source / "wheels").glob("*.whl")):
        shutil.copyfile(wheel, wheels / wheel.name)
    wheel_records = []
    for package, version in VERSIONS.items():
        if args.download_linux_wheels:
            request = urllib.request.Request(f"https://pypi.org/pypi/{package}/{version}/json",
                                             headers={"User-Agent": "ERA-artifact-dependency-archive"})
            with urllib.request.urlopen(request, timeout=60) as response:
                release = json.load(response)
            selected = [r for r in release["urls"]
                        if "-cp311-cp311-manylinux_" in r["filename"]
                        and r["filename"].endswith(("_x86_64.whl", "_aarch64.whl"))]
            if len(selected) != 2:
                raise SystemExit(f"expected two Linux CPython3.11 wheels for {package}, got {len(selected)}")
            for record in selected:
                target = wheels / record["filename"]
                if not target.exists():
                    with urllib.request.urlopen(record["url"], timeout=120) as response, target.open("xb") as stream:
                        shutil.copyfileobj(response, stream)
                if sha(target) != record["digests"]["sha256"]:
                    raise SystemExit(f"PyPI checksum mismatch: {target.name}")
        for wheel in sorted(wheels.glob(f"{package}-{version}-*.whl")):
            notices = []
            with zipfile.ZipFile(wheel) as archive:
                for name in archive.namelist():
                    path = Path(name)
                    if (".dist-info" not in name or name.endswith("/") or
                        not any(term in name.lower() for term in ("license", "copying", "notice"))):
                        continue
                    if path.is_absolute() or ".." in path.parts:
                        raise SystemExit("unsafe wheel notice path")
                    target = out / "licenses/python" / wheel.name / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(name))
                    notices.append(str(target.relative_to(out / "licenses")))
            wheel_records.append(dict(wheel=wheel.name, sha256=sha(wheel), notices=notices))
    (out / "python-dependencies.json").write_text(json.dumps(wheel_records, indent=2) + "\n")
    (out / "BUILD-DEPENDENCIES.json").write_text(json.dumps(dict(
        cargo_lock_sha256=sha(ROOT / "Cargo.lock"), rust_packages=len(copied),
        python_wheels=wheel_records, offline_python="CPython3.11 Linux x86-64 and arm64",
        source_manifest_sha256=sha(source / "SHA256SUMS"),
        os_image="Rust/Debian image and dated Debian snapshot acquired separately"),
        indent=2) + "\n")
    with (out / "SHA256SUMS").open("w") as sums:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path != out / "SHA256SUMS":
                sums.write(f"{sha(path)}  {path.relative_to(out)}\n")
    print(json.dumps(dict(output=str(out), rust_packages=len(copied), wheels=len(wheel_records))))


if __name__ == "__main__":
    main()
