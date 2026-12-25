# Multi-arch native EDA image: Debian 13 trixie-slim plus KiCad 10.0.9
# from trixie-backports, with every apt suite pinned to immutable
# snapshot.debian.org content at DEBIAN_SNAPSHOT. Snapshot archives retain
# superseded package versions; signature verification remains enabled.
ARG TARGETARCH

FROM public.ecr.aws/docker/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS base
ARG DEBIAN_SNAPSHOT=20261225T143819Z
ARG KICAD_VERSION=10.0.9+dfsg-1~bpo13+1
ARG KICAD_DATA_VERSION=10.0.9-1~bpo13+1
ARG KICAD_TEMPLATES_VERSION=10.0.0-1~bpo13+1
ENV DEBIAN_FRONTEND=noninteractive
RUN rm -f /etc/apt/sources.list.d/debian.sources \
    && printf '%s\n' \
       "deb http://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}/ trixie main" \
       "deb http://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}/ trixie-updates main" \
       "deb http://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}/ trixie-backports main" \
       "deb http://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}/ trixie-security main" \
       > /etc/apt/sources.list.d/debian-snapshot.list \
    && printf '%s\n' 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99snapshot \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
       kicad=${KICAD_VERSION} \
       kicad-footprints=${KICAD_DATA_VERSION} \
       kicad-symbols=${KICAD_DATA_VERSION} \
       kicad-templates=${KICAD_TEMPLATES_VERSION} \
       libngspice0 ngspice \
       python3-pip python3-venv curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

FROM base AS final
ARG TARGETARCH
ENV PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-pytest \
    && pip install --break-system-packages --no-cache-dir ortools==9.15.6755 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work
