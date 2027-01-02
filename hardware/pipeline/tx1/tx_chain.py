"""Checks of the transmitter board tx1: sound power by calculation, battery cut-off in ngspice. Simulated only, nothing was measured.

python3 hardware/pipeline/tx1/tx_chain.py   (needs ngspice)
Two-sided 12 V switch stage -> 1 uF -> 10:30 turns -> 33 uH -> ceramic sender (one-dimensional Mason model) -> epoxy front layer -> water.
"""
import pathlib
import subprocess
import tempfile

import numpy as np

AREA, KERF = 30e-3 * 23e-3, .9      # curved sender of eight strips, 3 x 2.3 cm; the share that is ceramic
NEED = 182.                         # dB re 1 uPa at 1 m that the fish simulations need (est.): noise 102 dB below the sent level, 80 dB heard
TURNS, RDRV, LLEAK, LMAG, LS = 3., 4.5 + 4.5, 1.5e-6, 44e-6, 33e-6   # two drivers in parallel each side: 8.5 ohm up, 1 ohm down -> 4.8 ohm a loop; 9 with cable and margin


def sender(f, epoxy=1.45e-3, half=495e3, kt=.49, ze=3.1e6, water=1.48e6):
    """Electrical impedance and radiated share. half: half-wave frequency; the stock plate's 440 kHz is its electrical resonance, about 11 % lower."""
    w, A, t = 2 * np.pi * f, AREA * KERF, 5e-3; v = 2 * t * half; Zc = 7600 * v * A; C0 = 650 * 8.854e-12 * A / t; Zw = water * A
    k = w / v * (1 - .5j / 60); ke = w / 2550 * (1 - .5j / 25); T = np.tan(ke * epoxy); Z1 = ze * A; ZF = Z1 * (Zw + 1j * Z1 * T) / (Z1 + 1j * Zw * T)
    a, b = -1j * Zc / np.tan(k * t), -1j * Zc / np.sin(k * t); g = np.sqrt(kt ** 2 * v * Zc / (C0 * t)) / (1j * w); ZB = 400 * A
    D = (a + ZB) * (a + ZF) - b * b; v1, v2 = -g * (a + ZF - b) / D, -g * (a + ZB - b) / D
    Z = g * (v1 + v2) + 1 / (1j * w * C0); return Z, .5 * abs(v2) ** 2 * ZF.real          # watts into the water per ampere peak


def pulse(change=1., **kw):
    """Drive a 1 ms, 427-472 kHz sweep through the whole chain. Returns loudness, peak volts at the sender, supply charge, evenness over the band."""
    fs, n = 40e6, 60000; t = np.arange(n) / fs; T = 1e-3; on = t < T; ph = 2 * np.pi * change * (427e3 * t + .5 * 45e3 / T * t * t); env = np.sin(np.pi * np.clip(t / T, 0, 1)) ** .5
    lead = np.arccos(np.clip(env, 0, 1)); s = lambda x: (np.sin(x) > 0).astype(float); drive = 12 * (s(ph + lead) - s(ph + np.pi - lead)) * on         # the two half-bridges slide against each other: that sets the strength
    f = np.fft.rfftfreq(n, 1 / fs); f[0] = 1.; w = 2j * np.pi * f; Z, P = sender(f, **kw); Zs = (Z + w * LS + 5) / TURNS ** 2; par = 1 / (1 / Zs + 1 / (w * LMAG)); tot = RDRV + 1 / (w * 1e-6) + w * LLEAK + par
    U = np.fft.rfft(drive); I1 = U / tot; I2 = I1 * par / Zs / TURNS; i1 = np.fft.irfft(I1, n); v = np.fft.irfft(I2 * Z, n); b = (f > 300e3) & (f < 600e3) & (np.abs(P) < 1e6)
    E = 2 * (np.abs(I2[b]) ** 2 * 2 * P[b]).sum() / n / fs; draw = (drive * i1)[on].sum() / fs; top = lambda x: np.abs(x).max()
    band = (f > change * 432e3) & (f < change * 467e3); q = np.abs(I2[band]) ** 2 * P[band]; c = np.abs(U[band]) ** 2; r = q / c; W = E / (env ** 2)[on].mean() / T
    return 170.8 + 10 * np.log10(W) + 21, W, top(v), top(i1), draw / 12, 10 * np.log10(r.max() / r.min())


DECK = """* battery cut-off: TL431 as comparator, P-channel switch
Vb bat 0 PWL(0 20.5 20m 20.5 120m 13 140m 13 240m 20.5)
Rl bat a 0.15
Ra a ref 100k
Rb ref 0 18k
Rh sw ref 1meg
Cr ref 0 100n
Bk k 0 I=V(ref)>{vref} ? min((V(ref)-{vref})*3, max(0,(V(k)-1.9))*0.1) : 300u*exp((V(ref)-{vref})/0.08)
Rg a g 1.5k
Rk g k 1.5k
M1 sw g a a pm W=1 L=1
.model pm PMOS(VTO=-1.0 KP=12 LAMBDA=0.01)
Cs sw 0 120u
Rled sw 0 3.3k
Bl sw 0 I=V(sw)>5 ? 11/V(sw) : 0
.tran 20u 240m 0 20u
.control
run
wrdata out v(a) v(sw)
.endc
.end
"""


def cutoff(vref):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d); (p / "a.cir").write_text(DECK.replace("{vref}", str(vref))); r = subprocess.run(["ngspice", "-b", "a.cir"], cwd=d, capture_output=True, text=True); assert (p / "out").exists(), r.stdout[-1500:]
        x = np.loadtxt(p / "out"); t, a, s = x[:, 0], x[:, 1], x[:, 3]; bat = np.interp(t, (0, .02, .12, .14, .24), (20.5, 20.5, 13, 13, 20.5)); on = s > .9 * a; i = np.flatnonzero(on[:-1] & ~on[1:]); j = np.flatnonzero(~on[:-1] & on[1:]); j = j[t[j] > .13]
        return bat[i[0]], bat[j[-1]], len(i)


if __name__ == "__main__":
    for name, kw in (("epoxy front 1.45 mm", {}), ("no front layer", dict(epoxy=0.)), ("front 0.3 mm too thick", dict(epoxy=1.75e-3)), ("weak ceramic", dict(kt=.4)), ("strips 15 % lower, sweep follows", dict(half=421e3, change=.85, epoxy=1.7e-3)), ("strips 15 % lower, sweep not moved", dict(half=421e3))):
        sl, W, v, i, q, r = pulse(**kw); print(f"{name}: {sl:.0f} dB, {W:.1f} W of sound, {sl - NEED:+.0f} dB over need; {v:.0f} V peak, {i:.1f} A from the drivers, uneven by {r:.1f} dB, 12 V sags {q / 470e-6:.2f} V, {q * 12 * 14.5 * 1e3:.0f} mW on average")
    q, v = pulse(water=400.)[4], pulse(water=400.)[2]; print(f"in air: {v:.0f} V peak, {q * 12 * 14.5 * 1e3:.0f} mW on average goes into parts and ceramic")
    for vr in (2.44, 2.495, 2.55): off, on, n = cutoff(vr); print(f"reference {vr} V: off at {off:.1f} V, on again at {on:.1f} V, switched off {n} time(s)")
