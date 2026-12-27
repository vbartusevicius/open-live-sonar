#!/usr/bin/env python3
"""Quick-look metrics for a .flscap capture (stdlib only, SVG output).

Metrics: per-channel RMS noise, DFT spectrum (channel mean), ring-down
envelope (|mean across channels| vs time), inter-channel crosstalk (peak
normalized correlation), TX band separation (energy in the 4 FDM sub-bands),
echo SNR estimate (max/ median envelope).
Outputs: JSON summary + *.svg plots next to the capture.
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
from sonar.flscap import read_flscap  # noqa: E402

FDM_BANDS = ((400_000, 495_000), (500_000, 595_000), (600_000, 695_000), (700_000, 795_000))


def dft_mag(x: list[float], k: int) -> float:
    n = len(x)
    s = sum(x[i] * cmath.exp(-2j * math.pi * k * i / n) for i in range(n))
    return abs(s) / n


def goertzel(x: list[float], fs: float, f: float) -> float:
    n = len(x)
    k = f * n / fs
    w = 2.0 * math.pi * k / n
    cw = 2.0 * math.cos(w)
    s0 = s1 = 0.0
    for v in x:
        s0, s1 = v + cw * s0 - s1, s0
    return math.sqrt(s0 * s0 + s1 * s1 - cw * s0 * s1) * 2.0 / n


def band_energy(x: list[float], fs: float, f_lo: float, f_hi: float, probes: int = 6) -> float:
    return sum(goertzel(x, fs, f_lo + (f_hi - f_lo) * (i + 0.5) / probes) ** 2
               for i in range(probes))


def mean_trace(samples: list[list[int]]) -> list[float]:
    n_ch = len(samples[0])
    return [sum(row) / n_ch for row in samples]


def svg_plot(path: Path, series: list[tuple[str, list[float]]], title: str,
             w: int = 800, h: int = 300) -> None:
    colors = ["#0072b2", "#d55e00", "#009e73", "#cc79a7"]
    xmax = max(len(v) for _, v in series)
    ymax = max(max(v) for _, v in series) or 1.0
    ymin = min(min(v) for _, v in series)
    span = max(ymax - ymin, 1e-9)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">',
             f'<rect width="100%" height="100%" fill="white"/>',
             f'<text x="10" y="18" font-size="14">{title}</text>']
    for si, (name, vals) in enumerate(series):
        pts = " ".join(
            f"{30 + (w - 50) * i / max(1, len(vals) - 1):.1f},"
            f"{h - 30 - (h - 60) * (v - ymin) / span:.1f}"
            for i, v in enumerate(vals)
        )
        parts.append(f'<polyline fill="none" stroke="{colors[si % 4]}" '
                     f'stroke-width="1" points="{pts}"/>')
        parts.append(f'<text x="10" y="{34 + 14 * si}" font-size="12" '
                     f'fill="{colors[si % 4]}">{name}</text>')
    parts.append(f'<text x="10" y="{h - 8}" font-size="10">ymin={ymin:.1f} '
                 f'ymax={ymax:.1f} n={xmax}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts))


def analyze(cap_path: Path, out_dir: Path) -> dict:
    cap = read_flscap(cap_path)
    fs = float(cap.meta["fs_hz"])
    n_s, n_ch = cap.n_samples, cap.channels
    trace = mean_trace(cap.samples)

    # per-channel noise + dead/swapped detection
    rms, mean = [], []
    for ch in range(n_ch):
        col = [cap.samples[i][ch] for i in range(n_s)]
        mu = sum(col) / n_s
        rms.append(math.sqrt(sum((v - mu) ** 2 for v in col) / n_s))
        mean.append(mu)
    dead = [i for i, r in enumerate(rms) if r < 0.5]

    # ring-down envelope: |mean trace|
    env = [abs(v) for v in trace]
    pk = max(env)
    pk_i = env.index(pk)
    med = sorted(env)[n_s // 2] or 1e-9
    # ring-down time constant: samples to decay to 1/e of peak
    t_e = next((i for i in range(pk_i, n_s) if env[i] < pk / math.e), n_s - 1)

    # crosstalk: max |corr| between adjacent channels (first 400 samples)
    win = min(400, n_s)
    def corr(a: list[int], b: list[int]) -> float:
        ma = sum(a[:win]) / win
        mb = sum(b[:win]) / win
        num = sum((a[i] - ma) * (b[i] - mb) for i in range(win))
        da = math.sqrt(sum((v - ma) ** 2 for v in a[:win]))
        db = math.sqrt(sum((v - mb) ** 2 for v in b[:win]))
        return abs(num / (da * db)) if da * db else 0.0
    xt = 0.0
    for ch in range(n_ch - 1):
        a = [cap.samples[i][ch] for i in range(win)]
        b = [cap.samples[i][ch + 1] for i in range(win)]
        xt = max(xt, corr(a, b))

    # TX band separation on mean trace
    band_e = []
    for lo, hi in FDM_BANDS:
        band_e.append(band_energy(trace, fs, lo, hi))
    # spectrum for plot (64 bins over Nyquist)
    nb = 64
    spec = [goertzel(trace, fs, fs * (i + 0.5) / (2 * nb)) for i in range(nb)]

    svg_plot(out_dir / f"{cap_path.stem}_spectrum.svg",
             [("mean-ch spectrum", spec)], f"{cap_path.name} spectrum (fs={fs:.0f})")
    svg_plot(out_dir / f"{cap_path.stem}_envelope.svg",
             [("|mean trace|", env)], f"{cap_path.name} ring-down envelope")
    svg_plot(out_dir / f"{cap_path.stem}_noise.svg",
             [("per-ch RMS", rms)], f"{cap_path.name} channel noise")

    worst_ratio = 0.0
    for i in range(4):
        others = sum(band_e) - band_e[i]
        if band_e[i] > 0 and others > 0:
            worst_ratio = max(worst_ratio, 10 * math.log10(band_e[i] / max(others, 1e-18)))

    return {
        "capture": str(cap_path),
        "fs_hz": fs,
        "n_samples": n_s,
        "channels": n_ch,
        "dead_channels": dead,
        "rms_min": round(min(rms), 3),
        "rms_max": round(max(rms), 3),
        "mean_min": round(min(mean), 1),
        "mean_max": round(max(mean), 1),
        "ringdown": {"peak": round(pk, 2), "peak_idx": pk_i,
                     "tau_e_samples": t_e - pk_i, "median": round(med, 3)},
        "echo_snr_db": round(20 * math.log10(pk / med), 1) if med > 0 else None,
        "crosstalk_max_corr": round(xt, 3),
        "band_energy": [round(e, 1) for e in band_e],
        "band_separation_db": round(worst_ratio, 1),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("capture", type=Path)
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args()
    out_dir = args.out_dir or args.capture.parent
    print(json.dumps(analyze(args.capture, out_dir), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
