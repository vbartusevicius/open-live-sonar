"""ngspice check of one receiver of the 8-receiver board. Simulated only, nothing was measured.

python3 hardware/pipeline/rx8/rx_chain.py   (needs ngspice; about one minute)
Ceramic (200 pF) -> clamp -> OPA1679 x16 -> coil filter -> OPA1679 x3 -> switch at 409.6 kHz -> PCM1865 differential input.
"""
import pathlib
import subprocess
import tempfile

import numpy as np
from scipy.signal import butter, sosfiltfilt

LO = 24.576e6 / 60
V = dict(rs=220, rb=100e3, rf1=3300, rg1=220, cg1=10e-9, rt=2200, l=100e-6, rl=7, ql=28, c=1.2e-9, rf2=2000, rg2=1000, cg2=10e-9, rlp=1000, clp=680e-12, cac=100e-9, cel=200e-12)
ADC_NOISE = 24e-9    # V/sqrt(Hz) at the input with 32 dB of gain, from TI's 90 dB (4.2 Vrms full scale at 0 dB, 20 kHz)
WATER = 3e-9         # noise of the loaded ceramic itself (est.)
OPAMP = """.subckt opa o p n
Gm 0 x p n 1m
Rm x 0 316meg
Cm x 0 9.947p
Dh x h dd
Vh h 0 4.2
Dl l x dd
Vl l 0 0.8
.model dd D(IS=1e-12 N=0.05)
Ro x1 o 50
E1 x1 0 x 0 1
.ends"""


def netlist(source, tail, **change):
    v = {**V, **change}; half = .5 / LO * 1e9
    return f"""* one receiver
{source}
Cel e1 in0 {v['cel']}
Rs in0 in {v['rs']}
Rb in vb {v['rb']}
Vb vb 0 2.05
Vcc vcc 0 5
D1 in vcc dx
D2 0 in dx
.model dx D(IS=2n RS=1 N=1.8 CJO=1.5p TT=6n)
{OPAMP}
X1 o1 in f1 opa
Rf1 o1 f1 {v['rf1']}
Rg1 f1 g1 {v['rg1']}
Cg1 g1 0 {v['cg1']}
Rt o1 t {v['rt']}
Lt t lx {v['l']}
Rl lx vb {v['rl']}
Rq t vb {2 * np.pi * 450e3 * v['l'] * v['ql']}
Ct t 0 {v['c']}
X2 o2 t f2 opa
Rf2 o2 f2 {v['rf2']}
Rg2 f2 g2 {v['rg2']}
Cg2 g2 0 {v['cg2']}
Vlo lo 0 PULSE(0 3.3 0 2n 2n {half - 2:.3f}n {2 * half:.4f}n)
S1 o2 p lo 0 s1
S2 o2 m 0 lo s2
.model s1 SW(RON=10 ROFF=100meg VT=1.8 VH=0.05)
.model s2 SW(RON=10 ROFF=100meg VT=-1.5 VH=0.05)
Rp p p2 {v['rlp']}
Rm m m2 {v['rlp']}
Cp p2 0 {v['clp']}
Cm m2 0 {v['clp']}
Ca p2 ap {v['cac']}
Cb m2 am {v['cac']}
Ra ap va 10k
Rc am va 10k
Va va 0 1.65
{tail}
.end
"""


def run(deck, cols):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d); (p / "a.cir").write_text(deck)
        r = subprocess.run(["ngspice", "-b", "a.cir"], cwd=d, capture_output=True, text=True)
        assert (p / "out").exists(), r.stdout[-1500:] + r.stderr[-1500:]
        x = np.loadtxt(p / "out")
        return x[:, 0], x[:, 1:2 * cols:2]


def transient(source, t, skip, **change):
    return run(netlist(source, f""".options reltol=1e-4
.tran 20n {t} {skip} 20n
.control
run
linearize v(ap) v(am) v(o1) v(o2)
wrdata out v(ap) v(am) v(o1) v(o2)
.endc""", **change), 4)


