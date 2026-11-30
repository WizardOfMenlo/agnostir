#!/usr/bin/env python3
"""Generate reviewable Rust/Cargo diffs from frozen measured source snapshots.

The default comparison is the original submitted Git tree, 711dd8c. Use
--revision WORKTREE --label corrected to audit subsequent local corrections.
Frozen archives are verified and are never edited. No build or benchmark runs.
"""

import argparse
import difflib
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def in_scope(name):
    return name in ('Cargo.toml', 'Cargo.lock') or (
        name.startswith(('src/', 'benches/')) and name.endswith('.rs'))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def submitted_files(revision):
    if revision == 'WORKTREE':
        names = [str(path.relative_to(ROOT)) for directory in ('src', 'benches')
                 for path in (ROOT / directory).rglob('*.rs')]
        names += ['Cargo.toml', 'Cargo.lock']
        return {name: (ROOT / name).read_bytes() for name in names}, {
            'revision': 'WORKTREE', 'git_base': git('rev-parse', 'HEAD').decode().strip(),
            'git_status': git('status', '--short').decode()}
    revision = git('rev-parse', '--verify', revision + '^{commit}').decode().strip()
    names = git('ls-tree', '-r', '--name-only', revision, '--',
                'src', 'benches', 'Cargo.toml', 'Cargo.lock').decode().splitlines()
    return {name: git('show', revision + ':' + name) for name in names if in_scope(name)}, {
        'revision': revision}


def generate(revision, label, output):
    submitted, identity = submitted_files(revision)
    manifest = json.loads((HERE / 'snapshots.json').read_text())
    report = {
        'scope': 'Every Rust file under src/ and benches/, plus Cargo.toml and Cargo.lock. '
                 'Original full archives retain remaining source, scripts, documentation and notices.',
        'direction': 'measured source -> comparison tree',
        'comparison': identity,
        'no_new_full_size_run': True,
        'snapshots': {},
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, metadata in manifest['snapshots'].items():
        archive = HERE / metadata['path']
        if digest(archive.read_bytes()) != metadata['sha256']:
            raise ValueError(f'{name} measured source archive checksum mismatch')
        with tarfile.open(archive, 'r:gz') as source:
            all_original = {member.name: source.extractfile(member).read()
                            for member in source if member.isfile()}
        original = {path: blob for path, blob in all_original.items() if in_scope(path)}
        changes, patch = [], []
        for path in sorted(original.keys() | submitted.keys()):
            before, after = original.get(path), submitted.get(path)
            if before == after:
                continue
            patch.append(f'diff --git a/{path} b/{path}\n')
            if before is None:
                patch.append('new file mode 100644\n')
            elif after is None:
                patch.append('deleted file mode 100644\n')
            patch.extend(difflib.unified_diff(
                before.decode().splitlines(keepends=True) if before is not None else [],
                after.decode().splitlines(keepends=True) if after is not None else [],
                fromfile=f'a/{path}' if before is not None else '/dev/null',
                tofile=f'b/{path}' if after is not None else '/dev/null'))
            changes.append({'path': path,
                            'status': 'added' if before is None else 'removed' if after is None else 'modified',
                            'measured_sha256': digest(before) if before is not None else None,
                            'comparison_sha256': digest(after) if after is not None else None})
        patch_name = f'{name}-to-{label}.patch'
        patch_blob = ''.join(patch).encode()
        (output / patch_name).write_bytes(patch_blob)
        report['snapshots'][name] = {
            'source_archive': metadata['path'], 'source_archive_sha256': metadata['sha256'],
            'patch': patch_name, 'patch_sha256': digest(patch_blob),
            'measured_file_hashes': {p: digest(b) for p, b in sorted(all_original.items())},
            'comparison_scoped_file_hashes': {p: digest(b) for p, b in sorted(submitted.items())},
            'changed_rust_files': sum(c['path'].endswith('.rs') for c in changes),
            'changes': changes}
    path = output / f'comparison-{label}.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', default='711dd8c')
    parser.add_argument('--label', default='submitted-711dd8c')
    parser.add_argument('--output', type=Path, default=HERE)
    args = parser.parse_args()
    if not args.label or any(character not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_'
                             for character in args.label):
        parser.error('label must contain only letters, digits, hyphens and underscores')
    report = generate(args.revision, args.label, args.output)
    print(json.dumps({name: {'changed_rust_files': record['changed_rust_files'],
                             'patch': record['patch']}
                      for name, record in report['snapshots'].items()}, indent=2))
