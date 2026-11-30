# Third-party software

The MIT license at the root covers the authors' original project code. It does
not replace the licenses or attribution notices for inherited source files,
dependencies, or the separately retained paper.

## WHIR source adapted in this repository

All eight Rust files in `src/poly_utils/` are derived from the corresponding
polynomial utilities in [WHIR](https://github.com/WizardOfMenlo/whir), whose
current upstream location is [worldfnd/whir](https://github.com/worldfnd/whir).
They are used by the evaluation arguments, sumchecks, and codeswitching code.
These are inherited implementations with local modifications, not original
AI-generated implementations.

Copyright (c) 2024 Gal Arnon, Alessandro Chiesa, Giacomo Fenzi, Eylon Yogev

The upstream license choice is **MIT OR Apache-2.0**. Both complete upstream
license texts and the copyright notice are retained in `LICENSES/WHIR/`:
`LICENSE-MIT`, `LICENSE-APACHE`, and `NOTICE`. Each adapted file identifies its
origin and local changes. The exact original import revision was not recorded;
the notice documents an immutable upstream comparison revision without claiming
that it was the original import revision. Source comparisons and these notice
additions do not change the polynomial routines used in the measurements.

## Active dependencies

Rust dependencies are recorded with exact versions, source URLs/commit IDs,
and their declared SPDX licenses in `artifact/rust-dependencies.json`.
The Cargo.lock file is authoritative for resolution. Plonky3 is pinned to the
commit resolved from `a9d5bbb`; its source is used unmodified. Arkworks supplies
the secp256k1 scalar field; BLAKE3 supplies hashing; Rayon supplies parallelism.

The complete reviewer archive includes Cargo vendor directories
and their original license notices. `dependencies/licenses/` adds upstream
workspace notices for git packages whose vendored crate folders omit them.
Copies of discovered license/copyright notices are also included under
`artifact/dependency-licenses/` in the main submission, indexed by dependency. Where upstream distributions provide only license
declarations in README files, those original notices are retained alongside
the SPDX declarations. The inventory does not substitute a new license for
the upstream terms.

The current Cargo manifest and lockfile do not include `rip_shuffle`. The
unused `EraCode::encode_rip` and `encode_rip_profiled` profiling variants and
their calls in `src/bin/main.rs` were removed with that dependency. The measured
`interleaved_iopp` and `compare_iopps` binaries used the stored-permutation ERA
paths and did not call those profiling variants.

Historical source snapshots and the original dependency archive may still
contain `rip_shuffle` 0.2.0, declared GPL-3.0-or-later, and its original GPL
notice. Those historical records retain their original license terms; the
dependency removal does not relabel or rewrite them. The dependency inventory
and dependency notices in the revised artifact describe the current build.
`LICENSES/HISTORICAL/rip_shuffle-0.2.0/` separately preserves the original GPL
text for inspection of those historical records; it is not an active dependency.

## Python and system packages

Python dependencies are NumPy 2.4.1 and SciPy 1.17.0. The bundled Linux/CPython
3.11 x86-64 and arm64 wheels contain their licenses and the notices for bundled numerical
libraries. Their exact filenames and SHA-256 values are recorded in the
dependency manifest. Python package metadata declares BSD-family licensing;
consult the included full notices for bundled components.

The optional `distance-analysis/exponent-behavior.ipynb` additionally uses
JupyterLab, Matplotlib, and ipywidgets, with direct versions pinned in
`distance-analysis/requirements-notebook.txt`. These packages and their
transitive dependencies are installed separately for the interactive notebook;
they are not bundled in the benchmark image or optional dependency archive.

The Dockerfile fetches the digest-pinned official Rust/Debian base and Debian packages
from dated snapshot repositories. The main artifact does not redistribute that OS image.
System package versions and compiler/Python versions from the tested image are
retained with container validation logs. Building requires network access for
those OS packages even when the language dependency archive is supplied.
