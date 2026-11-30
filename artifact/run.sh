#!/usr/bin/env bash
# Run in Linux/WSL Bash, macOS Bash, or the supplied container.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
mode=${1:-smoke}
output=${2:-results/artifact-$mode}
threads=${THREADS:-8}
samples=${SAMPLES:-1}
python=${PYTHON:-python3}
if [[ -z "${PYTHON-}" && -x "$root/.venv/bin/python" ]]; then python="$root/.venv/bin/python"; fi
"$python" -c 'import sys; sys.exit("Python >=3.11 required; set PYTHON=python3.11") if sys.version_info < (3,11) else None'
case "$mode" in evidence|paper|paper-search|check|smoke|paper22|full28|codeswitch28|interleaved28) ;; *)
    echo 'Modes: evidence, paper, paper-search, check, smoke, paper22, full28, codeswitch28, interleaved28' >&2; exit 2;; esac
preflight_args=(--mode "$mode")
if [[ "$mode" != evidence && "$mode" != paper && "$mode" != paper-search ]]; then preflight_args+=(--check-binaries); fi
"$python" -B artifact/preflight.py "${preflight_args[@]}"
if [[ "$mode" == evidence ]]; then
    "$python" -B artifact/validate.py evidence .
    if [[ -d evidence ]]; then "$python" -B artifact/summarize.py evidence
    else echo 'Repository checkout: use paper mode for retained-evidence comparisons.'; fi
    exit 0
fi
if [[ "$mode" == paper || "$mode" == paper-search ]]; then
    args=("$output")
    if [[ "$mode" == paper-search ]]; then args+=(--full-search); fi
    "$python" -B artifact/reproduce_paper.py "${args[@]}"
    exit 0
fi
if [[ -e "$output" ]]; then echo "Output already exists: $output" >&2; exit 2; fi
if [[ "$mode" == full28 || "$mode" == codeswitch28 || "$mode" == interleaved28 ]]; then
    experiment=both
    budget=112
    [[ "$mode" != codeswitch28 ]] || experiment=codeswitching
    if [[ "$mode" == interleaved28 ]]; then experiment=interleaved; budget=70; fi
    "$python" -B scripts/run_large_iopp_plan.py artifact/evaluation-plan.json "$output" \
        --logs 28 --threads 16 --samples "$samples" --warmups 1 --memory-budget-gib "$budget" \
        --experiment "$experiment" --instance-type "${INSTANCE_TYPE:-unspecified}" --profile
    "$python" -B artifact/validate.py run "$output"
    "$python" -B artifact/summarize.py "$output"
    if [[ "$mode" == full28 ]]; then compare_args=(--interleaved28-results "$output" --codeswitch28-results "$output")
    elif [[ "$mode" == interleaved28 ]]; then compare_args=(--interleaved28-results "$output")
    else compare_args=(--codeswitch28-results "$output"); fi
    "$python" -B artifact/reproduce_paper.py "$output/paper-comparison" "${compare_args[@]}"
    "$python" -B artifact/validate.py manifest "$output"
    exit 0
fi
mkdir -p "$output"
output=$(cd "$output" && pwd)
"$python" -B artifact/snapshot.py "$output"
{
    date -u +%FT%TZ
    uname -a
    rustc -Vv
    cargo -V
    "$python" --version
    "$python" -m pip freeze
    printf 'mode=%s\nthreads=%s\nwarmups=1\nsamples=%s\nRUSTFLAGS=%s\n' "$mode" "$threads" "$samples" "${RUSTFLAGS-}"
    command -v lscpu >/dev/null && lscpu || true
} > "$output/environment.txt" 2>&1
cargo_args=()
if [[ -f dependencies/cargo-config.toml ]]; then
    cargo_args+=(--config "$root/dependencies/cargo-config.toml"
        --config "source.vendored-sources.directory=\"$root/dependencies/vendor\"")
fi
if [[ -n "${ERA_CARGO_CONFIG-}" ]]; then cargo_args+=(--config "$ERA_CARGO_CONFIG"); fi
if [[ "$mode" == check || "$mode" == smoke ]]; then
    cargo "${cargo_args[@]}" test --release --locked --lib > "$output/tests.log" 2>&1
    cargo "${cargo_args[@]}" test --release --locked --lib --no-default-features > "$output/tests-serial.log" 2>&1
    "$python" -B -m unittest discover -s distance-analysis -v > "$output/distance-tests.log" 2>&1
    "$python" -B -m unittest discover -s scripts -p test_large_iopp_plan.py -v > "$output/model-tests.log" 2>&1
    "$python" -B -m unittest discover -s artifact -p 'test_*.py' -v > "$output/artifact-tests.log" 2>&1
    "$python" -B scripts/calibrate_interleaved.py > "$output/calibration.json"
fi
if [[ "$mode" != check ]]; then
    for code in era basefold brakedown ea; do
        args=(--message-log 22 --eta 6)
        [[ "$mode" != smoke ]] || args=(--message-log 18 --eta 2 --queries 32)
        target/release/interleaved_iopp --code "$code" "${args[@]}" --threads "$threads" \
            --samples "$samples" --warmups 1 --proof-out "$output/$code.proof" --csv \
            > "$output/interleaved-$code.csv" 2> "$output/interleaved-$code.log"
    done
    if [[ "$mode" == smoke ]]; then
        target/release/compare_iopps --smoke --threads "$threads" --samples 1 --warmups 1 \
            --proof-dir "$output/proofs" > "$output/iopps.csv" 2> "$output/iopps.log"
    fi
    "$python" -B artifact/validate.py run "$output"
    "$python" -B artifact/summarize.py "$output"
    if [[ "$mode" == paper22 ]]; then
        "$python" -B artifact/reproduce_paper.py "$output/paper-comparison" --paper22-results "$output"
    fi
fi
"$python" -B artifact/validate.py manifest "$output"
printf 'Completed: %s\n' "$output"
