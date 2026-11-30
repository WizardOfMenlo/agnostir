#!/usr/bin/env bash
# Native Linux/WSL Bash or macOS Bash; run from any working directory.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
mode=smoke
offline=false
check_only=false
for arg in "$@"; do
    case "$arg" in
        --offline) offline=true ;;
        --check-only) check_only=true ;;
        evidence|paper|paper-search|check|smoke|paper22|interleaved28|codeswitch28|full28) mode=$arg ;;
        *) echo "Usage: bash artifact/setup.sh [MODE] [--offline] [--check-only]" >&2; exit 2 ;;
    esac
done
python=${PYTHON:-python3}
if [[ -z "${PYTHON-}" && -x "$root/.venv/bin/python" ]]; then python="$root/.venv/bin/python"; fi
"$python" -c 'import sys; sys.exit("Python >=3.11 required; select it with PYTHON=python3.11") if sys.version_info < (3,11) else None'
"$python" -B artifact/preflight.py --mode "$mode" --skip-python-packages
if [[ "$check_only" == true ]]; then "$python" -B artifact/preflight.py --mode "$mode"; exit 0; fi
if [[ "$mode" == evidence ]]; then exit 0; fi
if ! "$python" -c 'import importlib.metadata as m; assert m.version("numpy")=="2.4.1" and m.version("scipy")=="1.17.0"' 2>/dev/null; then
    if [[ "$python" != "$root/.venv/bin/python" ]]; then
        "$python" -m venv "$root/.venv"
        python="$root/.venv/bin/python"
    fi
    pip_args=(--disable-pip-version-check -r requirements-analysis.txt)
    if [[ "$offline" == true ]]; then
        if [[ ! -d dependencies/wheels ]]; then echo "Offline wheels missing: unpack the complete artifact." >&2; exit 2; fi
        pip_args+=(--no-index --find-links dependencies/wheels)
    fi
    "$python" -m pip install "${pip_args[@]}"
fi
"$python" -B artifact/preflight.py --mode "$mode"
if [[ "$mode" == paper || "$mode" == paper-search ]]; then exit 0; fi
cargo_args=()
if [[ -f dependencies/cargo-config.toml ]]; then
    cargo_args+=(--config "$root/dependencies/cargo-config.toml"
        --config "source.vendored-sources.directory=\"$root/dependencies/vendor\"")
fi
# Validate an extracted bundle without changing the user's global Cargo config.
if [[ -n "${ERA_CARGO_CONFIG-}" ]]; then cargo_args+=(--config "$ERA_CARGO_CONFIG"); fi
if [[ "$offline" == true ]]; then cargo_args+=(--offline); fi
CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-1} cargo "${cargo_args[@]}" build --locked --release --bin interleaved_iopp --bin compare_iopps
printf 'Setup complete. Use PYTHON=%q bash artifact/run.sh %q results/new-run\n' "$python" "$mode"
