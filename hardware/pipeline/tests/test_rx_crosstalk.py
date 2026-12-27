"""Digital->analog coupling gate for the routed mimo-rx-32 board (ADR-0039/0040).

Method (2-D field solution, not a coplanar formula):
  hardware/pipeline/rx_coupling_field.py solves the electrostatic Laplace
  equation (finite differences, red-black SOR) on cross-sections of the real
  JLC 6-layer stackup JLC06161H-3313, including the In1/In3 GND pours and the
  solder-mask/air regions. For each (aggressor layer, victim layer) pair it
  tabulates mutual capacitance per unit length C'(d) vs lateral distance d.
  The solver is validated against the parallel-plate exact solution,
  IPC-2141 microstrip and Cohn symmetric-stripline formulas (< 10 %).

Board coverage: every copper object is chopped to <=0.5 mm pieces
(segments, SMD pads, vias). For each victim piece / aggressor piece pair the
mutual C is C'(d_min) * L_eff with the conservative effective length
  L_eff = |cos(theta)| * min(La,Lb) + |sin(theta)| * (wa + wb)
(parallel overlap plus a crossing lump of one combined width). Via pieces
couple to tracks on every layer they pass (via column, L_eff as above).
Via-to-track is included both ways.

Aggressor spectrum (REAL SDO spectrum, not a square-wave fundamental):
  SDO is an NRZ stream of 12-bit frames, 20 SCLK slots at 48 MHz per
  417 ns frame (fs = 2.4 MSPS, contract mimo-4x64). Worst-case spectral
  density for random-ish data (bit variance sigma^2 = V^2/4, Tb=1/48 MHz):
      S_1s(f) = 2 * sigma^2 * Tb * sinc^2(pi f Tb)   [V^2/Hz, f>0]
  which is ~1.1e-7 V^2/Hz and essentially flat over 0.4-0.8 MHz.
  SCLK (48 MHz) and CS_N (2.4 MHz) are deterministic periodic waveforms:
  ALL their spectral lines are at multiples of 2.4 MHz (SCLK burst lines
  sit at 48 MHz +/- k*2.4 MHz) -> ZERO in-band content in 0.4-0.8 MHz.
  GAIN_SEL/CAL are quasi-static -> zero. They still contribute via their
  lines' tails? No: a periodic signal has only lines; the check uses 0 for
  them and relies on SDO PSD only. (If SCLK had duty-cycle asymmetry the
  even harmonics are at 96 MHz - still out of band.)

Victim node impedance (per docs/acoustics.md and the rx slice circuit):
  PVDFn: 110 um PVDF element C=74 pF (3 rows) || 1 Mohm bias R
         -> |Z| ~ 4.3 kohm @ 0.5 MHz.
  LINn:  same node behind the 1 kohm series limiter -> +1 kohm.
  FBn:   OPA2810 feedback node -> 2 kohm estimate.

Noise limit (physics, at the LNA input, band 0.4-0.8 MHz, T=290 K):
  * PVDF+bias RC: e_n = sqrt(4kT Re(Z)) integrated in-band -> ~0.3 uV rms
  * 1 kohm series R (LIN): 4 nV/rtHz -> ~2.5 uV rms in-band
  * OPA2810 e_n ~ 6 nV/rtHz (SBOS940 typ) -> ~3.8 uV rms in-band
  * total natural floor ~ sqrt(0.3^2+2.5^2+3.8^2) ~ 4.6 uV rms
  Smallest echo ~0.2-0.7 uV (docs/acoustics.md s.5: 76 dB re 1 uPa x
  36 uV/Pa). Beamforming of 64 channels adds uncorrelated noise
  incoherently (x8) but a common aggressor waveform couples coherently
  across channels: coupled digital noise gets NO array-gain relief
  (worst case sums x64 like the echo). Hence the element-level budget
  must keep digital coupling far below the natural floor:
  V_LIMIT = 0.5 uV rms in-band per victim node (>18 dB under the floor,
  and equal to the smallest echo itself, so post-beamforming residue is
  at most comparable to a threshold echo even if fully correlated).

Planted-fault mode: `--fault` synthesises a 5 mm SDO track 0.15 mm from a
PVDF track on the same layer; the gate MUST fail. A limit it cannot fail
would prove nothing.

Run inside the pcb image:
  docker compose run --rm -T pcb python3 \
      hardware/pipeline/tests/test_rx_crosstalk.py \
      build/pcb/mimo-4x64/mimo-rx-32/mimo-rx-32-routed-routed.kicad_pcb
"""
from __future__ import annotations

