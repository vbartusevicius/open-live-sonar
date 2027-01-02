"""Does a switch and an audio converter lose the echo? One receiver: 427-472 kHz chirp, noise, 420 kHz on/off switch, 192 kHz converter.

python3 cheap_rx.py. Prints the signal over noise after pulse compression against a perfect receiver with the same preamp noise.
"""
import numpy as np
from scipy.signal import butter, sosfiltfilt, firwin, fftconvolve

FS, LO, T = 192e3 * 64, 420e3, 1e-3                       # fine time grid, switch rate, pulse length


def one(rng, lc, bits=16, band=57.6e3):
    n = int(FS * .02); t = np.arange(n) / FS; m = int(FS * T); f = lambda u: 427e3 * u + .5 * 45e3 / T * u * u
    w = np.hanning(m + 2)[1:-1] ** .5; u = np.arange(m) / FS; at = n // 2; s = np.zeros(n); s[at:at + m] = w * np.cos(2 * np.pi * f(u)); x = np.array([s, rng.normal(size=n) * 3.])
    if lc: x = sosfiltfilt(butter(1, np.array(lc) * 1e3, "band", fs=FS, output="sos"), x)                       # tuned ceramic and coil, two gentle stages
    ideal = np.exp(-2j * np.pi * f(u)) * w; a, b = (fftconvolve(q, ideal[::-1], "valid") for q in x); best = np.abs(a).max() ** 2 / np.mean(np.abs(b) ** 2)
    y = x * (np.sign(np.sin(2 * np.pi * LO * t + .3)) > 0)                                                        # one switch: half of the time open
    h = firwin(64 * 24 + 1, band, fs=FS); y = np.array([np.convolve(q, h, "same")[::64] for q in y])            # converter pass band: 57.6 kHz (TLV320ADC5140) or 87 kHz (PCM1865)
    if bits: full = 8 * y[1].std(); y = np.round(y / full * 2 ** (bits - 1)) / 2 ** (bits - 1) * full
    v = np.arange(int(192e3 * T)) / 192e3; k = np.exp(-2j * np.pi * (f(v) - LO * v)) * np.sin(np.pi * v / T) ; a, b = (fftconvolve(q, k[::-1], "valid") for q in y)
    return 10 * np.log10(np.abs(a).max() ** 2 / np.mean(np.abs(b) ** 2) / best)


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    for name, lc in (("no filter", None), ("tuned ceramic, 400-500 kHz", (400, 500)), ("same, 425-475 kHz", (425, 475))):
        print(f"{name}: {np.mean([one(rng, lc) for _ in range(20)]):.1f} dB against a perfect receiver")
    for name, lc in (("PCM1865, 400-500 kHz", (400, 500)), ("PCM1865, coil 5 % low", (380, 475)), ("PCM1865, coil 5 % high", (420, 525)), ("PCM1865, coil 10 % high", (440, 550))):
        print(f"{name}: {np.mean([one(rng, lc, band=87e3) for _ in range(20)]):.1f} dB against a perfect receiver")
