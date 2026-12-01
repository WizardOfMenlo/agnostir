# ERA codes and IOPP experiments

Artifact for [Field-Agnostic SNARKs with Small Proofs via Encode-Repeat-Accumulate (ERA) Codes](https://eprint.iacr.org/2026/864).
It implements a common interleaved evaluation argument for ERA, BaseFold-code,
Brakedown and EA, plus ERA codeswitching and a local recursive BaseFold IOPP.

**Code provenance:** All eight `src/poly_utils/` files are adapted from WHIR,
copyright (c) 2024 Gal Arnon, Alessandro Chiesa, Giacomo Fenzi and Eylon Yogev,
under MIT OR Apache-2.0. See [upstream notices and licenses](LICENSES/WHIR/NOTICE).
Original project code is [MIT licensed](LICENSE); the unused RipShuffle profiling
dependency has been removed from the active build.

**AI disclosure:** GPT-6 Astra through OpenAI Codex generated or substantially
revised nearly all original project code and documentation. Inherited WHIR implementations
are excluded from that authorship claim; see [the detailed disclosure](AI_DISCLOSURE.md).

## Start here

The [evaluator guide](artifact/README.md) gives installation, commands, memory
allowances and outputs. Docker is the reference installation route. Native
Linux, macOS and WSL Bash are also supported. Python **3.11+** is required even
for checksum verification; numerical modes use NumPy **2.4.1** and SciPy **1.17.0**.
Rust **1.92.0** is pinned by `rust-toolchain.toml`.

The revised Docker recipe passed validation on **December 1, 2026**, on the
author's Windows desktop through Ubuntu WSL2, `linux/amd64`, Docker **29.10.1**.
The [Docker record](artifact/docker-validation/README.md) identifies the frozen
`23bde19` source archive, SHA-256
`1de7f113283acac7d82d8201a6098fc880047e7a6a50dbe534ec6df28a45f988`.
It passed 218 `paper` and 226 `paper22` checks, with all ten fresh proof hashes
matching their references, plus 204/203 Rust tests and 25 distance + 2 model +
12 artifact Python tests.
Runtime containers used `--network none`; build-time image/toolchain and apt
acquisition used networking. Revised arm64 validation was not rerun.

From a **Linux/macOS terminal or WSL Bash**, at the artifact root:

```sh
# Regenerate analysis and compare saved measurements; no Rust benchmark runs.
bash artifact/setup.sh paper
bash artifact/run.sh paper results/paper-review

# Build and run reduced-size functional proofs; requires 8 GiB free RAM.
bash artifact/setup.sh smoke
bash artifact/run.sh smoke results/smoke-review
```

Use a fresh output directory for each run. `setup.sh MODE --check-only` checks
requirements without installing packages or building. The complete distribution
bundles Cargo vendor sources and CPython 3.11 Linux x86-64/arm64 wheels; use
`setup.sh MODE --offline` with those installed platform/toolchain prerequisites.
Native macOS Python wheels are not bundled. See the guide for Docker commands.

| Command mode | Result |
| --- | --- |
| `evidence` | Verify the unpacked distribution's checksums; inspect saved evidence. |
| `paper` | Tables 1/5, corrected Figure 7, Tables 4/6 parameter choices, and saved-versus-paper measurement comparisons. |
| `paper-search` | Also recompute the expensive numerical sparse-base search grid. |
| `check` / `smoke` | Tests/calibration; smoke additionally generates six reduced-size proofs. |
| `paper22` | Regenerate Table 3's four proofs and compare with paper values/hashes. |
| `interleaved28` | Regenerate Table 4; needs 70 GiB free RAM. |
| `codeswitch28` / `full28` | Regenerate Table 6 / all six large cases; needs 112 GiB free RAM. |

## Corrections and retained evidence

**Figure 7 is corrected.** Historical ERA candidates used equal-size chains.
The strict optimizer now separates the ERA minimum exponent `19` from terminal
BaseFold's minimum `18` (`--min-basefold-k-exp`, default `18`). At `2^24`, the
strict `(19,18)` estimate is **2,599.616 KB for ERA versus 3,376.288 KB for BaseFold**.
The earlier 5,362.784 KB result restricted the terminal minimum to `19`.
These are analytical estimates, not serialized proof lengths.
The [correction record](artifact/paper-corrections.md) explains the legacy
reproducer, whose exact original producing revision is not established, and
provides the prepared manuscript changes. No paper TeX edits are applied here.
`paper` writes the corrected `figure7.svg` and CSV alongside its comparison report.

Tables 3, 4 and 6 retain their historical AWS measurements. The `paper` mode
labels saved timing evidence separately from newly calculated analysis; it does
not rerun large proofs. This review revision does not claim fresh `2^28` timings.
The main distribution includes [original measured sources and complete diffs](artifact/provenance/README.md)
and [parameter-search inputs and instructions](artifact/parameter-search.md).

Distances remain conditional numerical candidates; EA's distance is conjectural.
The baseline is a local recursive BaseFold implementation. See [scientific
qualifications](artifact/changes.md), [reference results](artifact/results.md),
and the [historical November 30 response](artifact/REVIEWER_RESPONSE.md).

Frozen tested release: `era-codes-artifact-20261201-figure7`, tag
[`artifact-2026-12-01-figure7`](https://github.com/WizardOfMenlo/agnostir/tree/artifact-2026-12-01-figure7),
commit `23bde19`. This documentation follow-up does
not rebuild or retag that archive; its `SOURCE_VERSION.json` and `SHA256SUMS`
identify the tested contents. GitHub's automatic source ZIP does not contain the
bundled dependencies. The complete distribution links to the paper and contains no paper PDF.
