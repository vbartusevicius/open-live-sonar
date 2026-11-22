# Native arm64 autorouter bench (hardware/pipeline/route_bench.py): every free CLI router, pinned, ≥ 7 days old.
# pcb-route is left out: it needs KiCad 10 pcbnew and the Mojo compiler.
# Routers read Specctra DSN / .kicad_pcb written by the KiCad image and write SES / .kicad_pcb back; no KiCad here.
FROM rust:1.99-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates pkg-config python3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git clone https://github.com/h3ll5ur7er/traxide && cd traxide && git checkout f365d0ca83aa65b1435cae042bdb4c70c3dd4553 \
    && cargo build --release --quiet && ls target/release
RUN git clone https://github.com/sequoia-hope/copperroute && cd copperroute \
    && git checkout 32d83dec7b80ab0a96dae480b9f35380b9c862f4 && cargo build --release 2>&1 | tail -3
RUN git clone --depth 1 --branch v0.23.8 https://github.com/drandyhaas/KiCadRoutingTools krt \
    && cd krt/rust_router && cargo build --release 2>&1 | tail -3
RUN mkdir -p /out/bin && cp traxide/target/release/traxide copperroute/target/release/copperroute /out/bin/ \
    && cp krt/rust_router/target/release/libgrid_router.so krt/grid_router.so && cp krt/grid_router.so krt/rust_router/grid_router.so && cp -r krt /out/krt

FROM eclipse-temurin:25-jre
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-numpy python3-scipy python3-shapely \
    python3-pil python3-pip git curl ca-certificates && rm -rf /var/lib/apt/lists/* \
    && pip install --break-system-packages --no-cache-dir ortools==9.15.6755
COPY --from=build /out/bin/ /usr/local/bin/
COPY --from=build /out/krt /opt/krt
RUN curl -fsSL https://github.com/parisxmas/fastroute/releases/download/v0.1.14/fastroute-0.1.14-linux-arm64.tar.gz \
    | tar -xz -C /opt && ln -s "$(find /opt -maxdepth 3 -name fastroute -type f | head -1)" /usr/local/bin/fastroute
RUN curl -fsSL -o /opt/freerouting.jar \
    https://github.com/freerouting/freerouting/releases/download/v2.5.0/freerouting-2.5.0.jar
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
