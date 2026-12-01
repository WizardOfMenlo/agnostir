# Figure 7 search-range validation — December 1, 2026

This record validates the independent terminal BaseFold lower bound in the
current analytical estimator. It is separate from the frozen November 30
[review validation](../review-validation/README.md).

On the author’s MacBook, `PYTHON=python3 bash artifact/run.sh paper
results/figure7-terminal18-20261201` passed all **218** comparisons. The
[report](comparison.json) records the source/reference hashes, finite search
parameters, all five current and historical points, and comparisons against
saved Tables 3/4/6 measurements. It does not start Rust benchmarks.

All **25** distance/optimizer tests and **12** artifact tests passed. Seven of
the distance tests cover independent stage bounds, CLI validation, cache
immutability and the numerical regression. Run them from the repository or
unpacked artifact root in a macOS/Linux terminal or WSL Bash:

```sh
python3 -B -m unittest discover -s distance-analysis -p 'test*.py'
python3 -B -m unittest discover -s artifact -p 'test*.py'
```

The strict chain `(19,18)` gives **2,599.616 KB**, compared with **3,376.288 KB**
for BaseFold. Setting `--min-basefold-k-exp 19` reproduces the former restricted
strict result, **5,362.784 KB** with `(20,19)`. The historical equal-size
`(19,19)` estimate remains **2,524.096 KB**. See the [explanation and exact
commands](../paper-corrections.md). The four larger points and Table 5 are
unchanged. These are analytical estimates, not new serialized proof results.

The [receipt](receipt.json) records the validation scope and source identities.
The original distance cache and recovered legacy script are unchanged. The
paper files are untouched; the updated manuscript patch remains unapplied and
passed `git apply --check`. No new large proof run is claimed.

## Subsequent revised Docker validation

The revised Docker recipe passed validation on **2026-12-01** on the author's
Windows desktop through Ubuntu WSL2, `linux/amd64`, using Docker **29.10.1**.
The tested input was the frozen `era-codes-artifact-20261201-figure7.tar.gz`,
commit `23bde1997d81901803eea78c2f5e7029ca900154`, SHA-256
`1de7f113283acac7d82d8201a6098fc880047e7a6a50dbe534ec6df28a45f988`.
It passed **218** analytical comparisons and **226** fresh `paper22` comparisons.
All four Table 3 and six smoke proof hashes matched their references; Rust tests
passed **204 parallel / 203 serial**, and Python suites passed **25 distance,
2 model and 12 artifact** tests. Runtime containers used `--network none`;
image/toolchain and Debian-package acquisition during setup/build used networking.
See the separate [Docker validation record](../docker-validation/README.md).

The original native receipt remains unchanged. The tested archive and its tag
remain frozen at `23bde19`; this documentation follow-up records the subsequent
validation without rebuilding or retagging it. Revised arm64 validation was not
rerun; the earlier arm64 success applies to the historical recipe. Neither
validation includes a new `2^28` run or the optional smaller complete-IOPP candidate.
