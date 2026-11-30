#!/usr/bin/env python3
"""Compare every original measured file with its path in the submitted Git tree.

Unlike the separate Rust/Cargo patches, these supplemental binary-capable diffs
also expose Python, shell, README, documentation and provenance-file changes.
The scope is exactly the original archive paths, without recursively adding
current evidence, vendor directories or new provenance payloads.
"""

import argparse
import hashlib
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def original_files(path):
    files, modes = {}, {}
    with tarfile.open(path, 'r:gz') as archive:
        for member in archive:
            if not member.isfile():
                continue
            name = PurePosixPath(member.name)
            if name.is_absolute() or '..' in name.parts:
                raise ValueError('unsafe original archive member')
            files[member.name] = archive.extractfile(member).read()
            modes[member.name] = member.mode
    return files, modes


def write_tree(directory, files, executable):
    for name, blob in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
        path.chmod(0o755 if executable.get(name, False) else 0o644)


def tree_hashes(directory):
    return {str(path.relative_to(directory)): digest(path.read_bytes())
            for path in directory.rglob('*') if path.is_file()}


def normalize_patch_paths(blob):
    # Only rewrite Git metadata headers, never source lines or binary payloads.
    lines = []
    for line in blob.splitlines(keepends=True):
        if line.startswith((b'diff --git ', b'--- ', b'+++ ', b'Binary files ')):
            for prefix in (b'a/', b'b/'):
                for directory in (b'measured/', b'submitted/'):
                    line = line.replace(prefix + directory, prefix)
        lines.append(line)
    return b''.join(lines)


def verify(report_path):
    report = json.loads(report_path.read_text())
    receipts = {}
    for label, record in report['original_archives'].items():
        archive = HERE / record['archive']
        if digest(archive.read_bytes()) != record['archive_sha256']:
            raise ValueError(f'{label} source archive mismatch')
        files, modes = original_files(archive)
        if {name: digest(blob) for name, blob in files.items()} != record['measured_file_hashes']:
            raise ValueError(f'{label} source-file hash mismatch')
        patch = report_path.parent / record['patch']
        if digest(patch.read_bytes()) != record['patch_sha256']:
            raise ValueError(f'{label} full-source patch checksum mismatch')
        with tempfile.TemporaryDirectory(prefix='era-full-source-verify-') as directory:
            out = Path(directory)
            write_tree(out, files, {name: bool(mode & 0o111) for name, mode in modes.items()})
            subprocess.run(['git', 'apply', '--check', str(patch.resolve())], cwd=out, check=True)
            subprocess.run(['git', 'apply', str(patch.resolve())], cwd=out, check=True)
            if tree_hashes(out) != record['submitted_matching_file_hashes']:
                raise ValueError(f'{label} applied patch does not match submitted file hashes')
            observed_exec = {name: os.access(out / name, os.X_OK)
                             for name in record['submitted_matching_file_hashes']}
            if observed_exec != record['submitted_matching_executable']:
                raise ValueError(f'{label} applied patch executable modes do not match')
        receipts[label] = {'original_files': len(files), 'patch_applies': True,
                           'resulting_hashes_and_executable_modes_match': True}
    return receipts


