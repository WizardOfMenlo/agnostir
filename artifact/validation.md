# Container validation

The native Docker configuration was tested on the same on-demand AWS
r7a.4xlarge used for the additional reference measurements, on October 16,
2026. It used the digest-pinned Rust 1.92.0 / Debian bookworm base,
`RUSTFLAGS=-C target-cpu=native`, the vendored locked Cargo dependencies,
and Linux CPython 3.11 NumPy/SciPy wheels. Runtime networking was disabled.
The portable default compiler configuration is supplied, but the timed
container validation used the explicit native build command in the README.

The smoke and paper-sized modes used 8 CPU capacity and an 8 GiB memory cap.
The full-size pair used 16 CPU capacity, 16 Rayon workers, and a 120 GiB cap.
Every benchmark used one warmup and one measured sample.

Checks performed:

- 204 Rust library tests with default features; 203 without default features.
- 18 numerical distance tests and two planning-model tests.
- Calibration and six reduced-size smoke proofs, all accepted.
- Four 2^22 common-interleaved proofs, all accepted and byte-identical by
  SHA-256 to their historical reference files.
- The two 2^28 IOPP proofs, both accepted and SHA-256-identical to their
  previous full-size references.

This validates the packaged commands and proof identity. The original four
2^28 common-interleaved measurements were retained from native AWS runs;
they were not rerun at full size inside Docker. Their paper-sized
configurations were rerun in the container. The main reference table keeps
the earlier measurements separate from this container validation.

## Full-size container results

| IOPP | Commit s | Evaluation s | Total prover s | Verify ms | Proof bytes | Peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| era-corrected | 26.187 | 57.627 | 83.814 | 38.381 | 3,622,568 | 87.129 |
| basefold-local | 18.820 | 18.660 | 37.480 | 56.416 | 6,004,040 | 44.277 |

Raw validation CSVs, profiles, test/build logs, environment data, and proof
hashes are in `evidence/container-validation/`. All 70 files of the complete
container validation record were downloaded and hash-verified before the
instance was released to the user. The separate local backup also preserves
the four completed AWS campaigns, their proofs, original source snapshots,
and measured binaries (280 files verified).

At initial packaging, all 50 Rust source files matched the previously
measured optimized implementation; see the naming update below for later edits. Packaging adds the MIT license and Cargo
license metadata, the Docker workflow, reviewer scripts, and documentation.
The timed container binaries used this MIT Cargo metadata. Documentation and
license inventories finalized after validation do not change the binaries.

## Repository cleanup follow-up

The later cleanup leaves scientific Rust source and final parameters unchanged.
It removes superseded launchers and duplicate payloads, aligns the generic
runner defaults with 16 workers and 112 GiB, and makes the proof-size audit's
input local to its script. Small reruns also retain source snapshots, including
uncommitted files, and final manifests cover all generated validation records. The refreshed source package is validated separately
by checksum, dry-run command inspection and the audit reproduction. The AWS
Docker measurements above are preserved rather than rerun for these file and
Python tooling changes.

Local follow-up passed the same 204/203 Rust and 18+2 Python tests, all six
smoke proofs, a 480-file source-snapshot check, the six-case dry run, and exact
reproduction of the saved proof-size audit from the package. The check receipt
is `artifact/cleanup-validation.json`.

## Naming update

The active Cargo package, Rust imports, tuning-variable names, documentation,
image tags and release filenames now use ERA terminology. Historical domain
labels and raw evidence are retained to preserve proof compatibility and
provenance. Thus source-file hashes after this naming update differ from the
measured snapshot where imports or tuning-variable names changed; the protocol,
parameters and serializer are unchanged. The original AWS timings continue to
refer to their retained measured snapshots, not a new AWS run.

Renaming validation passed 204 default-feature and 203 serial library tests,
18 distance tests, two model tests, six smoke proofs, direct byte comparison
of the two IOPP smoke proofs before/after renaming, and SHA-256 identity for
all four paper-sized 2^22 proofs. Each benchmark used one warmup and one
sample. See `artifact/naming-validation.json` for the receipt.

