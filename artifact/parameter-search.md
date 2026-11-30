# Regenerating the full-size parameter choices

Table 4 and Table 6 use different search scopes. The generic
`scripts/plan_large_iopp.py` optimizes interleaving with fixed encoder and
codeswitch-output settings. It reproduces the four common-interleaved choices
and local BaseFold baseline. It does not select the final sparse ERA parameters
by itself. Those use the two-stage sparse-base and joint-output search below.

All commands in this document run in the **MacBook zsh shell**, or a
**Linux/WSL shell**, from the artifact root. They calculate parameters, not large
proofs. Python 3.11+ and the pinned analysis dependencies are required. Running a
WSL experiment afterward must use the user's Windows keep-awake launcher; the
parameter calculations below do not start remote machines or provision access.

## Cached inputs and numerical qualifications

`search/base-grid.json.gz` contains all 4,973 passing sparse-base candidates.
`search/joint-grid.json.gz` contains the 2,640 joint output candidates from 68
base groups. These are unmodified historical JSON inputs, compressed for
distribution. `search/provenance.json` records both compressed and original
SHA-256 values, historical paths, and search-source hashes. The loader verifies
both hashes before use. No private backup or AWS access is needed.

The source archive under [provenance/](provenance/) preserves the exact measured
version, including the original planner. The current base/joint search scripts
and numerical-analysis files match their original recorded hashes; the generic
planner has later runner/default cleanup changes. Parameter reproduction should
compare concrete candidate values, and retain source hashes, rather than infer
identity from a development Git base alone.

These calculations use conditional numerical distance candidates and ideal-
ensemble finite-size bounds. They do not certify all roots of CalcDist, prove a
sampled code's distance, or supply a new composed Fiat–Shamir soundness theorem.
The constituent setup checks use 102 bits and codeswitch-query planning uses
the recorded 104-bit convention. The common-interleaved query convention is
100 bits; EA's distance 0.1 remains conjectural.

## Full regeneration

Use a new output directory. The sparse-base numerical search can take longer
than a cached joint search. It varies even row exponents 16, 18, 20, 22, 24;
the explicit inverse-rate grid and alpha grid are recorded by the script. It
finds root degrees and checks every recursive level with the zero-padding
terminal base; it then ranks encoding multiplication counts.

```sh
mkdir -p results/parameter-search-new
python3 -B scripts/search_era_base.py results/parameter-search-new/base-grid.json \
  --message-log 28 --threads 16 --memory-budget-gib 112
python3 -B scripts/search_era_joint.py results/parameter-search-new/base-grid.json \
  results/parameter-search-new/joint-grid.json --memory-budget-gib 112
python3 -B scripts/check_era_sparse_base.py \
  results/parameter-search-new/joint-grid.json
```

The joint search selects the fastest multiplication-count base within each
row-size/rounded-inner-length group, then varies output message exponent from
13 to one below the row exponent, output inverse rates 2, 4, 8, 16, 32, and
termination exponents 6 through `min(output_log-1,15)`. It minimizes expected
serialized proof length within a model peak-memory budget, including 15%
margin. This finite search does not establish a global optimum.

To rerun only the joint arithmetic with the verified historical base grid:

```sh
python3 -B - <<'PY'
import json
import sys
import tempfile
from pathlib import Path
from artifact.search.data import materialize_grid
sys.path.insert(0, 'scripts')
import search_era_joint
with tempfile.TemporaryDirectory() as directory:
    result = search_era_joint.search(materialize_grid('base', directory), 112)
    print(json.dumps(result['chosen'], indent=2))
PY
```

The chosen Table 6 case is `eta=6`, row message `2^22`, inner Brakedown
`[2109,2048]`, `(alpha,inverse_rate,cn,dn)=(0.017,1.03,9,20)`, zero-padding
terminal base, repetition 4, ERA row length 17,791,524, and rounded ERA distance
0.216292. It uses 888 initial queries, output message `2^21`, BaseFold inverse
rate 8, 156 terminal queries, termination `2^11`, and consumes the initial
commitment after its last opening. The index/online stack heights are 39/23.
The expected proof length is 3,629,890.706 bytes; the measured proof is
3,622,568 bytes. Random query overlap accounts for the expectation/realization
difference. The model including margin is 104.201 GiB; native measured peak
RSS was 87.246 GiB after compact-prover optimization.

For Table 4 and the local recursive BaseFold baseline, the generic planner is:

```sh
python3 -B scripts/plan_large_iopp.py --logs 28 --threads 16 --ram-gib 112 \
  > results/parameter-search-new/interleaving-plan.json
```

Compare its four interleaved cases and `basefold-local` case with
`artifact/evaluation-plan.json`. Its separate `era-codeswitch` case has fixed
older output settings and should not replace the joint-search choice. The
saved evaluation plan combines the respective chosen cases; the runner records
the concrete parameters in each case's `command.json`.

## Optional candidate for a 32 GiB machine

`search/candidate32-plan.json` is a **modeled-only** smaller complete-IOPP pair.
It reuses a previously checked row-20 sparse base, total message size `2^22`,
eight workers, ERA interleaving exponent 2, output exponent 19/rate 1/8, and
termination exponent 11. The model predicts about 1.667 MB for ERA versus
2.313 MB for local BaseFold, with ERA peak including margin about 21.513 GiB.
No proof hash or measured memory/time is claimed for this candidate. It needs a
fresh verified proof run on the user's own sufficiently provisioned hardware
before being offered as expected reviewer evidence. It is not suitable for a
16 GiB machine, and it does not establish a smaller proof for every low-memory
configuration or input size.

The saved large plan remains the source of the paper's Tables 4 and 6. This
optional smaller plan does not alter those historical measurements.
