#!/usr/bin/env python3
"""Verify frozen source archives and their supplied comparison-patch identities."""
import hashlib
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def main():
    metadata = json.loads((HERE / "snapshots.json").read_text())
    originals = {}
    for label, record in metadata["snapshots"].items():
        path = HERE / record["path"]
        if digest(path.read_bytes()) != record["sha256"]:
            raise SystemExit(f"source archive mismatch: {label}")
        with tarfile.open(path, "r:gz") as archive:
            originals[label] = {m.name: digest(archive.extractfile(m).read())
                                for m in archive if m.isfile()}
    comparisons = []
    for path in sorted(HERE.glob("comparison-*.json")):
        report = json.loads(path.read_text())
        for label, record in report["snapshots"].items():
            if originals[label] != record["measured_file_hashes"]:
                raise SystemExit(f"measured source-file hashes mismatch: {label}")
            if digest((HERE / record["patch"]).read_bytes()) != record["patch_sha256"]:
                raise SystemExit(f"patch checksum mismatch: {record['patch']}")
            if report["comparison"].get("revision") == "WORKTREE":
                for name, expected in record["comparison_scoped_file_hashes"].items():
                    if digest((ROOT / name).read_bytes()) != expected:
                        raise SystemExit(f"corrected-tree comparison is stale: {name}")
        comparisons.append(path.name)
    print(json.dumps(dict(verified_source_archives=len(originals), comparisons=comparisons)))


if __name__ == "__main__":
    main()
