# PCB feasibility pipeline (hardware/pipeline/):
#   - amd64 (CI): official Docker Hub `kicad/kicad:10.0` (no Launchpad PPA dependency)
#   - arm64 (Apple Silicon): native Ubuntu 24.04 + KiCad 10 PPA (`10.0.8`)
ARG TARGETARCH

FROM kicad/kicad:10.0 AS base-amd64
USER root
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends python3-pip python3-pytest ca-certificates \
    && pip install --break-system-packages --no-cache-dir ortools==9.15.6755 \
    && rm -rf /var/lib/apt/lists/*

FROM ubuntu:24.04 AS base-arm64
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends software-properties-common gpg-agent ca-certificates \
    && add-apt-repository -y ppa:kicad/kicad-10.0-releases \
    && apt-get update && apt-get install -y --no-install-recommends kicad python3-pip python3-pytest \
    && pip install --break-system-packages --no-cache-dir ortools==9.15.6755 \
    && rm -rf /var/lib/apt/lists/*

FROM base-${TARGETARCH} AS final
WORKDIR /work
