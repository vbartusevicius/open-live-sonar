# Pinned multi-arch (arm64 + amd64) WebAssembly + TypeScript + Capacitor display app toolchain.
# Node 22.14.0 LTS (2025-02-11, > 7 days old) + Debian Bookworm Emscripten (C++20 -> WASM), CMake, g++, Python3.
FROM node:22.14.0-bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    emscripten \
    cmake \
    g++ \
    make \
    python3 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work
