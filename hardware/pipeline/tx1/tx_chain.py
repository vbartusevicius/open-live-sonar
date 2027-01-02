"""Checks of the transmitter board tx1: sound power by calculation, battery cut-off in ngspice. Simulated only, nothing was measured.

python3 hardware/pipeline/tx1/tx_chain.py   (needs ngspice)
Two-sided 12 V switch stage -> 1 uF -> 10:50 turns -> 150 uH -> ceramic sender with its epoxy front (table from the finite element model) -> water.
"""
import pathlib
import subprocess
import tempfile

import numpy as np

NEED = 182.                         # dB re 1 uPa at 1 m that the fish simulations need (est.): noise 102 dB below the sent level, 80 dB heard
TURNS, RDRV, LLEAK, LMAG, LS = 5., 4.5 + 4.5, 1.5e-6, 44e-6, 150e-6   # two drivers in parallel each side: 8.5 ohm up, 1 ohm down -> 4.8 ohm a loop; 9 with cable and margin


# Eight split strips side by side, from sim/head/ceramic_fem.py: kHz, ohms (real, imaginary), share of the power that reaches the water
STRIPS = np.array([(320, 238, -39, .81), (332, 293, 26, .81), (344, 392, 87, .82), (356, 510, 106, .83), (368, 627, 124, .84), (380, 808, 128, .84), (392, 1027, 14, .84), (404, 1186, -186, .85), (416, 1296, -471, .84),
                   (428, 1228, -847, .83), (440, 966, -1087, .82), (452, 695, -1167, .81), (464, 457, -1151, .80), (476, 283, -1065, .79), (488, 180, -965, .77), (500, 120, -879, .75)]).T


AIR = np.array([(320, 208, 485), (332, 500, 1012), (344, 2475, 1391), (356, 2208, -1777), (368, 666, -1587), (380, 286, -1129), (392, 168, -858), (404, 124, -662), (416, 117, -503), (428, 136, -345), (440, 187, -150), (452, 371, 182), (464, 1440, 683),
                (476, 1540, -2064), (488, 274, -1451), (500, 103, -1092)]).T          # the same with almost no water in front


def sender(f, shift=1., share=1., air=False):
    """Electrical impedance, and watts into the water per ampere peak squared. shift: strips that ring higher or lower; share: weaker coupling to the water."""
    k = f / 1e3 / shift; far = 1 / (2j * np.pi * np.maximum(f, 1e3) * 360e-12); inside = (k > 320) & (k < 500); q = AIR if air else STRIPS; R, X = np.interp(k, q[0], q[1]), np.interp(k, q[0], q[2])
    Z = np.where(inside, R * share + 1j * X, far + 20); return Z, np.where(inside & (not air), .5 * R * share * np.interp(k, STRIPS[0], STRIPS[3]), 0.)


def pulse(change=1., **kw):
    """Drive a 1 ms, 386-430 kHz sweep through the whole chain. Returns loudness, peak volts at the sender, supply charge, evenness over the band."""
    fs, n = 40e6, 60000; t = np.arange(n) / fs; T = 1e-3; on = t < T; ph = 2 * np.pi * change * (386e3 * t + .5 * 44e3 / T * t * t); env = np.sin(np.pi * np.clip(t / T, 0, 1)) ** .5
    lead = np.arccos(np.clip(env, 0, 1)); s = lambda x: (np.sin(x) > 0).astype(float); drive = 12 * (s(ph + lead) - s(ph + np.pi - lead)) * on         # the two half-bridges slide against each other: that sets the strength
    f = np.fft.rfftfreq(n, 1 / fs); f[0] = 1.; w = 2j * np.pi * f; Z, P = sender(f, **kw); Zs = (Z + w * LS + 5) / TURNS ** 2; par = 1 / (1 / Zs + 1 / (w * LMAG)); tot = RDRV + 1 / (w * 1e-6) + w * LLEAK + par
    U = np.fft.rfft(drive); I1 = U / tot; I2 = I1 * par / Zs / TURNS; i1 = np.fft.irfft(I1, n); v = np.fft.irfft(I2 * Z, n); b = (f > 300e3) & (f < 500e3)
    E = 2 * (np.abs(I2[b]) ** 2 * 2 * P[b]).sum() / n / fs; draw = (drive * i1)[on].sum() / fs; top = lambda x: np.abs(x).max()
    band = (f > change * 390e3) & (f < change * 426e3); q = np.abs(I2[band]) ** 2 * P[band]; c = np.abs(U[band]) ** 2; r = q / c; W = E / (env ** 2)[on].mean() / T
    return 170.8 + 10 * np.log10(max(W, 1e-6)) + 21, W, top(v), top(i1), draw / 12, 10 * np.log10(r.max() / r.min())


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
    for name, c, kw in (("as calculated", 1., {}), ("strips 5 % lower, sweep not moved", 1., dict(shift=.95)), ("strips 5 % higher, sweep not moved", 1., dict(shift=1.05)), ("strips 10 % lower, sweep moved with them", .9, dict(shift=.9)), ("half the coupling to water", 1., dict(share=.5))):
        sl, W, v, i, q, r = pulse(c, **kw); print(f"{name}: {sl:.0f} dB, {W:.1f} W of sound, {sl - NEED:+.0f} dB over need; {v:.0f} V peak, {i:.1f} A from the drivers, uneven by {r:.1f} dB, 12 V sags {q / 470e-6:.2f} V, {q * 12 * 14.5 * 1e3:.0f} mW on average")
    q, v = pulse(air=True)[4], pulse(air=True)[2]; print(f"in air: {v:.0f} V peak, {q * 12 * 14.5 * 1e3:.0f} mW on average goes into parts and ceramic")
    for vr in (2.44, 2.495, 2.55): off, on, n = cutoff(vr); print(f"reference {vr} V: off at {off:.1f} V, on again at {on:.1f} V, switched off {n} time(s)")
