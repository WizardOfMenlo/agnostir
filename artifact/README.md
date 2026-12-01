# Evaluator guide: ERA codes artifact

Frozen tested release: `era-codes-artifact-20261201-figure7`, tag
`artifact-2026-12-01-figure7`, commit `23bde19`. This documentation follow-up does
not rebuild or retag it; its `SOURCE_VERSION.json` and `SHA256SUMS` identify the tested contents.

The [paper](https://eprint.iacr.org/2026/864) compares common-interleaved encoders
and ERA codeswitching versus local recursive BaseFold. No paper PDF is bundled.
See the [current corrections](paper-corrections.md). The
[November 30 response](REVIEWER_RESPONSE.md) is a historical record.

**AI disclosure:** GPT-6 Astra through OpenAI Codex generated or substantially
revised nearly all original project material. Inherited WHIR code is excluded;
see [the disclosure](../AI_DISCLOSURE.md) and the source-reuse section below.

## Requirements and installation

Docker builds the two experiment binaries and test executables. The revised
pinned recipe passed validation on **2026-12-01**, on the author's Windows
desktop through Ubuntu WSL2, `linux/amd64`, Docker **29.10.1**, from frozen `23bde19`.
Tested archive SHA-256: `1de7f113283acac7d82d8201a6098fc880047e7a6a50dbe534ec6df28a45f988`.
The [record](docker-validation/README.md) reports 218 `paper` / 226 `paper22`
checks, four Table 3 + six smoke proof hashes, 204/203 Rust tests, and Python
25 distance + 2 model + 12 artifact tests. Runtime used `--network none`;
build-time image/toolchain and apt acquisition used networking. Previous arm64
success remains historical: the revised recipe was not rerun on arm64.

| Requirement | Details |
| --- | --- |
| Python | **3.11+**, including `evidence`; evidence checking needs no extra Python packages. |
| Numerical packages | NumPy **2.4.1**, SciPy **1.17.0** for analysis, calibration and benchmark modes. |
| Native Rust build | Rust/Cargo **1.92.0**, rustup, and a C toolchain; pinned in `rust-toolchain.toml`. |
| Host | Linux, macOS, or Windows through WSL Bash; Docker can provide the Linux runtime. |
| Memory | Currently **available** RAM, including cgroup limits; per-mode allowances below. |

The complete distribution includes `dependencies/vendor`, Cargo source
configuration, and CPython 3.11 Linux x86-64/arm64 wheels. Language dependencies
can be installed offline; Docker still needs its pinned base image and Debian
packages from the network or an existing image/package cache. Rust, Python and
the native compiler must already be installed for offline native setup.

**Docker host — Linux/macOS terminal or WSL Bash**, from the unpacked artifact root:

```sh
docker build -t era-codes-artifact .
mkdir -p results
docker run --rm --network none --cpus 8 --memory 8g \
  -v "$PWD/results:/results" era-codes-artifact paper /results/paper
# 10 GiB container limit leaves headroom for the 8 GiB free-memory preflight.
docker run --rm --network none --cpus 8 --memory 10g \
  -v "$PWD/results:/results" era-codes-artifact smoke /results/smoke
```

**Native Linux/WSL Bash or macOS terminal**, from the repository/distribution root:

```sh
# Select an installed Python >=3.11; setup creates/reuses .venv as needed.
PYTHON=python3.11 bash artifact/setup.sh smoke
bash artifact/run.sh smoke results/native-smoke
# Linux x86-64/arm64 + CPython 3.11, with the bundled dependencies:
PYTHON=python3.11 bash artifact/setup.sh smoke --offline
# Inspect requirements only; no installation or compilation:
bash artifact/setup.sh paper22 --check-only
```

`setup.sh [MODE] [--offline] [--check-only]` checks Python, Rust where needed,
OS, compiler and available memory, installs the pinned Python packages when
needed, and builds the release binaries for measured modes. `evidence` needs
only Python; `paper`/`paper-search` need numerical packages but no Rust build.
`PYTHON` selects the interpreter; otherwise an existing `.venv` is preferred.
Ubuntu 22.04's default Python 3.10 and macOS Python 3.9 are insufficient.
On Windows use WSL, and keep Windows awake throughout long foreground jobs;
the author's configured sleep-protection launcher is separate from this artifact.

## Commands, results and resources

Run `bash artifact/run.sh MODE NEW_OUTPUT_DIRECTORY` after setup for that mode.
`evidence` checks the unpacked release and needs no output directory. The table
lists conservative free-memory allowances, **not measured RSS** or installed RAM.
Times are approximate allowances on the reference hardware after compilation.

| Mode | Paper result / work | Free RAM | Time allowance |
| --- | --- | ---: | --- |
| `evidence` | Check distribution hashes and summarize saved evidence | 1 GiB | Seconds |
| `paper` | Tables 1/5, corrected Figure 7, Tables 4/6 choices; compare saved Tables 3/4/6 | 1 GiB | Minutes |
| `paper-search` | `paper`, plus full sparse-base numerical grid regeneration | 1 GiB | Expensive; duration not yet measured |
| `check` | Parallel/serial Rust tests, numerical/model tests, calibration | 8 GiB | Minutes |
| `smoke` | Checks plus four interleaved and two complete-IOPP reduced proofs | 8 GiB | About 2 minutes |
| `paper22` | Table 3: four encoders at `2^22`, `eta=6`, expected proof hashes | 2.5 GiB | About 1 minute |
| `interleaved28` | Table 4: four saved interleaved configurations at `2^28` | 70 GiB | Allow 45 minutes |
| `codeswitch28` | Table 6: ERA codeswitching / local BaseFold at `2^28` | 112 GiB | Allow 10 minutes |
| `full28` | All six large cases sequentially | 112 GiB | Allow 1 hour |

**Linux/macOS terminal or WSL Bash**, from the artifact root:

```sh
bash artifact/run.sh evidence
bash artifact/setup.sh paper
bash artifact/run.sh paper results/paper-comparison
# Optional full numerical search; no large Rust proof is generated:
bash artifact/run.sh paper-search results/full-parameter-search

bash artifact/setup.sh paper22
THREADS=8 SAMPLES=1 bash artifact/run.sh paper22 results/paper22
# Run these only on a machine with the required free RAM:
bash artifact/setup.sh interleaved28
bash artifact/run.sh interleaved28 results/interleaved28
bash artifact/setup.sh full28
bash artifact/run.sh full28 results/full28
```

For **Docker on a sufficiently provisioned host** (Linux/macOS terminal or WSL Bash):

```sh
docker run --rm --network none --cpus 16 --memory 76g \
  -v "$PWD/results:/results" era-codes-artifact interleaved28 /results/interleaved28
docker run --rm --network none --cpus 16 --memory 120g \
  -v "$PWD/results:/results" era-codes-artifact full28 /results/full28
```

The revised native `paper22` check measured 1.554 GiB maximum process RSS;
its 2.5 GiB free-memory allowance adds headroom and is not a guaranteed minimum.
Native setup compiles with one Cargo job by default; `CARGO_BUILD_JOBS` can override it.

The large modes use 16 workers and their saved plan; smaller measured modes
default to eight workers, one warmup and one sample. `THREADS` and `SAMPLES`
configure supported runs. Every timed proof is verified; `validate.py` recomputes
proof lengths/hashes and checks known references. Outputs retain CSVs, proofs,
logs, environment receipts, parameter choices and checksums. Paths must be fresh.
`paper22` and large modes append expected-versus-observed paper comparisons.
Different machines can reproduce bytes while producing different timings.

## Analysis, corrections and historical measurements

`paper` writes `report.md`, `report.json`, `figure7.csv` and corrected `figure7.svg`.
It recalculates Table 1's 36 distances and Table 5, recomputes Table 4 choices,
and reruns Table 6's joint search over the hash-checked historical base grid.
`paper-search` also rebuilds that numerical base grid. Table 2 is asymptotic.
See [the search procedure](parameter-search.md) for scope, commands and caches.

**Historical Figure 7 ERA points used equal-size chains.** The strict optimizer
now separates ERA's minimum exponent `19` from terminal BaseFold's minimum `18`
(`--min-basefold-k-exp`, default `18`). At `2^24`, strict `(19,18)` gives
**2,599.616 KB**, below BaseFold's **3,376.288 KB**; setting the terminal minimum
to `19` reproduces the previous restricted 5,362.784 KB result. The retained
legacy estimator reproduces the old equal-size point, 2,524.096 KB; its exact
original producing revision is not established. These are analytical estimates.
The [correction record](paper-corrections.md) includes the proposed manuscript
patch; this artifact does not silently edit the paper's TeX sources.

Saved Tables 3/4/6 timings remain historical AWS observations, explicitly labelled
in analytical reports. New `paper22`/large runs compare their actual CSVs and proof
payloads against those references. This review revision does not claim new
`2^28` measurements. [Provenance](provenance/README.md) includes both frozen measured
source archives, all-source diffs to submitted commit `711dd8c`, and file hashes.
The [reference results](results.md), [parameters](parameters.md), [validation
record](validation.md) and [scientific qualifications](changes.md) give details.
A smaller modeled candidate is documented in the search guide; it has no measured
proof hashes and is not offered as validated low-memory evidence.

## Source reuse and licenses

Original project code is [MIT licensed](../LICENSE). All eight `src/poly_utils/`
files are inherited from WHIR, copyright (c) 2024 Gal Arnon, Alessandro Chiesa,
Giacomo Fenzi and Eylon Yogev, under MIT OR Apache-2.0; notices and both licenses
are in `LICENSES/WHIR/`. They are excluded from original AI authorship claims.
See [third-party notices](THIRD_PARTY.md) and [AI disclosure](../AI_DISCLOSURE.md).
RipShuffle has been removed from the active build; historical evidence retains
its original dependency declarations and separately identified license notices.
The distribution includes dependencies, compressed search grids and measured
source snapshots; it contains no paper PDF, private machine access or credentials.
