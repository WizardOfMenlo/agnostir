#!/usr/bin/env python3
"""Create a complete, checksummed reviewer archive tree without altering old releases."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dependencies", type=Path, default=ROOT / "dependencies",
                        help="complete dependency tree prepared by prepare_dependencies.py")
    parser.add_argument("--source-only", action="store_true",
                        help="development convenience only; not the complete reviewer release")
    args = parser.parse_args()
    out = args.output.resolve()
    if not args.source_only:
        for name in ("vendor", "wheels", "cargo-config.toml", "BUILD-DEPENDENCIES.json"):
            if not (args.dependencies / name).exists():
                parser.error(f"missing dependencies/{name}; supply --dependencies PATH")
        info = json.loads((args.dependencies / "BUILD-DEPENDENCIES.json").read_text())
        if info["cargo_lock_sha256"] != sha(ROOT / "Cargo.lock"):
            parser.error("dependency tree does not match current Cargo.lock")
        if len(info["python_wheels"]) != 4:
            parser.error("complete release requires both Linux x86-64 and arm64 wheels")
    out.mkdir(parents=True, exist_ok=False)

    def copy(path, target=None):
        target = out / (target if target is not None else path.relative_to(ROOT))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)

    for name in ("Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "LICENSE", "AI_DISCLOSURE.md",
                 "Dockerfile", ".dockerignore", ".gitattributes", "requirements-analysis.txt",
                 "proof-size-estimate.py", "precomputed_distances.txt"):
        copy(ROOT / name)
    for directory in ("src", "benches", "artifact", "distance-analysis", "LICENSES", "scripts"):
        for path in sorted((ROOT / directory).rglob("*")):
            if (not path.is_file() or path.is_symlink() or path.suffix in {".pyc", ".pdf"}
                or path.name == ".DS_Store"
                or {"__pycache__", ".ipynb_checkpoints"}.intersection(path.parts)):
                continue
            copy(path)
    # The artifact guide is also the archive entry point. Resolve its Markdown
    # links from artifact/ to the distribution root, without changing URLs.
    readme = (ROOT / "artifact/README.md").read_text()
    def link(match):
        target = match.group(1)
        if target.startswith(("http:", "https:", "#", "/")):
            return match.group(0)
        return "](" + (target[3:] if target.startswith("../") else "artifact/" + target) + ")"
    (out / "README.md").write_text(re.sub(r"\]\(([^)]+)\)", link, readme))

    if (ROOT / "artifact_results").is_dir():
        campaigns = [
            ("2026-10-14-prime-four", "paper22"),
            ("2026-10-15-aws-r7a4x-n28", "interleaved28"),
            ("2026-10-16-era-compact", "codeswitch28"),
            ("2026-10-16-submission-validation", "container-validation"),
            ("2026-10-15-proof-size-audit", "proof-size-audit"),
        ]
        for name, label in campaigns:
            base = ROOT / "artifact_results" / name
            for path in sorted(base.rglob("*")):
                rel = path.relative_to(base)
                if (not path.is_file() or path.suffix not in {".csv", ".json", ".txt", ".log", ".md", ".py"}
                    or "local-validation" in rel.parts or path.name == "clippy.log"):
                    continue
                if label == "interleaved28" and any(
                        part.startswith(("era-codeswitch-", "basefold-local-")) for part in rel.parts):
                    continue
                if label == "interleaved28" and path.name == "results.json":
                    rows = [r for r in json.loads(path.read_text())
                            if r["protocol"].startswith("interleaved-")]
                    target = out / "evidence" / label / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(json.dumps(rows, indent=2) + "\n")
                else:
                    copy(path, Path("evidence") / label / rel)
    elif (ROOT / "evidence").is_dir():
        shutil.copytree(ROOT / "evidence", out / "evidence")
    else:
        parser.error("reference evidence missing")
    if not args.source_only:
        shutil.copytree(args.dependencies, out / "dependencies")
        (out / ".cargo").mkdir()
        shutil.copyfile(args.dependencies / "cargo-config.toml", out / ".cargo/config.toml")

    def git(*arguments):
        result = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else None
    metadata = json.loads((ROOT / "artifact/submission.json").read_text())
    head = git("rev-parse", "HEAD")
    version = dict(
        version=metadata["version"], git_commit=head,
        git_status=git("status", "--short"),
        release_tag=metadata.get("release_tag"),
        release_tag_commit=git("rev-parse", metadata.get("release_tag", "HEAD") + "^{commit}"),
        complete_dependencies=not args.source_only,
        note="Commit/tag identify the revised source; SHA256SUMS identifies exact archived files. "
             "Historical measurements retain their own frozen source snapshots.",
        rust_source_sha256={str(p.relative_to(out)): sha(p) for p in sorted((out / "src").rglob("*.rs"))})
    (out / "SOURCE_VERSION.json").write_text(json.dumps(version, indent=2) + "\n")
    if (out / "paper").exists() or any(out.rglob("*.pdf")):
        raise SystemExit("paper PDFs must not enter the source archive")
    subprocess.run([sys.executable, "-B", str(out / "artifact/validate.py"), "manifest", str(out)], check=True)
    subprocess.run([sys.executable, "-B", str(out / "artifact/validate.py"), "evidence", str(out)], check=True)
    print(json.dumps(dict(output=str(out), version=version["version"],
                          complete_dependencies=not args.source_only, git_commit=head)))


if __name__ == "__main__":
    main()