def generate(revision, label, output):
    revision = git('rev-parse', '--verify', revision + '^{commit}').decode().strip()
    # Object IDs avoid interpreting path names as revision expressions.
    listing = git('ls-tree', '-r', '-z', revision)
    tree = {}
    for entry in listing.split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        if kind == 'blob':
            tree[name.decode()] = (mode, oid)
    snapshots = json.loads((HERE / 'snapshots.json').read_text())['snapshots']
    report = {
        'scope': 'Exactly every regular-file path in each frozen measured archive, '
                 'compared with the same path at the submitted Git revision. '
                 'Deleted paths are shown; later-only files are listed separately, '
                 'not recursively added to these patches.',
        'direction': 'measured source -> original submitted source',
        'submitted_revision': revision,
        'patch_format': 'git diff --no-index --binary --no-renames; standard a/ and b/ paths',
        'no_new_full_size_run': True,
        'original_archives': {},
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, snapshot in snapshots.items():
        path = HERE / snapshot['path']
        if digest(path.read_bytes()) != snapshot['sha256']:
            raise ValueError(f'{name} frozen archive checksum mismatch')
        before, modes = original_files(path)
        after = {name: git('cat-file', 'blob', tree[name][1])
                 for name in before if name in tree}
        after_exec = {name: tree[name][0] == '100755' for name in after}
        with tempfile.TemporaryDirectory(prefix='era-full-source-compare-') as directory:
            temporary = Path(directory)
            write_tree(temporary / 'measured', before,
                       {name: bool(mode & 0o111) for name, mode in modes.items()})
            write_tree(temporary / 'submitted', after, after_exec)
            diff = subprocess.run(
                ['git', 'diff', '--no-index', '--binary', '--no-renames', '--no-color',
                 '--no-ext-diff', '--no-textconv', '--src-prefix=a/', '--dst-prefix=b/',
                 'measured', 'submitted'], cwd=temporary, capture_output=True)
            if diff.returncode not in (0, 1):
                raise RuntimeError(diff.stderr.decode())
            patch_blob = normalize_patch_paths(diff.stdout)
        patch_name = f'{name}-all-original-files-to-{label}.patch'
        (output / patch_name).write_bytes(patch_blob)
        changes = []
        for filename, blob in sorted(before.items()):
            if blob != after.get(filename) or bool(modes[filename] & 0o111) != after_exec.get(filename, False):
                changes.append({
                    'path': filename, 'status': 'removed' if filename not in after else 'modified',
                    'binary': b'\0' in blob or b'\0' in after.get(filename, b''),
                    'measured_sha256': digest(blob),
                    'submitted_sha256': digest(after[filename]) if filename in after else None,
                    'archive_mode': format(modes[filename], '04o'),
                    'submitted_git_mode': tree[filename][0] if filename in after else None})
        # These files remain directly inspectable in the submitted source tree;
        # adding all of them to the patch would obscure the original-file audit.
        additional = {filename: git('cat-file', 'blob', metadata[1])
                      for filename, metadata in tree.items() if filename not in before
                      and filename.startswith(('src/', 'benches/', 'scripts/', 'distance-analysis/'))
                      and filename.endswith(('.rs', '.py', '.sh', '.toml'))}
        report['original_archives'][name] = {
            'archive': snapshot['path'], 'archive_sha256': snapshot['sha256'],
            'original_file_count': len(before), 'changed_or_removed_original_files': changes,
            'patch': patch_name, 'patch_sha256': digest(patch_blob),
            'measured_file_hashes': {filename: digest(blob) for filename, blob in sorted(before.items())},
            'submitted_matching_file_hashes': {filename: digest(blob) for filename, blob in sorted(after.items())},
            'submitted_matching_executable': after_exec,
            'later_maintained_source_files_outside_patch': {
                filename: digest(blob) for filename, blob in sorted(additional.items())}}
    report_path = output / f'full-source-{label}.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    receipts = verify(report_path)
    (output / f'full-source-validation-{label}.json').write_text(json.dumps({
        'submitted_revision': revision, 'no_new_full_size_run': True,
        'checks': receipts}, indent=2) + '\n')
    return receipts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', default='711dd8c')
    parser.add_argument('--label', default='submitted-711dd8c')
    parser.add_argument('--output', type=Path, default=HERE)
    parser.add_argument('--verify', action='store_true', help='verify supplied diffs without a Git checkout')
    args = parser.parse_args()
    if not args.label or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_'
                             for c in args.label):
        parser.error('label must contain only letters, digits, hyphens and underscores')
    receipt = (verify(args.output / f'full-source-{args.label}.json') if args.verify else
               generate(args.revision, args.label, args.output))
    print(json.dumps(receipt, indent=2))
