# Reviewer-revision validation on the author's MacBook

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