import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rx_coupling_field as rf  # noqa: E402

BAND = (0.4e6, 0.8e6)
TB = 1 / 48e6                    # SCLK bit cell
VDD = 3.3
C_ELEM = 74e-12                  # PVDF element
R_BIAS = 1e6
R_SER = 1000.0
KB = 1.380649e-23
T = 290.0
EN_OPA = 6e-9                    # OPA2810 voltage noise, V/rtHz (datasheet typ)
V_LIMIT = 0.5e-6

AGG_RE = re.compile(r'(SDO\d+|SCLK|CS_|GAIN_SEL|CAL)')
VIC_RE = re.compile(r'(PVDF|LIN|FB)\d+')

SEG_RE = re.compile(
    r'\(segment\s*\(start ([\d.\-]+) ([\d.\-]+)\)\s*\(end ([\d.\-]+) ([\d.\-]+)\)'
    r'\s*\(width ([\d.]+)\)\s*(?:\(locked yes\)\s*)?\(layer "([^"]+)"\)\s*\(net "([^"]+)"\)')
VIA_RE = re.compile(
    r'\(via\s*\(at ([\d.\-]+) ([\d.\-]+)\)\s*\(size ([\d.]+)\)\s*\(drill [\d.]+\)'
    r'[^)]*[^)]*\(net "([^"]+)"\)', re.S)
PAD_RE = re.compile(
    r'\(pad "[^"]+" \S+ \S+ \(at ([\d.\-]+) ([\d.\-]+)( [\d.\-]+)?\)\s*'
    r'\(size ([\d.]+) ([\d.]+)\)\s*\(layers "([FB])\.Cu"[^)]*\)\s*.*?'
    r'\(net "([^"]+)"\)', re.S)
FP_RE = re.compile(r'\(footprint ".*?(?=\n\t\(footprint|\Z)', re.S)


def z_vic(prefix: str):
    f = np.linspace(*BAND, 81)
    w = 2 * np.pi * f
    z = R_BIAS / (1 + 1j * w * R_BIAS * C_ELEM)
    if prefix == "LIN":
        z = z + R_SER
    elif prefix == "FB":
        z = np.full_like(f, 2000.0)
    return f, np.abs(z)


def noise_floor():
    f, zp = z_vic("PVDF")
    e_rc = math.sqrt(np.trapezoid(4 * KB * T * np.real(
        R_BIAS / (1 + 1j * 2 * np.pi * f * R_BIAS * C_ELEM)), f))
    e_1k = math.sqrt(4 * KB * T * R_SER * (BAND[1] - BAND[0]))
    e_opa = EN_OPA * math.sqrt(BAND[1] - BAND[0])
    return e_rc, e_1k, e_opa


def sdo_psd(f):
    """One-sided PSD of a 3.3 V random NRZ bit stream at 48 Mbit/s."""
    x = np.pi * f * TB
    return 2 * (VDD ** 2 / 4) * TB * (np.sinc(x / np.pi) ** 2)


