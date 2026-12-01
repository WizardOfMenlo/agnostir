# Immutable official Rust 1.92.0/bookworm image.
FROM rust:1.92.0-bookworm@sha256:e90e846de4124376164ddfbaab4b0774c7bdeef5e738866295e5a90a34a307a2
ARG RUSTFLAGS=""
ENV RUSTFLAGS=${RUSTFLAGS} PYTHONDONTWRITEBYTECODE=1
# Freeze apt resolution as well as the base image. Python meta-package versions
# match the retained container inventory; all transitive apt choices come from
# the same immutable snapshot, rather than today's Debian mirrors.
ARG DEBIAN_SNAPSHOT=20261016T000000Z
RUN rm -f /etc/apt/sources.list /etc/apt/sources.list.d/*.sources /etc/apt/sources.list.d/*.list \
    && printf 'deb [check-valid-until=no] https://snapshot.debian.org/archive/debian/%s/ bookworm main\n' "$DEBIAN_SNAPSHOT" > /etc/apt/sources.list \
    && printf 'deb [check-valid-until=no] https://snapshot.debian.org/archive/debian-security/%s/ bookworm-security main\n' "$DEBIAN_SNAPSHOT" >> /etc/apt/sources.list \
    && apt-get -o Acquire::Check-Valid-Until=false update \
    && apt-get install -y --no-install-recommends python3=3.11.2-1+b1 python3-venv=3.11.2-1+b1 \
    && rm -rf /var/lib/apt/lists/* && python3 -m venv /opt/analysis
ENV PATH="/opt/analysis/bin:${PATH}"
WORKDIR /artifact
COPY . .
# Complete reviewer archives contain these sources and both Linux wheel sets.
# A repository checkout can use the online fallback with the same pinned versions.
RUN if [ -d dependencies/wheels ]; then \
      python -m pip install --no-index --find-links dependencies/wheels -r requirements-analysis.txt; \
    else python -m pip install --no-cache-dir -r requirements-analysis.txt; fi
RUN if [ -d dependencies/vendor ]; then \
      mkdir -p .cargo && cp dependencies/cargo-config.toml .cargo/config.toml; \
    fi \
    && cargo build --locked --release --bin interleaved_iopp --bin compare_iopps \
    && cargo test --release --locked --lib --no-run \
    && cargo test --release --locked --lib --no-default-features --no-run \
    && python -B artifact/provenance/verify.py \
    && rustc -Vv > artifact/container-compiler.txt \
    && python -m pip freeze > artifact/container-python.txt \
    && dpkg-query -W > artifact/container-system-packages.txt
ENTRYPOINT ["bash", "artifact/run.sh"]
CMD ["smoke", "/results/smoke"]
