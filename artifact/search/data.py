"""Read and verify the frozen numerical search grids shipped with the artifact."""

import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def grid_bytes(name):
    """Return original JSON bytes after checking compressed and raw SHA-256."""
    name = name.removesuffix('.json.gz').removesuffix('-grid')
    metadata = json.loads((ROOT / 'provenance.json').read_text())['grids'][name]
    compressed = (ROOT / metadata['path']).read_bytes()
    if hashlib.sha256(compressed).hexdigest() != metadata['compressed_sha256']:
        raise ValueError(f'{name} compressed grid checksum mismatch')
    raw = gzip.decompress(compressed)
    if len(raw) != metadata['raw_bytes'] or hashlib.sha256(raw).hexdigest() != metadata['raw_sha256']:
        raise ValueError(f'{name} original grid checksum mismatch')
    return raw


def load_grid(name):
    """Load 'base'/'joint' (also accepts 'base-grid'/'joint-grid')."""
    return json.loads(grid_bytes(name))


def materialize_grid(name, directory):
    """Write verified original bytes into a caller-owned temporary directory."""
    name = name.removesuffix('.json.gz').removesuffix('-grid')
    path = Path(directory) / f'{name}-grid.json'
    path.write_bytes(grid_bytes(name))
    return path