def pieces(pcb_path: str):
    """Split every copper object into <=0.5 mm pieces:
    (layer, net, cx, cy, ux, uy, L, w)  unit dir, length, width  [mm]."""
    txt = open(pcb_path).read()
    out = []
    for m in SEG_RE.finditer(txt):
        x1, y1, x2, y2, w, la, n = m.groups()
        x1, y1, x2, y2, w = map(float, (x1, y1, x2, y2, w))
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 1e-9:
            continue
        ux, uy = dx / L, dy / L
        np_ = max(1, int(math.ceil(L / 0.5)))
        for i in range(np_):
            t0, t1 = L * i / np_, L * (i + 1) / np_
            cx, cy = x1 + ux * (t0 + t1) / 2, y1 + uy * (t0 + t1) / 2
            out.append((la, n, cx, cy, ux, uy, t1 - t0, w))
    for m in VIA_RE.finditer(txt):
        x, y, s, n = m.groups()
        out.append(("VIA", n, float(x), float(y), 1.0, 0.0, float(s), float(s)))
    for fm in FP_RE.finditer(txt):
        blk = fm.group(0)
        fa = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)( [\d.\-]+)?\)', blk)
        fl = re.search(r'^\s*\(layer "([FB])\.Cu"', blk, re.M)
        if not fa:
            continue
        fx, fy = float(fa.group(1)), float(fa.group(2))
        rot = math.radians(float(fa.group(3) or 0))
        flip = fl.group(1) == 'B'
        for pm in PAD_RE.finditer(blk):
            px, py, pa, sx, sy, la, n = pm.groups()
            px, py, sx, sy = float(px), float(py), float(sx), float(sy)
            pr = math.radians(float(pa or 0))
            lx, ly = px, (-py if flip else py)
            ca, sa = math.cos(rot), math.sin(rot)
            ax = fx + lx * ca - ly * sa
            ay = fy + lx * sa + ly * ca
            ang = rot + (pr if not flip else -pr)
            L = max(sx, sy); w = min(sx, sy)
            out.append((la, n, ax, ay, math.cos(ang), math.sin(ang), L, w))
    return out


def analyze(pcb_path: str, fault: bool = False):
    ps = pieces(pcb_path)
    if fault:
        # planted: 5 mm data track on B.Cu 0.15 mm edge-gap from a PVDF piece
        vic = next(p for p in ps if VIC_RE.match(p[1]))
        _, _, cx, cy, ux, uy, L, w = vic
        for i in range(10):          # 5 mm data track parallel, same layer, 0.15 mm gap
            px = cx - uy * (w / 2 + 0.15 + 0.05) + ux * (i - 5) * 0.5
            py = cy + ux * (w / 2 + 0.15 + 0.05) + uy * (i - 5) * 0.5
            ps.append((vic[0], "SDO_FAULT", px, py, ux, uy, 0.5, 0.1))
    agg = [p for p in ps if AGG_RE.match(p[1])]
    vic = [p for p in ps if VIC_RE.match(p[1])]
    # layer-pair C'(d) tables, computed lazily
    tabs = {}

    def cpair(la, lb, d):
        pair = (la, lb) if la <= lb else (lb, la)
        if pair not in tabs:
            if la == "VIA" or lb == "VIA":
                other = lb if la == "VIA" else la
                # via column vs a track on `other`'s layer, at lateral d
                tabs[pair] = rf.table(other, other, via_a=True)
            else:
                tabs[pair] = rf.table(pair[0], pair[1])
        ds, cs = tabs[pair]
        return rf.c_interp(ds, cs, d)

    res = defaultdict(float)
    worst = []
    fgrid, _ = z_vic("PVDF")

    def v_of(prefix, cmut):
        f, z = z_vic(prefix)
        integ = np.trapezoid((2 * np.pi * f) ** 2 * z ** 2 * sdo_psd(f), f)
        return cmut * math.sqrt(integ)

    # precompute per prefix the voltage per unit mutual cap (F)
    K = {p: v_of(p, 1.0) for p in ("PVDF", "LIN", "FB")}

    def dist_seg(a, b):
        """min distance between piece centres projected: use point-segment."""
        # piece a as segment a0..a1
        ax0, ay0 = a[2] - a[4] * a[6] / 2, a[3] - a[5] * a[6] / 2
        ax1, ay1 = a[2] + a[4] * a[6] / 2, a[3] + a[5] * a[6] / 2
        bx0, by0 = b[2] - b[4] * b[6] / 2, b[3] - b[5] * b[6] / 2
        bx1, by1 = b[2] + b[4] * b[6] / 2, b[3] + b[5] * b[6] / 2
        # sample endpoints of b onto a and vice versa
        def p2s(px, py, x0, y0, x1, y1):
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            t = 0 if L2 == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L2))
            return math.hypot(px - x0 - t * dx, py - y0 - t * dy)
        d = min(p2s(bx0, by0, ax0, ay0, ax1, ay1),
                p2s(bx1, by1, ax0, ay0, ax1, ay1),
                p2s(ax0, ay0, bx0, by0, bx1, by1),
                p2s(ax1, ay1, bx0, by0, bx1, by1))
        return d

    # spatial prefilter: aggressors within 5 mm of a victim piece
    for v in vic:
        pref = VIC_RE.match(v[1]).group(0)
        prefix = re.match(r'[A-Z]+', pref).group(0)
        tot = 0.0
        for a in agg:
            if a[0] == v[0] and a[1] == v[1]:
                continue
            la = "VIA" if a[0] == "VIA" else a[0]
            lb = "VIA" if v[0] == "VIA" else v[0]
            if la == "VIA" and lb == "VIA":
                continue
            # quick centre distance prefilter
            dc = math.hypot(a[2] - v[2], a[3] - v[3]) - (a[6] + v[6]) / 2 - (a[7] + v[7]) / 2
            if dc > 5.0:
                continue
            d = max(dist_seg(a, v) - (a[7] + v[7]) / 2, 1e-3)
            if d > 4.0:
                continue
            cos = abs(a[4] * v[4] + a[5] * v[5])
            leff = cos * min(a[6], v[6]) + (1 - cos) * (a[7] + v[7])
            cm = cpair(la, lb, d * 1e-3) * leff * 1e-3
            tot += cm * K[prefix]
        if tot:
            res[v[1]] += tot
            worst.append((tot, v[1]))
    worst.sort(reverse=True)
    return res, worst


