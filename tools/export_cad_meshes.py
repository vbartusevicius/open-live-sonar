#!/usr/bin/env python3
"""Export photorealistic PBR-material glTF 2.0 (.glb) assemblies for 32ch, 128ch, and pocket-pod.

    docker compose run --rm -T cad tools/export_cad_meshes.py
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mechanical"))

from fls_mech import assembly, pocket_pod  # noqa: E402
from fls_mech.makers import material_of  # noqa: E402
from fls_mech.params import for_channels  # noqa: E402

OUT_DIR = ROOT / "build" / "renders" / "glb"

# Realistic physical PBR materials: (baseColor RGBA linear-ish, metallic, roughness)
PBR_MATERIALS: dict[str, tuple[tuple[float, float, float, float], float, float]] = {
    "asa": ((0.14, 0.16, 0.19, 1.0), 0.04, 0.56),           # Matte charcoal FDM ASA (32ch)
    "asa_cf": ((0.09, 0.10, 0.12, 1.0), 0.10, 0.48),        # Deep matte carbon-filled ASA-CF (128ch)
    "steel": ((0.76, 0.79, 0.82, 1.0), 0.88, 0.26),         # Brushed SUS304 stainless steel
    "aluminium": ((0.72, 0.75, 0.78, 1.0), 0.85, 0.30),     # Machined aluminium / WetLink
    "pzt": ((0.24, 0.27, 0.32, 1.0), 0.08, 0.34),           # Acoustic soft Rho-c PU + PZT ceramic plate
    "epoxy": ((0.18, 0.22, 0.30, 1.0), 0.05, 0.22),         # Glossy Shore-D 80 Hard-PU fill
    "fr4": ((0.07, 0.34, 0.16, 1.0), 0.12, 0.36),           # Emerald green ENIG FR4 PCB
    "module": ((0.05, 0.17, 0.34, 1.0), 0.15, 0.34),        # Deep navy Colorlight i9 FPGA board
    "gold": ((0.92, 0.74, 0.22, 1.0), 0.94, 0.18),          # Gold-plated spring pins
    "brass": ((0.78, 0.60, 0.22, 1.0), 0.88, 0.26),         # Brass SMT standoffs
    "copper": ((0.82, 0.44, 0.20, 1.0), 0.92, 0.22),        # 3M 1181 copper foil
    "elastomer": ((0.88, 0.28, 0.08, 1.0), 0.02, 0.45),     # High-vis orange-red Viton/NBR O-ring
    "silicone": ((0.65, 0.20, 0.30, 1.0), 0.02, 0.40),      # RTV silicone bond line
    "cork": ((0.55, 0.38, 0.20, 1.0), 0.02, 0.75),          # Cork-rubber pad
    "connector": ((0.08, 0.08, 0.09, 1.0), 0.06, 0.42),     # Black LCP B2B/stacker connector
    "desiccant": ((0.88, 0.86, 0.81, 1.0), 0.00, 0.82),     # Tyvek desiccant pack
    "lipo": ((0.70, 0.73, 0.77, 1.0), 0.72, 0.30),          # Silver foil Li-Po pouches
    "switch_red": ((0.75, 0.12, 0.12, 1.0), 0.20, 0.28),    # IP67 red/metal pushbutton
    "fpc_gold": ((0.82, 0.48, 0.10, 1.0), 0.45, 0.32),      # Polyimide FPC Wi-Fi 6 antennas
    "gland": ((0.28, 0.31, 0.35, 1.0), 0.12, 0.42),         # Grey-black IP68 cable gland
    "poe_blue": ((0.06, 0.24, 0.48, 1.0), 0.12, 0.36),      # Blue pocket-poe PCB
    "pc": ((0.70, 0.84, 0.92, 1.0), 0.05, 0.18),
}


def _write_glb(named_meshes: list[tuple[str, str, cq.Shape]], out_path: Path) -> None:
    """Write a clean binary glTF 2.0 (.glb) with per-material PBR parameters."""
    mat_names = sorted({mat for _, mat, _ in named_meshes})
    mat_index = {m: i for i, m in enumerate(mat_names)}
    materials = []
    for m in mat_names:
        rgba, metallic, roughness = PBR_MATERIALS.get(m, ((0.5, 0.5, 0.5, 1.0), 0.1, 0.5))
        materials.append({
            "name": m,
            "pbrMetallicRoughness": {
                "baseColorFactor": list(rgba),
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
            "doubleSided": True,
        })

    bin_chunks = bytearray()
    buffer_views = []
    accessors = []
    primitives = []

    def _pad4():
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)

    for name, mat, shape in named_meshes:
        verts, tris = shape.tessellate(0.08, 0.16)
        if not verts or not tris:
            continue
        # Flatten vertices (scale mm -> meters for standard glTF scene scale)
        pos_data = bytearray()
        xs, ys, zs = [], [], []
        for v in verts:
            x, y, z = v.x * 0.001, v.y * 0.001, v.z * 0.001
            xs.append(x); ys.append(y); zs.append(z)
            pos_data.extend(struct.pack("<fff", x, y, z))

        idx_data = bytearray()
        for a, b, c in tris:
            idx_data.extend(struct.pack("<III", a, b, c))

        _pad4()
        pos_off = len(bin_chunks)
        bin_chunks.extend(pos_data)
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_off, "byteLength": len(pos_data), "target": 34962})
        pos_acc = len(accessors)
        accessors.append({
            "bufferView": pos_bv,
            "componentType": 5126,
            "count": len(verts),
            "type": "VEC3",
            "min": [min(xs), min(ys), min(zs)],
            "max": [max(xs), max(ys), max(zs)],
        })

        _pad4()
        idx_off = len(bin_chunks)
        bin_chunks.extend(idx_data)
        idx_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": idx_off, "byteLength": len(idx_data), "target": 34963})
        idx_acc = len(accessors)
        accessors.append({
            "bufferView": idx_bv,
            "componentType": 5125,
            "count": len(tris) * 3,
            "type": "SCALAR",
        })

        primitives.append({
            "attributes": {"POSITION": pos_acc},
            "indices": idx_acc,
            "material": mat_index[mat],
            "extras": {"partName": name},
        })

    _pad4()
    gltf = {
        "asset": {"version": "2.0", "generator": "open-live-sonar-cad"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": out_path.stem}],
        "meshes": [{"name": out_path.stem, "primitives": primitives}],
        "materials": materials,
        "buffers": [{"byteLength": len(bin_chunks)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_chunks)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_len))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_chunks), 0x004E4942))
        f.write(bin_chunks)
    print(f"Exported {out_path.relative_to(ROOT)} ({total_len // 1024} KB, {len(primitives)} parts)")


def _export_stake_head(channels: int) -> None:
    p = for_channels(channels)
    parts = assembly.build(p)
    shell_mat = "asa_cf" if channels == 128 else "asa"

    def _mat(pt) -> str:
        m = material_of(pt.name, p)
        return shell_mat if m == "asa" else m

    assembled = [(pt.name, _mat(pt), pt.shape) for pt in parts]
    exploded = [(pt.name, _mat(pt), pt.shape.translate(cq.Vector(0, 0, pt.explode * 0.78))) for pt in parts]
    _write_glb(assembled, OUT_DIR / f"stake-{channels}ch-assembled.glb")
    _write_glb(exploded, OUT_DIR / f"stake-{channels}ch-exploded.glb")


def _export_pocket_pod() -> None:
    parts = pocket_pod.build_pocket_pod()
    mat_map = {
        "pocket-pod-shell": "asa",
        "pocket-pod-lid": "asa",
        "oring-lid": "elastomer",
        "cells-4s-606090": "lipo",
        "gland-ftp-m16": "gland",
        "gasket-ftp-m16": "elastomer",
        "usbc-ip67-bulkhead": "gland",
        "gasket-usbc": "elastomer",
        "switch-m12-ip67": "switch_red",
        "vent-m12-ip68": "steel",
        "dummy-tr3000": "fr4",
        "dummy-pocket-poe": "poe_blue",
        "dummy-fpc-ant1": "fpc_gold",
        "dummy-fpc-ant2": "fpc_gold",
    }
    shifts = {
        "pocket-pod-shell": (0.0, 0.0, 0.0),
        "gland-ftp-m16": (-30.0, 0.0, 0.0),
        "gasket-ftp-m16": (-15.0, 0.0, 0.0),
        "usbc-ip67-bulkhead": (-28.0, 0.0, 0.0),
        "gasket-usbc": (-15.0, 0.0, 0.0),
        "switch-m12-ip67": (-24.0, 0.0, 0.0),
        "vent-m12-ip68": (-22.0, 0.0, 0.0),
        "cells-4s-606090": (0.0, 0.0, 34.0),
        "dummy-tr3000": (0.0, 0.0, 62.0),
        "dummy-pocket-poe": (0.0, 0.0, 88.0),
        "oring-lid": (0.0, 0.0, 104.0),
        "dummy-fpc-ant1": (0.0, 0.0, 118.0),
        "dummy-fpc-ant2": (0.0, 0.0, 118.0),
        "pocket-pod-lid": (0.0, 0.0, 130.0),
    }
    assembled = [(k, mat_map[k], solid.val()) for k, solid in parts.items()]
    exploded = [(k, mat_map[k], solid.translate(shifts[k]).val()) for k, solid in parts.items()]
    _write_glb(assembled, OUT_DIR / "pocket-pod-assembled.glb")
    _write_glb(exploded, OUT_DIR / "pocket-pod-exploded.glb")


def main() -> None:
    _export_stake_head(32)
    _export_stake_head(128)
    _export_pocket_pod()


if __name__ == "__main__":
    main()