## AI disclosure update

The subsequent disclosure release identifies GPT-6 Astra through OpenAI Codex
and its role in nearly all final original artifact code and content, based on
the paper's human-written algorithm descriptions. Prominent README notices,
submission metadata, and the supplementary scope/prompt/revision account were
updated. This update changes documentation and a packaging link rewrite only;
scientific sources, dependencies, parameters, measured evidence, and expected
proof hashes are unchanged from the naming release. It introduces no new
benchmark or test-result claims.

## Final README consistency pass

The final README revision describes both maintained experiments, distinguishes
the paper-sized and full-size results, labels superseded campaign measurements,
and lists the main and optional submission contents. Repository and distribution
paths are distinguished explicitly. The documented full-size plan, timing and
proof-size tables, README links, and packaged evidence commands are checked
against the retained records. This is a documentation update; scientific
sources, parameters, expected proof hashes and measured CSVs remain unchanged.

## Submission refresh: full paper and original notebook

The earlier `-submission` release included the 79-page full paper, with the
main content ending on page 29, current GitHub links, and the AWS measurements
in Tables 3, 4, and 6. Table 5 and Figure 7 retain the analytical estimates.
The paper map and README references now follow that version. The benchmark
Dockerfile, Rust sources, numerical analysis scripts, final parameters, raw
measurements, and expected proof hashes are unchanged from `-final`.

The original `distance-analysis/exponent-behavior.ipynb` was restored from the
old analysis repository with its calculation/plotting cells unchanged. It has
a Python 3 kernel, a provenance/introduction cell, and pinned optional Jupyter
requirements. All notebook cells executed successfully in a temporary Python
environment; the widget state contained the four-panel plot and no errors.
Its exponent, both derivatives, and split-term sum agreed with the current
ERA implementation at twelve feasible parameter points (tolerance 1e-12).
This is a functional check, not a proof of a distance bound.

The notebook is included as optional explanatory material. Its Jupyter
dependencies are installed separately; the benchmark Docker workflow does
not need them. Generated notebook checkpoint directories are excluded from
Docker context and source packaging. No Docker rebuild or performance rerun
is claimed for this documentation/notebook refresh.


## Submission layout restored to LLNCS

The current `-submission-llncs` release restores `\fullfalse` and the previous
LLNCS formatting. The complete PDF is 84 pages, with the main content ending
on page 30. It retains the current chapters, AWS results, GitHub links,
notebook reference, and appendix proofs. All 131 existing labels and 43 local
TeX inputs are retained; all eleven restated statements keep their original
numbers. All 389 named internal links resolve, and all ten measured timing
and proof-size rows are present in the rebuilt PDF.

The bundled PDF and paper map use this layout. Code, benchmark parameters,
notebook, dependencies, Dockerfile, and measurement evidence are unchanged
from `-submission`. This is a paper-layout and packaging update; it introduces
no new benchmark or Docker execution claims.


## November 30 reviewer revision

Fresh native validation is recorded in [review-validation/](review-validation/README.md).
The 204 parallel /203 serial Rust tests pass; all six reduced-size and all four
paper-sized proofs match the AWS digests after the licensing/dependency changes.
The paper22 wrapper and automatic comparison passed221 checks. The complete
numerical sparse-base and joint search was regenerated successfully, including
213 checks from the complete unpacked artifact. The preview package's 13,103 manifest
entries verified; the final archive's SHA256SUMS defines its full inventory. Plain offline Cargo metadata left the canonical lockfile unchanged.
The revised Docker recipe is pinned to a dated Debian snapshot but has not been
rebuilt here; earlier Docker claims above refer to their unchanged historical
records. No new2^28 timing or validated32GiB advantage is claimed.
The paper PDF is excluded from the revised source archive, and the Figure7
scientific correction is provided separately without editing the manuscript.
