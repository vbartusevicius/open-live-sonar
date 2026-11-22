#!/usr/bin/env python3
"""Zoomed cross-section: flat L-shaped SUS304 bezel, soft PU resting on L-lip, 1.0 mm Hard PU fill, thinner PZT border.

    python3 tools/drawings/seal_section.py   # -> build/drawings/v2-1row-120deg/seal-cross-section.svg
"""

from pathlib import Path

import stake_head as d

OUT = Path(__file__).resolve().parents[2] / "build" / "drawings" / "v2-1row-120deg" / "seal-cross-section.svg"
P = d.for_channels(32)
C = d.C


def draw_section(ox: float, oy: float, s: float) -> None:
    X = lambda z: ox + (z + 3.5) * s  # noqa: E731
    Y = lambda y: oy + (10.5 - y) * s  # noqa: E731
    H = lambda dy: dy * s  # noqa: E731

    bw = P.bezel_wall                          # 2.00 mm
    bg = P.bezel_gap                           # 1.00 mm Hard PU channel
    lt = P.bezel_lip_t                         # 0.80 mm flat unstepped L-lip
    lip_ov = P.bezel_lip_overlap               # 1.00 mm overlap onto vendor plate's soft PU rim
    t = P.plate_t                              # 7.60 mm total (0.80 L-lip + 6.80 uniform vendor stack)
    y_pzt0 = P.pzt_inset_y                     # 1.40 mm (thinner 3.60 mm T/B border -> y = 1.40..5.00; 2.00 mm on L/R!)
    y_wall = y_pzt0 - bg                       # 0.40 mm bezel inner vertical wall
    y_bz0 = y_wall - bw                        # -1.60 mm bezel outer wall
    y_bore = y_bz0 - P.pocket_clr              # -1.80 mm smooth CNC-PC pocket bore
    y_lip_win = y_bz0 + P.lip_overlap          # +0.90 mm shell front lip inner edge
    y_bezel_win = y_pzt0 + lip_ov              # +2.40 mm bezel L-lip inner edge
    gz0, gw, gd = P.eseal_z0, P.eseal_groove_w, P.bezel_groove_depth
    zc = gz0 + gw / 2                          # z = 1.75 mm O-ring seal line

    # 1. Water region + short wet crevice stopping right at z = 1.75 mm O-ring
    d.rect(X(-3.5), Y(10.5), H(1.5), H(19.0), fill="#bfe3f7", stroke="none")
    d.rect(X(-2.0), Y(10.5), H(2.0), H(10.5 - y_lip_win), fill="#bfe3f7", stroke="none")
    d.rect(X(0.0), Y(10.5), H(lt), H(10.5 - y_bezel_win), fill="#bfe3f7", stroke="none")
    d.rect(X(-0.08), Y(y_lip_win), H(0.16), H(y_lip_win - y_bore), fill="#5dade2", stroke="none")
    d.rect(X(0.0), Y(y_bz0 + 0.02), H(zc), H(P.pocket_clr + 0.04), fill="#5dade2", stroke="none")

    # 2. Dry cavity background
    d.rect(X(0.0), Y(10.5), H(13.3), H(10.5 - y_bore), fill="#fafafa", stroke="#ddd", sw=0.6)
    d.rect(X(0.0), Y(10.5), H(lt), H(10.5 - y_bezel_win), fill="#bfe3f7", stroke="none")

    # 3. 3D-Printed FDM ASA Shell + front lip + D-flatted post boss + M2.5 heat-set brass insert + 0.3 mm DIN 988 shim
    d.rect(X(-2.0), Y(y_bore), H(15.3), H(8.5 + y_bore), fill="#d5d8dc", stroke="#2c3e50", sw=1.4)
    pts_lip = [(X(-2.0), Y(y_bore)), (X(-2.0), Y(y_lip_win - P.lip_chamfer)),
               (X(-2.0 + P.lip_chamfer), Y(y_lip_win)), (X(0.0), Y(y_lip_win)), (X(0.0), Y(y_bore))]
    d.path("M " + " L ".join(f"{px:.1f} {py:.1f}" for px, py in pts_lip) + " Z",
           fill="#d5d8dc", stroke="#2c3e50", sw=1.4)
    d.rect(X(t), Y(y_bore), H(P.z_mod - P.shim_nom - t), H(8.5 + y_bore), fill="#d5d8dc", stroke="#2c3e50", sw=1.2)
    d.rect(X(P.z_mod - P.shim_nom - 2.8), Y(-4.3 + 1.75), H(2.8), H(3.5), fill="#d4ac0d", stroke="#7d6608", sw=1.0)
    d.rect(X(P.z_mod - P.shim_nom), Y(-4.3 + 2.5), H(P.shim_nom), H(5.0), fill="#7f8c8d", stroke="#333", sw=0.8)

    # 4. Simple Flat L-shaped SUS304 Bezel + front-shifted external O-ring groove (z = 1.00..4.20 mm for 2.50 mm O-ring)
    d.rect(X(0.0), Y(y_wall), H(t), H(bw), fill="#5d6d7e", stroke="#1c2833", sw=1.3)
    d.rect(X(0.0), Y(y_bezel_win), H(lt), H(y_bezel_win - y_wall), fill="#5d6d7e", stroke="#1c2833", sw=1.3)
    d.rect(X(gz0), Y(y_bz0 + gd), H(gw), H(gd + 0.02), fill="#fafafa", stroke="#1c2833", sw=1.1)
    d.rect(X(gz0), Y(y_bz0 + gd), H(gw / 2), H(gd + P.pocket_clr), fill="#bfe3f7", stroke="none")

    # 5. Compressed 2.50 mm Radial O-Ring (sized for 3D-printed FDM ASA bore tolerances: 17–31 % squeeze!)
    ow = 3.14159 * (P.eseal_cs / 2) ** 2 / P.eseal_l
    d.rect(X(zc - ow / 2), Y(y_bz0 + gd), H(ow), H(P.eseal_l), fill="#e67e22", stroke="#6e2c00", sw=1.4, rx=12)

    # 6. 1.00 mm Rigid Shore-D 80 Hard PU Perimeter Fill (z = 0.80..7.60 mm, y = 0.40..1.40 mm)
    d.rect(X(lt), Y(y_pzt0), H(t - lt), H(bg), fill="#5c6bc0", stroke="#283593", sw=1.1)

    # 7. Uniform 6.80 mm Vendor Plate (z = 0.80..7.60 mm, y >= 1.40 mm):
    #    continuous 1.00 mm Soft PU (rests directly on L-lip!) + 1.50 mm Matching + 4.30 mm PZT
    d.rect(X(lt), Y(10.5), H(P.pu_t), H(10.5 - y_pzt0), fill="#abebc6", stroke="#1e8449", sw=1.1)
    d.rect(X(lt + P.pu_t), Y(10.5), H(P.match_t), H(10.5 - y_pzt0), fill="#af7ac5", stroke="#4a235a", sw=1.0)
    d.rect(X(lt + P.pu_t + P.match_t), Y(10.5), H(P.pzt_t), H(10.5 - y_pzt0), fill="#6c3483", stroke="#2e113d", sw=1.1)
    d.rect(X(lt + P.pu_t + P.match_t), Y(5.0), H(P.pzt_t), H(5.0 - y_pzt0), fill="#8d7b99", stroke="#2e113d", sw=0.8)
    # Schematic dashed GND connection (vendor's preferred method) + border isolation kerf
    d.line(X(lt + P.pu_t + 0.15), Y(2.9), X(t + 0.10), Y(2.2), stroke="#d4af37", sw=2.0, dash="4 3")
    d.rect(X(lt + P.pu_t + 0.20), Y(5.125), H(P.match_t + P.pzt_t - 0.20), H(0.25), fill="#f9e79f", stroke="#b7950b", sw=0.8)
    d.rect(X(lt + P.pu_t + P.match_t - 0.08), Y(10.5), H(0.10), H(5.3), fill="#d0d3d4", stroke="none")
    d.rect(X(t), Y(10.5), H(0.12), H(5.3), fill="#bfc9ca", stroke="none")
    d.rect(X(t + 0.12), Y(9.2), H(0.14), H(1.8), fill="#f1c40f", stroke="#7d6608", sw=0.6)
    d.rect(X(t), Y(3.05), H(0.22), H(1.60), fill="#f1c40f", stroke="#7d6608", sw=0.8)

    # 8. SUS304 Support Rib + 0.30 mm RTV Pad + rx-front-32 PCB + Spring Pins
    d.rect(X(t), Y(6.5), H(P.pad_t), H(P.rib_w), fill="#ec407a", stroke="#880e4f", sw=0.8)
    d.rect(X(t + P.pad_t), Y(6.5), H(P.rib_h), H(P.rib_w), fill="#5d6d7e", stroke="#1c2833", sw=1.0)
    d.rect(X(P.z_mod), Y(10.5), H(P.mod_t), H(18.0), fill="#2ecc71", stroke="#145a32", sw=1.2)
    for py, lab in ((1.80, "GND spring pin (JG1..4) on PZT gold pad (front→back GND by vendor)"),
                    (8.30, "RX signal spring pin on element gold spot")):
        d.rect(X(P.z_mod - 2.0), Y(py + 0.5), H(2.0), H(1.0), fill="#f39c12", stroke="#7e5109", sw=0.8)
        d.rect(X(t + 0.22), Y(py + 0.225), H(P.z_mod - 2.0 - t - 0.22), H(0.45), fill="#f4d03f", stroke="#7e5109", sw=0.8)
        d.leader(X(P.z_mod - 0.5), Y(py), X(13.6), Y(py), lab, 12, "start", color="#7e5109")

    # Direct layer labels
    d.text(X(-2.75), Y(9.2), "WATER", 13, "middle", weight="bold", fill="#0b4f6c")
    d.text(X(lt + 0.5), Y(9.8), "PU", 10, "middle", weight="bold", fill="#145a32")
    d.text(X(lt + 1.75), Y(9.8), "Match", 10, "middle", weight="bold", fill="#ffffff")
    d.text(X(lt + 4.65), Y(9.8), "Active PZT", 12, "middle", weight="bold", fill="#ffffff")
    d.text(X(lt + 4.65), Y(3.2), "Inactive PZT", 10, "middle", weight="bold", fill="#ffffff")
    d.text(X(lt + 4.65), Y(2.7), "(3.6 T/B, 2.0 L/R)", 9, "middle", fill="#f2f4f4")
    d.text(X(5.6), Y(y_wall - 1.2), "SUS304 Bezel", 11, "middle", weight="bold", fill="#ffffff")
    d.text(X(3.8), Y(-5.2), "3D-Printed FDM ASA Shell", 13, "middle", weight="bold", fill="#2c3e50")
    d.text(X(P.z_mod + 0.8), Y(9.8), "PCB", 11, "middle", weight="bold", fill="#ffffff")

    lx, rx = X(-3.8), X(13.6)
    d.leader(X(lt + 0.5), Y(7.0), lx, Y(7.0), "uniform 1.00 mm soft PU (full face — simplest for vendor!)", 12, "end", "#196f3d")
    d.leader(X(lt + 0.2), Y(1.9), lx, Y(4.2), f"soft PU rests flat on {lt:.2f} mm L-lip (dams liquid Hard PU & insulates GND)", 12, "end", "#196f3d")
    d.leader(X(lt / 2), Y(1.7), lx, Y(2.0), f"simple unstepped {lt:.2f} mm SUS304 L-lip", 12, "end", "#1c2833")
    d.leader(X(-1.0), Y(-0.4), lx, Y(-0.6), "3D-printed FDM ASA front lip (stops on solid z=0 steel rim)", 12, "end", "#2c3e50")
    d.leader(X(gz0 / 2), Y(y_bz0 + 0.2), lx, Y(-3.6), f"{gz0:.2f} mm front steel flange (aligned with L-lip; groove z={gz0:.2f}..{gz0+gw:.2f})", 12, "end", "#a04000")

    d.leader(X(t + 1.0), Y(5.0), rx, Y(5.0), "SUS304 rib + 0.30 mm RTV acoustic pad", 12, "start", "#880e4f")
    d.leader(X(4.4), Y(y_wall + 0.5), rx, Y(0.6), "1.00 mm Shore-D 80 HARD PU fill (poured from back; bonds to soft PU & PZT)", 12, "start", "#283593")
    d.leader(X(zc), Y(y_bz0 + gd / 2), rx, Y(-2.2), f"2.50 mm radial O-ring (24 % squeeze; sized for sanded FDM ASA bore!)", 12, "start", "#a04000")
    d.leader(X(P.z_mod - 1.2), Y(-4.3), rx, Y(-4.8), "melt-in M2.5 brass heat-set insert + 0.30 mm DIN 988 shim", 12, "start", "#7d6608")

    yb = Y(-8.5) + 34
    d.dim_h(X(-2.0), X(0.0), yb, "lip 2.0")
    d.dim_h(X(0.0), X(lt), yb, f"{lt:.1f}")
    d.dim_h(X(lt), X(t), yb, f"vendor stack {P.vendor_stack_t:.1f} mm (total {t:.1f})")
    d.dim_h(X(t), X(P.z_mod), yb, f"pins {P.z_mod - t:.1f}")
    d.dim_h(X(0.0), X(gz0), yb + 28, f"{gz0:.2f}")
    d.dim_h(X(gz0), X(gz0 + gw), yb + 28, f"groove {gw:.2f}")


def main() -> None:
    Wc, Hc = 2120, 1080
    d.parts.clear()
    d.parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wc}" height="{Hc}" viewBox="0 0 {Wc} {Hc}" '
                   f'font-family="Helvetica, Arial, sans-serif">')
    d.rect(0, 0, Wc, Hc, fill="#ffffff", stroke="none")
    d.text(40, 44, "Front-Seal Cross-Section: 1.0 mm L-Lip, 1.0 mm O-Ring Flange & 1.0 mm Hard-PU Fill (44 px/mm)", 24, weight="bold")
    d.text(40, 68, "ADR-0035 · uniform 6.8 mm vendor plate · soft PU rests on 1.0 mm L-lip · 1.0 mm front O-ring flange · 1.0 mm Hard PU fill",
           13, fill=C["muted"])
    draw_section(580, 125, 44.0)
    d.parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(d.parts), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
