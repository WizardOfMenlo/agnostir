# Original measured sources and submitted-source differences

The two frozen source archives in this directory are the authoritative sources
used for the original full-size measurements. They were recovered locally from
the previously optional evidence archive, checked against its SHA-256 manifest,
and copied without alteration. `snapshots.json` records their hashes, original
archive member names, and campaign identities. No new 2^28 run is claimed.

| Archive | Measurement | SHA-256 |
| --- | --- | --- |
| `table4-source.tar.gz` | October 15 common interleaved comparison, Table 4 | `37a3a74abdba658d8f9a0f6c6477f2d69a513aeeee67edf25f3d4b96f7bde458` |
| `table6-source.tar.gz` | October 16 compact ERA/local BaseFold comparison, Table 6 | `5f48761e135028aebd469d4e6a406a4f3e0de1b3cede18ad6cec73a38e97d82d` |

`table4-to-submitted-711dd8c.patch` and
`table6-to-submitted-711dd8c.patch` compare **measured source to the original
submitted Git tree**, commit `711dd8c`. They cover every Rust file under `src/`
and `benches/`, plus `Cargo.toml` and `Cargo.lock`. They are not the old
`source.patch` files that compared a measurement against its earlier development
base. `comparison-submitted-711dd8c.json` includes the full measured-file hashes,
comparison-file hashes, changed-file list, scope, and patch checksums.

Supplementary complete-original-file comparisons are
`table4-all-original-files-to-submitted-711dd8c.patch` and
`table6-all-original-files-to-submitted-711dd8c.patch`. These binary-capable Git
patches cover **every regular file originally present** in the measured archives
(104 files for Table 4, 114 for Table 6), including Python scripts, shell
launchers, README/documentation, requirements, historical provenance/patch files,
and the binary metadata file. A path absent from the submitted tree is shown as
deleted. `full-source-submitted-711dd8c.json` records all original and matching
submitted hashes, executable modes, changed/deleted paths, patch checksums, and
later maintained source files outside the original-path scope. Both full patches
were applied to fresh original trees: every resulting file hash and executable
mode matched the corresponding paths at `711dd8c`.

This scope intentionally does not add the entire later repository, raw evidence,
vendor tree, or recursively embedded provenance archives to a historical patch.
Later-only maintained source files are listed with hashes in the supplemental
manifest and are directly inspectable in the supplied submitted/current source
tree. The original archive and full patches allow review of Python, parameter,
script and documentation changes without obtaining the original Git checkout;
the concise Rust/Cargo patches above remain unchanged.

The Table 6 comparison changes eleven Rust files: crate/import renaming and
import ordering in binaries/benches; tuning-variable names in the ERA encoders;
and wire-compatibility comments. The original transcript domain labels remain
fixed. The Table 4 comparison includes later sparse-base and compact-prover/
verifier development; its complete patch and archived source should be used
when reviewing historical results. Neither patch establishes fresh timings for
the corrected artifact.

The archives retain the original project names, source notices and dependency
declarations, including historical licensing problems. They are frozen review
evidence, not the corrected build tree. Applicable third-party notices supplied
with the artifact also apply to reused historical source; see
[THIRD_PARTY.md](../THIRD_PARTY.md). Do not remove or rewrite original notices
inside the snapshots when applying licensing corrections to the active tree.

From the **MacBook zsh shell**, or a **Linux/WSL shell** in this repository:

```sh
# Reproduce the original submitted-tree comparisons in a fresh directory.
python3 -B artifact/provenance/generate.py --revision 711dd8c \
  --label submitted-711dd8c --output /tmp/era-source-comparison

# Review subsequent corrections separately; keep the original baseline intact.
python3 -B artifact/provenance/generate.py --revision WORKTREE \
  --label corrected --output /tmp/era-corrected-source-comparison

# Regenerate every original-file difference, including binary changes.
python3 -B artifact/provenance/generate_full.py --revision 711dd8c \
  --label submitted-711dd8c --output /tmp/era-full-source-comparison

# Verify the supplied complete patches without original Git history.
# Requires the Git executable for patch application, not a repository checkout.
python3 -B artifact/provenance/generate_full.py --verify
```

The first command requires the Git checkout. The already generated patches,
hash manifests, and original source archives are shipped for archive reviewers
who have no Git history. The second command records a Git base/status and hashes
the current working files; it does not claim that an uncommitted tree is a
published revision. The generator performs no compilation or experiment.
