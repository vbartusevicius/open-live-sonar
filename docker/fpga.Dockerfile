# Native arm64 ECP5 FPGA + C++20 DSP verification toolchain (all versions pinned, > 7 days old).
# Provides Yosys, nextpnr-ecp5, fpga-trellis (ecppack/ecppll), Verilator, g++ (C++20), Amaranth HDL, and cocotb.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 AMARANTH_USE_YOSYS=system
RUN apt-get update && apt-get install -y --no-install-recommends \
    yosys \
    nextpnr-ecp5 \
    fpga-trellis \
    verilator \
    make \
    g++ \
    cmake \
    python3 \
    python3-dev \
    python3-pip \
    python3-pytest \
    && pip install --break-system-packages --no-cache-dir \
       amaranth==0.5.10 \
       cocotb==1.9.2 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work
