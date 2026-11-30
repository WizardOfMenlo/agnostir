# Figure 7 correction and paper-result reproduction

This is a scientific correction to the retained analytical curve. It is separate
from the measured common-interleaved and complete-IOPP comparisons. No paper TeX,
figure, PDF, or sibling-repository file was edited by this artifact update.

## What happened

The five historical ERA points are exactly reproduced by the recovered
`e508d24` estimator and the retained `precomputed_distances.txt` cache. Their
input/output message-exponent chains are `(19,19)`, `(21,21)`, `(23,23)`,
`(24,24)`, and `(26,26)`. They therefore use equal-size messages, whereas
`sections/iopp.tex:52–53` requires strictly decreasing lengths, including
`k_fin < k_0` for a single codeswitch.

Commit `c92e46c` corrected the generator from combinations with replacement to
strictly decreasing combinations. The figure was not regenerated. At input
size `2^24`, the default minimum exponent `19` eliminates the old `(19,19)`
candidate, leaving `(20,19)`. Its larger proof explains the reviewer's result.
All five historical ERA points, rather than only the first, used the relaxed
search space. Restoring that old search reproduces history but does not make its
candidates satisfy the paper's stated construction.

| Message exponent | Historical ERA KB | Corrected strict ERA KB | BaseFold KB | Corrected chain |
|---:|---:|---:|---:|---|
| 24 | 2524.096 | 5362.784 | 3376.288 | (20,19) |
| 26 | 2879.008 | 2937.408 | 4507.392 | (21,20) |
| 28 | 3300.576 | 3341.504 | 5917.856 | (23,22) |
| 30 | 3673.856 | 3690.016 | 7668.160 | (24,23) |
| 32 | 4008.864 | 4013.728 | 9846.560 | (26,25) |

KB here means 1,000 bytes. At `2^24` the corrected ERA estimate exceeds BaseFold;
it is smaller at the four larger sampled sizes.
The strict `2^32` value already matches Table 5's worked example, so that table's
4.013728 MB total does not change. These are the retained analytical model's
costs and cached numerical distances, not estimates claimed to equal the
current implementation's serialized proof lengths. The model/implementation
qualifications in the paper and artifact remain applicable.

## Recovered provenance and limits

- [`paper-results/legacy-estimator-e508d24.py`](paper-results/legacy-estimator-e508d24.py)
  preserves the exact estimator at Git revision `e508d24`.
- [`paper-results/historical-figure7.csv`](paper-results/historical-figure7.csv)
  preserves the CSV recovered from `c92e46c`. Its values match the paper's SVG
  coordinates and the saved per-size optimizer output at that revision.
- The original distance cache is still checked in as `precomputed_distances.txt`,
  SHA-256 `9b2a9be207986ae62fdda1e6b62a16de3b0494eed9e63359a4ea48f144069491`.
- The literal original plotting command and producer working tree are not
  preserved. In particular, the paper SVG was first committed at `f03b81e` on
  April 19, 2026, while the optimizer rewrite was committed at `e508d24` on
  May 21. The recovered revision is an exact reproducer, not a proven original
  producer revision. The algorithm could have been used before it was committed;
  that cannot be established from these records.

For example, in the **MacBook's zsh**, from this repository or an unpacked
artifact, this command reproduces the historical point without Git access:

```sh
python3 -B artifact/paper-results/legacy-estimator-e508d24.py \
  --optimize-k0 --universal-message-exp 24 \
  --min-codeswitches 1 --max-codeswitches 1 \
  --distance-table-path precomputed_distances.txt \
  --optimization-output-path results/historical-figure7-k24.txt
```

That command should not be used to reinstate the equal-size candidate as a
result satisfying the strict-shrink construction.

## One comparison command

In the **MacBook's zsh**, with the artifact's Python analysis requirements
installed, use a fresh output directory:

```sh
python3 -B artifact/reproduce_paper.py results/paper-comparison
```

The command does not start any Rust benchmark. It:

1. Recalculates all 36 Table 1 cells and compares candidates rounded down to
   four decimals with the published values. Raw values are retained in JSON.
2. Regenerates Table 5 and all five strict-shrink Figure 7 points from the
   retained distance cache, alongside the recovered historical values.
3. Reruns the Table 4 interleaving planner and the Table 6 BaseFold selection.
4. Reruns the complete joint wire-size search over the recovered, checksum-verified
   sparse-base grid for Table 6 ERA. This default reuses the base-grid numerical
   checks; it does not claim to recompute them. `--full-search` first recalculates
   that full numerical grid and can take substantially longer.
5. Compares saved Table 3, 4, and 6 CSVs and recorded proof digests with fixed
   published references. It labels these as saved evidence, not fresh runs.

`report.md` and `report.json` show published and regenerated values together.
Numerical, parameter, acceptance, proof-length, and digest mismatches fail the
command. Timing differences are printed as deltas/ratios and do not fail it.
Checking saved digests does not cryptographically reverify omitted proof files.

To compare a fresh Table 3 run, first use the existing `paper22` benchmark mode,
then pass its directory as `--paper22-results`. Equivalent options are
`--interleaved28-results` and `--codeswitch28-results` for the two large runs.
Supplied run directories must include actual proof payloads: their lengths and
SHA-256 values are recomputed, and CSV acceptance is checked. Cryptographic
verification itself occurs in the Rust benchmark before an accepted row is
written. The comparison command does not replace that verification.

## Proposed paper changes, not applied

[`paper-results/figure7.csv`](paper-results/figure7.csv) and
[`paper-results/figure7.svg`](paper-results/figure7.svg) contain the corrected
curve. The comparison command regenerates both in its output directory.
[`paper-corrections.patch`](paper-corrections.patch) proposes the precise caption,
explanatory paragraph, and SVG replacement against the reviewed paper checkout.
It has not been applied. The TeX currently includes the PDF export of the figure;
the corrected SVG must also be exported to the corresponding
`figures/proof_size_vs_logk.pdf` when preparing a revised paper. The patch does not
contain or overwrite that PDF.
