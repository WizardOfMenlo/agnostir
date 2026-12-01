# Docker validation — December 1, 2026

The revised Docker recipe successfully built and passed the analytical, Table 3
and smoke checks on the author's Windows desktop, using **Ubuntu 26.04 in WSL2,
Linux x86-64, Docker Engine 29.10.1**. This validates the exact complete artifact
`era-codes-artifact-20261201-figure7.tar.gz`, SHA-256:

`1de7f113283acac7d82d8201a6098fc880047e7a6a50dbe534ec6df28a45f988`

Its frozen source is commit `23bde1997d81901803eea78c2f5e7029ca900154`, tag
[`artifact-2026-12-01-figure7`](https://github.com/WizardOfMenlo/agnostir/tree/artifact-2026-12-01-figure7).
The archive and tag were not changed by this later validation/documentation
follow-up. Their earlier “not yet validated” statements describe the status when
they were packaged. This record supplies the subsequent results.

## Results

| Check | Observed result |
| --- | --- |
| Complete input archive | SHA-256 matched; all 13,110 packaged payload files verified |
| Image build | Passed with the pinned Rust image, dated Debian snapshot, bundled wheels and vendored Cargo sources |
| Source provenance during build | Both historical source archives and supplied comparison identities verified |
| `paper` | All 218 analytical/saved-evidence comparisons passed |
| `paper22` | Four fresh verified proofs matched reference hashes; all 226 comparisons passed |
| `smoke` | Six fresh verified proofs matched reference hashes |
| Rust tests | 204 default-feature tests and 203 serial tests passed |
| Python tests | 25 distance/optimizer, two model and 12 artifact tests passed |
| Runtime networking | Disabled for all three modes and the inventory container |
| Transfer verification | Full results archive and all ten proof payload hashes independently checked on the author's MacBook |

The revised recipe was tested on **amd64**. Successful arm64 runs reported for
the earlier recipe remain historical evidence; the revised recipe was not
rerun on arm64. No new `2^28` run or optional 32 GiB candidate is claimed.
These checks do not change the analytical-model qualifications or the paper.

## Reproduce

Run these commands in a **Linux terminal or WSL Bash**, from the extracted
complete artifact root, with Docker access. The build needs network access for
the pinned base image, Debian snapshot and toolchain components. The numerical
wheels and Cargo sources come from the archive. Use fresh result directories.

```sh
out="$(pwd)/../docker-validation-results"
mkdir -p "$out"
docker build --progress=plain --iidfile "$out/image.id" \
  -t era-codes-artifact:validated .
docker run --rm --network none --cpus 8 --memory 8g \
  -e THREADS=8 -e SAMPLES=1 -v "$out:/results" \
  era-codes-artifact:validated paper /results/paper
docker run --rm --network none --cpus 8 --memory 8g \
  -e THREADS=8 -e SAMPLES=1 -v "$out:/results" \
  era-codes-artifact:validated paper22 /results/paper22
docker run --rm --network none --cpus 8 --memory 10g \
  -e THREADS=8 -e SAMPLES=1 -e CARGO_NET_OFFLINE=true -v "$out:/results" \
  era-codes-artifact:validated smoke /results/smoke
```

The author's run used the installed Windows keep-awake launcher around the
whole foreground job, including result processing and transfer verification.
WSL temporarily had a 12 GiB memory cap so the 10 GiB smoke container could
satisfy its 8 GiB free-memory guard. This is a practical run configuration,
not a measured minimum-memory claim. No GPU was used.

## Evidence and scope

- [Validation receipt](receipt.json), [image metadata](image-inspect.json),
  [Docker version](docker-version.txt) and [build log](build.log).
- [Exact input source identity](input-SOURCE_VERSION.json),
  [tested Dockerfile](input-Dockerfile) and [input archive checksum](input-archive-SHA256SUMS).
- [Analytical comparison](paper-comparison.json) and
  [fresh Table 3 comparison](paper22-comparison.json).
- [Table 3 proof records](paper22-proofs.json) and
  [smoke proof records](smoke-proofs.json).
- [Parallel Rust tests](rust-default.log), [serial Rust tests](rust-serial.log),
  [distance/optimizer tests](distance-tests.log), [model tests](model-tests.log)
  and [artifact tests](artifact-tests.log).
- Container [compiler](container-compiler.txt), [Python](container-python.txt)
  and [Debian package](container-system-packages.txt) inventories.
- [MacBook transfer verification](mac-verification.json) and
  [checksums for this compact record](SHA256SUMS).

The full results bundle is `docker-validation-results.tar.gz`, 34,263,831 bytes,
SHA-256 `7d284086993a7570164ea977a60a25843f0c6771bf4208b3812bfdda110257da`.
It contains the actual proof payloads, source snapshots and full run outputs.
It was verified on both machines and retained locally for submission/sharing;
this directory contains compact logs and receipts, rather than the binary proofs.
The SHA-256 verifies the complete bundle's integrity, and the included
manifests and all proof payload digests were independently rechecked after transfer.
