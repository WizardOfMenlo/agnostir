# Response to artifact reviewer A1

Thank you for the detailed checks and concrete reproduction commands. The
revisions below address the licensing, result provenance, scientific correction,
installation and packaging issues separately. The measured Tables 3, 4 and 6
remain the original reference observations; this revision does not claim fresh
2^28 measurements.

This record describes the review revision. The final archive carries exact
integrity/source identities in SHA256SUMS and SOURCE_VERSION.json. The revised
Docker recipe has not been rebuilt on this host; no new Docker validation or
portal upload is claimed.

Native checks passed 204 default-feature and 203 serial Rust tests, plus
18 numerical, two model and twelve artifact tests. The six reduced-size and four
paper-sized proofs were regenerated and matched all retained AWS digests.
The paper22 wrapper passed 221 comparison checks. These checks do not establish
fresh full-size timings. No paper TeX or sibling-paper files were edited;
the scientific correction is supplied as an unapplied patch and regenerated
figure assets.

Commands below run in a **Linux/macOS terminal or WSL Bash**, from the unpacked
artifact or repository root, unless noted otherwise. Use a fresh output path.
The [evaluator guide](README.md) gives installation and per-mode requirements.

| Comment/request | Revision, concrete evidence and command | Status / remaining work |
| --- | --- | --- |
| **1.1 — WHIR source reuse and AI disclosure** | All eight adapted files under [`src/poly_utils/`](../src/poly_utils/) now identify WHIR origin and local changes. [`LICENSES/WHIR/NOTICE`](../LICENSES/WHIR/NOTICE), [MIT](../LICENSES/WHIR/LICENSE-MIT) and [Apache-2.0](../LICENSES/WHIR/LICENSE-APACHE) copies retain the copyright of Gal Arnon, Alessandro Chiesa, Giacomo Fenzi and Eylon Yogev. [Third-party notices](THIRD_PARTY.md), the [README](README.md) and [AI disclosure](../AI_DISCLOSURE.md) explicitly distinguish inherited implementations from original AI-assisted project code. The notice identifies an immutable comparison revision while acknowledging that the exact original import revision was not recorded. | Attribution and license files added; inherited routines are not relabeled as original AI-generated implementations. The headers/notices do not establish a new import-history claim. |
| **1.2 — GPL dependency** | `rip_shuffle` was removed from the active [`Cargo.toml`](../Cargo.toml) and [`Cargo.lock`](../Cargo.lock), along with the unused `encode_rip`/`encode_rip_profiled` variants and profiling-binary calls. The measured argument binaries used stored-permutation paths. [Third-party notices](THIRD_PARTY.md) explain the removal and [`LICENSES/HISTORICAL/`](../LICENSES/HISTORICAL/) preserves the GPL notice for unchanged historical source/dependency evidence. | Active build corrected. Frozen measured snapshots retain their original dependency declarations and license terms; they are not silently rewritten as the corrected tree. |
| **1.3 — bundled paper PDF** | The revised archive excludes the paper PDF and links to the [ePrint paper](https://eprint.iacr.org/2026/864). [`submission.json`](submission.json) records that link. Paper-comparison references and correction assets remain plain source/data in the artifact. | PDF exclusion is part of the revised packaging; the complete package is checked to exclude paper PDFs. The paper has not been relicensed under the code license. |
| **(a) — one entry point and values beside paper results** | `bash artifact/setup.sh paper` followed by `bash artifact/run.sh paper results/paper-comparison` invokes [`reproduce_paper.py`](reproduce_paper.py). It recalculates Table 1, Table 5 and corrected Figure 7; regenerates Table 4 choices and the Table 6 joint search from the verified cached base grid; and compares retained Tables 3/4/6 values with the fixed [`paper-reference.json`](paper-reference.json). Its Markdown/JSON reports show expected and observed values together. `paper-search` also regenerates the numerical base grid. `paper22`, `interleaved28` and `codeswitch28` append comparisons for newly generated proof payloads. [Parameter-search documentation](parameter-search.md) supplies the previously omitted two-stage ERA procedure. | Implemented comparison workflow. Default `paper` explicitly labels historical evidence and reused numerical base checks; it is not a fresh benchmark or a full base-grid recomputation. Table 2 is asymptotic. New benchmark timings may differ while accepted proof bytes/hashes match. |
| **(b) — Figure 7 discrepancy** | [The correction record](paper-corrections.md) explains that **all five** old ERA points used equal-size input/output chains, outside the paper's stated strict shrinking-chain construction. At `2^24`, the corrected default strict result is **5,362.784 KB**, exceeding BaseFold's **3,376.288 KB**. [`legacy-estimator-e508d24.py`](paper-results/legacy-estimator-e508d24.py), the original cache and [historical CSV](paper-results/historical-figure7.csv) exactly reproduce the old values. [Corrected CSV](paper-results/figure7.csv), [SVG](paper-results/figure7.svg) and [`paper-corrections.patch`](paper-corrections.patch) are included. The exact historical-reproducer command and cache/script hashes are given below. | Scientific correction supplied. The recovered revision is an exact reproducer, not a proven original producer revision: the literal original invocation and producer working tree were not preserved. The manuscript patch remains unapplied; the corrected SVG must also be exported to the paper's PDF figure before a manuscript update. Table 5's strict `2^32` worked example remains correct. |
| **(c) — source/diffs for the 2^28 measurements** | [`provenance/`](provenance/README.md) now contains both complete, unmodified measured source archives and explicit patches **from each measured Rust/Cargo tree to original submitted commit `711dd8c`**. [`snapshots.json`](provenance/snapshots.json) and [`comparison-submitted-711dd8c.json`](provenance/comparison-submitted-711dd8c.json) record archive, patch and per-file hashes. The patches were applied to fresh scoped original trees, and every resulting Rust/Cargo hash matched the submitted tree. [`generate.py`](provenance/generate.py) regenerates the comparisons in a Git checkout. | Original sources recovered locally and included; no data loss or new large run is implied. The Table 6 patch exposes all eleven changed Rust files. Supplementary all-original-file diffs expose Python, shell and documentation changes as well; later review corrections are recorded separately. These are the requested measurement-to-submission differences, not the older development-base `source.patch`. Subsequent review corrections are a separate working-tree/release delta and must not be mistaken for the original submitted baseline. |
| **(d) — reviewer access or a smaller memory-feasible advantage** | [`search/candidate32-plan.json`](search/candidate32-plan.json) records a **modeled-only** `2^22` complete-IOPP pair using an existing calibrated sparse base. The model predicts about **1.667 MB ERA versus 2.313 MB local BaseFold**, with **21.513 GiB** ERA peak including margin. Its parameters and qualifications are in the [search guide](parameter-search.md). The runner can inspect its commands with `--dry-run`. | **Not yet demonstrated by a fresh proof/hash and memory run.** No expected digest, timing, or measured peak is supplied for this candidate, and no anonymous reviewer-machine access has been arranged through the chair. Further testing must use the authors' own sufficiently provisioned hardware; optional access or a new run is not claimed as completed. |
| **(e) — realistic memory requirements** | [Parameters/resources](parameters.md) distinguish measured RSS, conservative model peaks and practical currently-free RAM. Table 4 peaks are **58.817/40.154/41.149/48.560 GiB** for ERA/BaseFold/Brakedown/EA; its largest model with margin is **67.514 GiB**, so `interleaved28` uses a **70 GiB free-memory allowance**, not a 128 GiB installed-memory requirement. Table 6 compact ERA measured **87.246 GiB** natively (**87.129 GiB** in Docker); its model with margin is **104.201 GiB**, with a **112 GiB** free-memory allowance. [`resources.py`](resources.py) checks available physical memory and visible Linux cgroup limits. The [large runner](../scripts/run_large_iopp_plan.py) checks the maximum selected case and records the receipt; it no longer rejects macOS solely for a budget above 8 GiB. | Implemented portable preflight and resource tables. Measurements cover the whole process, including setup and warmup, and are not guaranteed minima on other systems. Sequential cases do not have additive peaks. Swap is not counted. |
| **(f) — toolchain and setup checks** | [`rust-toolchain.toml`](../rust-toolchain.toml) pins Rust/Cargo **1.92.0**. [`setup.sh`](setup.sh) and [`preflight.py`](preflight.py) check **Python 3.11+**, Rust/Cargo where needed, supported OS, compiler, pinned NumPy/SciPy versions, and available memory; setup builds the two release binaries. Example: `PYTHON=python3.11 bash artifact/setup.sh paper22`; inspect without installing/building using `bash artifact/setup.sh paper22 --check-only`. Evidence checks need Python 3.11+ but no NumPy/SciPy. | Implemented. Native 204/203 library tests have passed. Fresh native paper22 proofs and the wrapper comparison passed; Docker rebuild validation remains separate; preflight prevents starting jobs on insufficient memory. |
| **(g) — evaluator-focused README** | The [root README](../README.md) and [evaluator guide](README.md) now lead with requirements, Docker/native setup, mode-to-paper mapping, commands, expected time allowances and free-memory requirements. Historical measurements, exact parameters, source provenance, scientific qualifications and packaging details have separate linked records. Docker is explicitly identified as the reference installation route; native Linux/WSL/macOS setup is also provided. | Documentation rewritten. Historical Docker success on x86-64 and arm64 is acknowledged; it is not presented as validation of the revised recipe. The guide distinguishes preserved AWS results from new runs and excludes obsolete “prepared locally; not uploaded” packaging history from evaluator instructions. |
| **(h) — archived dependencies and lockfile stability** | The revised dependency tree has **182 locked Cargo packages** and **four NumPy/SciPy CPython 3.11 Linux wheels for x86-64/arm64**, with hashes and notices. [`prepare_dependencies.py`](prepare_dependencies.py) checks retained package metadata against the current lockfile and verifies downloaded wheel hashes against official release metadata. [`Cargo.lock`](../Cargo.lock) uses Cargo's canonical order. `bash artifact/setup.sh paper22 --offline` uses the bundled language dependencies. The revised [Dockerfile](../Dockerfile) pins the Rust 1.92.0 image digest and a dated Debian snapshot for OS packages. | Complete-archive assembly includes both language dependency sets and verifies every manifest entry. The revised Docker build is not claimed as tested. Rust/compiler/Python installation and the Docker base/OS packages still require an installed toolchain, network access or an existing cache; this is not a claim of a wholly self-contained OS image or indefinite availability. Bundled Python wheels target Linux CPython 3.11; other Python/platform combinations require compatible packages. |
| **(i) — identifiable repository version/tag** | The intended release/tag are recorded as `era-codes-artifact-20261130-review` / `artifact-2026-11-30-review` in [`submission.json`](submission.json). The finalized distribution's `SOURCE_VERSION.json` and `SHA256SUMS` identify exact files independently of historical uncommitted snapshots. | The exact source is identified by the release tag and SOURCE_VERSION.json. Resolve the tag at https://github.com/WizardOfMenlo/agnostir/tree/artifact-2026-11-30-review. Conference-portal upload of the replacement archive is not claimed by this artifact. |

## Exact historical Figure 7 reproducer

The recovered estimator's SHA-256 is
`b52e46b064ca5493ae680e6823999fe1bd727109c6b3a18cf2a2e2e9813ac462`.
The retained `precomputed_distances.txt` cache has SHA-256
`9b2a9be207986ae62fdda1e6b62a16de3b0494eed9e63359a4ea48f144069491`.
This reproduces the historical `2^24` point; it does not validate the equal-size
chain against the strict construction:

```sh
python3 -B artifact/paper-results/legacy-estimator-e508d24.py \
  --optimize-k0 --universal-message-exp 24 \
  --min-codeswitches 1 --max-codeswitches 1 \
  --distance-table-path precomputed_distances.txt \
  --optimization-output-path results/historical-figure7-k24.txt
```

Use `bash artifact/run.sh paper results/paper-comparison` for the corrected
curve, all paper comparisons and explicit expected-versus-observed reporting.
To compare new measurements, run the corresponding benchmark mode after setup;
the mode automatically appends a paper comparison. The Rust benchmark verifies
each proof before accepting its CSV row. Comparing a retained digest alone is
not cryptographic verification of an omitted proof payload.

## Remaining actions before final publication

- Apply the manuscript correction only with author approval, including the PDF
  export of the corrected figure; the supplied patch is currently unapplied.
- Record validation of the revised Docker build when a Docker engine is available. The previous recipe's successful Docker runs remain
  historical evidence, not validation of a changed recipe.
- Validate any optional smaller proof-size advantage with fresh accepted proofs,
  expected hashes and peak-memory measurements before offering it to reviewers.
- Submit the complete replacement archive through the conference portal; this
  artifact does not claim that the portal upload has occurred.
