# PCB feasibility pipeline (hardware/pipeline/): native arm64 KiCad 10 (pcbnew Python API, kicad-cli DRC + render)
# from ppa:kicad/kicad-10.0-releases (10.0.8, 2026-10-29, > 7 days old) to avoid x86_64 emulation loss on macOS.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends software-properties-common gpg-agent ca-certificates \
    && add-apt-repository -y ppa:kicad/kicad-10.0-releases \
    && apt-get update && apt-get install -y --no-install-recommends kicad python3-pip python3-pytest \
    && pip install --break-system-packages --no-cache-dir ortools==9.15.6755 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work