def gain(f, a=1e-3, **change):
    """Amplitude at the converter for 1 V at the ceramic, at the shifted frequency."""
    t, x = transient(f"Vs e1 0 SIN(0 {a} {f})", 5e-4, 2e-4, **change); k = max(1, round(f / LO)); k += k % 2 == 0
    fb = min(abs(f - q * LO) for q in (1, 3, 5)); w = np.hanning(len(t)); d = (x[:, 0] - x[:, 1]); d = d - d.mean()
    return 2 * abs(np.sum(w * d * np.exp(-2j * np.pi * fb * t))) / w.sum() / a


def loss(**change):
    """Signal to noise lost against a perfect receiver that has only the preamplifier's and ceramic's noise; averaged over 427-472 kHz."""
    k = lambda r: 4 * 1.38e-23 * 290 * r
    en2 = 4.5e-9 ** 2 + k(V["rs"]) + k(V["rf1"] * V["rg1"] / (V["rf1"] + V["rg1"])) + WATER ** 2
    out = []
    for f, w in ((432e3, .5), (450e3, 1.), (467e3, .5)):
        b = f - LO; g = gain(f, **change); rest = [gain(x, **change) for x in (LO - b, 3 * LO - b, 3 * LO + b)]
        n = en2 * (g * g + sum(r * r for r in rest)) + (ADC_NOISE ** 2 + 2 * (5.5e-9 * 3 * 1.27) ** 2)
        out.append((w, g * g * en2 / n, g, rest[0]))
    o = np.array(out); return 10 * np.log10((o[:, 0] * o[:, 1]).sum() / o[:, 0].sum()), o[:, 2], o[:, 3]


def overload():
    """The sender's pulse couples 5 V into the ceramic for 1 ms: microseconds until the 15-65 kHz band is quiet (1 mV, then 0.1 mV)."""
    t, x = transient("Bs e1 0 V=time>50u && time<1050u ? 5*sin(6.2832*450k*time) : 0", 1.8e-3, 0)
    d = sosfiltfilt(butter(2, (15e3, 65e3), "band", fs=1 / (t[1] - t[0]), output="sos"), x[:, 0] - x[:, 1]); d = d[t < 1.7e-3]; t = t[t < 1.7e-3]
    return [(t[np.abs(d) > a].max() - 1.05e-3) * 1e6 for a in (1e-3, 1e-4)], x[:, 2].min(), x[:, 2].max()


def crosstalk(d, r=1.2e-3):
    """Echo leaking into the next receiver through two open coils d metres apart, side by side. r: effective radius of the 1210 coil (est.)."""
    z = 2 * np.pi * 450e3 * V["l"]; q = 1 / (z / V["rt"] + 1 / V["ql"]); return 20 * np.log10(r ** 3 / (2 * d ** 3) * q)


if __name__ == "__main__":
    l, g, im = loss(); print(f"nominal: loses {-l:.2f} dB; gain {g.round(1)}; mirror frequency gain {im.round(1)}", flush=True)
    for a in (1e-3, 10e-3, 20e-3, 30e-3): print(f"input {a * 1e3:.0f} mV peak: gain {gain(450e3, a):.1f}", flush=True)
    for dl in (.95, 1.05):
        for dc in (.95, 1.05): print(f"coil x{dl}, capacitor x{dc}: loses {-loss(l=V['l'] * dl, c=V['c'] * dc)[0]:.2f} dB", flush=True)
    (a, b), lo, hi = overload(); print(f"after a 5 V pulse: {a:.0f} us to 1 mV, {b:.0f} us to 0.1 mV; first amplifier {lo:.1f} to {hi:.1f} V")
    print(f"coil to coil, estimated: {crosstalk(3.8e-3):.0f} dB side by side, {crosstalk(7.1e-3):.0f} dB staggered as on the board")