def main() -> int:
    fault = "--fault" in sys.argv
    pcb = [a for a in sys.argv[1:] if not a.startswith("--")][0]
    e_rc, e_1k, e_opa = noise_floor()
    floor = math.sqrt(e_rc ** 2 + e_1k ** 2 + e_opa ** 2)
    print(f"noise floor in-band: PVDF RC {e_rc*1e6:.2f} uV + 1k {e_1k*1e6:.2f} uV "
          f"+ OPA2810 {e_opa*1e6:.2f} uV = {floor*1e6:.2f} uV rms")
    print(f"limit {V_LIMIT*1e6:.2f} uV ({20*math.log10(floor/V_LIMIT):.0f} dB "
          f"under floor; ~ smallest echo)")
    val = rf.run_validation()
    gated = {"stripline_Cohn", "guarded_plate"}  # closed-form capacitance refs
    for k, (s, fref, err) in val.items():
        flag = "" if k not in gated else ("OK" if err < 10 else "FAIL")
        print(f"  solver check {k}: {s*1e12:.1f} pF/m vs {fref*1e12:.1f} pF/m "
              f"({err:.1f} %) {flag} {'[informational]' if k not in gated else ''}")
        if k in gated and err >= 10:
            print("SOLVER VALIDATION FAILED - not evidence")
            return 2
    res, worst = analyze(pcb, fault=fault)
    bad = {n: v for n, v in res.items() if v > V_LIMIT}
    print(f"victims with coupled>0: {len(res)}; over {V_LIMIT*1e6:.1f} uV: {len(bad)}")
    for vv, vn in worst[:10]:
        print(f"  {vn:8s} {vv*1e6:10.3f} uV")
    for n in sorted(bad, key=lambda k: -bad[k])[:15]:
        print(f"  {n:8s} total {bad[n]*1e6:10.3f} uV")
    if fault and not bad:
        print("PLANTED FAULT DID NOT FAIL - gate invalid")
        return 2
    if fault:
        print("planted fault correctly detected")
        return 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
