# Reviewer-revision validation on the author's MacBook

## Frozen November 30 record

This directory preserves validation for the November 30 review revision,
tag `artifact-2026-11-30-review` (commit `80fbef3`). The receipt and comparison
JSON files are historical records and have not been rewritten for subsequent
optimizer changes.

In particular, `cached-paper-comparison.json`, `full-search-comparison.json`
and `fresh-paper22-comparison.json` used the earlier shared minimum exponent
of 19 for ERA stages and the terminal BaseFold code. Their Figure 7 first point
therefore records 5,362.784 KB for ERA. The later optimizer separates those
bounds, allowing a terminal BaseFold exponent of 18 while retaining the ERA
minimum of 19. Read the [current analytical explanation](../paper-corrections.md)
and regenerate the current comparison rather than treating these older JSON
files as current Figure 7 expectations. Their recorded source/reference hashes
identify the inputs used then, not a claim that every current script is identical.

The native proof identities, Rust test results, and numerical base-grid checks
below remain evidence for their recorded sources. Updating a Python analytical
search bound does not turn them into fresh proof measurements or validation of
the updated optimizer. The original release archives, tag, snapshots, receipts
and comparison JSON remain frozen.

## Checks performed for that revision

These are fresh November 30 native checks, separate from the historical AWS
measurements in Tables 3/4/6. The Rust binaries verify every generated proof;
the Python checker then recomputes lengths/digests. All six reduced-size and
all four paper-sized proofs match the historical AWS reference hashes.

The paper22 run uses the maintained artifact/run.sh entry point. The separate
proof-only measurements record each process's RSS and show a largest paper22
peak of 1.554 GiB; the revised allowance is 2.5 GiB currently free, with one Cargo
build job by default. The measured RSS is not a universal minimum.

The Rust suites passed 204 default-feature and 203 serial tests. The numerical,
model and artifact suites passed 18, 2 and 12 tests. The full numerical base-grid
and joint search was regenerated, selecting the recorded Table 6 parameters.
The later fresh Table 3 comparison passed 221 expected/result checks.

Proof payloads remain under the author's local results directory; these compact
records do not claim that absent payloads were reverified from this archive.
The supplied reproduction commands regenerate and verify them.

No full 2^28 proof, optional 32 GiB candidate, revised Docker image, remote machine
access, or paper TeX modification is claimed by these records. The dated Debian
snapshot URLs were checked, and the revised language dependency bundle includes
both supported Linux wheel architectures. See receipt.json for exact scope.
