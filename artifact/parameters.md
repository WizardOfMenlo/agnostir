# Parameters used by the reproduction entry points

Both experiments use the secp256k1 scalar field, canonical 32-byte elements,
BLAKE3, and seed 2025. `eta` is log2 of the number of interleaved rows.
The fixed full-size configuration is `artifact/evaluation-plan.json`; the
runner records every concrete command in each output directory.

## Common interleaved experiment, 2^28 elements

| Code | eta | Row message elements | Encoded row length | Queries | Distance parameter |
| --- | ---: | ---: | ---: | ---: | ---: |
| ERA | 8 | 2^20 | 4,404,016 | 816 | 0.225055 |
| BaseFold-code | 9 | 2^19 | 1,048,576 | 1,033 | 0.182429 |
| Brakedown | 9 | 2^19 | 1,048,576 | 1,974 | 0.1 |
| EA | 9 | 2^19 | 1,048,576 | 1,974 | 0.1 (conjectured) |

These are the original common-interleaved presets, including their original
base encoders. The later sparse-base parameter changes apply to the ERA
codeswitching experiment below. The input size and interleaving choices are
reported in the paper's Table 4; Table 3 uses 2^22 elements with eta=6 for
all four codes. Its query counts are respectively 836, 927, 1974, and 1974.

## ERA codeswitching IOPP, 2^28 elements

- 64 rows (eta=6), each containing 2^22 message elements.
- Tensor base built from a [2109,2048] Brakedown code: alpha=0.017,
  inverse_rate=1.03, cn=9, dn=20, zero-padding terminal base (no RS invocation).
- Inner-code distance parameter 0.00478; tensor distance 0.0000228484;
  resulting ERA numerical distance candidate 0.2162928446, rounded down
  to 0.216292 for query planning. These are conditional numerical parameters,
  with the qualifications in changes.md.
- Encoded ERA row length 17,791,524; 888 initial queries.
- Codeswitch output: 2^21 message elements, BaseFold rate 1/8,
  156 terminal queries, terminal message size 2^11.
- Packed auxiliary commitment uses 39 index rows and 23 online rows.
- Uncheckpointed batched GKR, 25 layers and 300 scalar sumcheck rounds.
- Consume/release the initial commitment after its last opening to keep
  estimated memory below the 112 GiB preflight allowance.

## Local recursive BaseFold IOPP, 2^28 elements

16 rows (eta=4), row message size 2^24, rate 1/2, encoded row length 2^25,
terminal message size 2^12, and 1290 queries. Its numerical distance candidate
is 0.1543985025, rounded down to 0.154398. This is the local implementation,
not a benchmark of an optimized upstream Plonky3 BaseFold fork. Parameter
selection optimizes the modeled proof size within the recorded search scope;
it does not establish a global optimum over all protocol parameters.

## Memory: measurements, model peaks, and preflight allowances

The following are process peak RSS measurements from the original native
Linux x86-64 runs, including setup, warmup, proving and verification. They are
not just the memory used inside the timed prover region. Each full-size case
had one warmup and one measured sample. The model column is the saved allocation
estimate **including a 15% margin**, not a second measurement or a hard minimum.

| Full-size case, 2^28 | Measured peak RSS (GiB) | Model including margin (GiB) |
| --- | ---: | ---: |
| Common-interleaved ERA | 58.817 | 67.514 |
| Common-interleaved BaseFold-code | 40.154 | 46.108 |
| Common-interleaved Brakedown | 41.149 | 47.065 |
| Common-interleaved EA | 48.560 | 55.775 |
| ERA codeswitching, final compact implementation | 87.246 | 104.201 |
| Local recursive BaseFold | 44.277 | 59.800 |

The separate full-size Docker validation measured 87.129 GiB for ERA and
44.277 GiB for local BaseFold, under a 120 GiB container cap. The earlier
joint-parameter ERA implementation measured 90.901 GiB; do not substitute that
superseded peak for the compact implementation's result.

| Mode / selected cases | Practical free-memory preflight allowance |
| --- | --- |
| Evidence inspection and analytical comparisons | 1 GiB |
| Build, tests, smoke, and paper22 | 8 GiB, including build headroom; paper22 was validated under an 8 GiB container cap |
| interleaved28, four cases sequentially | About 70 GiB free |
| codeswitch28 / full28, sequentially | 112 GiB free; largest saved model is 104.201 GiB |
| Only the saved full-size local BaseFold case | About 60 GiB free |
| Optional modeled smaller pair in `search/candidate32-plan.json` | At least about 24 GiB free on a 32 GiB machine; not yet measured |

The historical host had 128 GiB installed RAM. Installed capacity is not the
same as the free-memory requirement: Table 4 does not inherently require a
128 GiB machine. Cases run sequentially, so their peaks are not added together.
Other programs and the OS need headroom; swapping is not part of these budgets.
Observed RSS from one run does not guarantee the peak on another allocator,
platform, compiler or worker count.

`artifact/resources.py` reads currently available physical memory on Linux,
macOS, and Windows. Linux checks include visible cgroup remaining memory;
macOS uses free/inactive/speculative pages as a reclaimability estimate, without
counting swap or adding overlapping purgeable-page counts. The large-plan runner
checks the maximum modeled peak among the **selected** cases against actual
available memory and records the result. Its declared budget is an upper limit
for selecting cases; it is not automatically a claim that every selected case
needs that much RAM. macOS is no longer refused solely because a requested
budget exceeds 8 GiB.

For a read-only check in **MacBook zsh**, or a **Linux/WSL shell**:

```sh
python3 -B artifact/resources.py --required-gib 8
```

This preflight does not reserve memory or prevent Windows sleep. Launch WSL
experiments through the configured Windows PowerShell keep-awake wrapper and
keep its foreground job/SSH session alive. No remote-access setup is assumed.
See [parameter-search.md](parameter-search.md) for how the final cases were
selected, and [provenance/](provenance/) for the exact original measured sources
and their differences from the original submission. No new full-size rerun is
claimed by these documentation and preflight changes.
