"""ctypes wrapper that compiles and calls engine.cpp."""
import ctypes, os, subprocess, tempfile
from pathlib import Path
import numpy as np

_SRC = Path(__file__).with_name("engine.cpp")
_SO = Path(tempfile.gettempdir()) / f"ols_engine_{int(_SRC.stat().st_mtime)}.so"
if not _SO.exists():
    tmp = _SO.with_suffix(f".{os.getpid()}")
    subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", str(_SRC), "-o", str(tmp)], check=True)
    os.replace(tmp, _SO)
_L = ctypes.CDLL(str(_SO))
_P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
_D, _I = ctypes.c_double, ctypes.c_int


def field(s, aps, k, alpha):
    """aps: list of (m,11) sub-point arrays. Returns complex P (na,n), distance (na,n)."""
    off = np.cumsum([0] + [len(a) for a in aps]).astype(np.int32)
    sub = np.ascontiguousarray(np.vstack(aps), float)
    n, s = len(s), np.ascontiguousarray(s, float)
    P, d = np.zeros((len(aps), n), np.complex64), np.zeros((len(aps), n), np.float32)
    _L.aperture_field(_I(n), _P(s), _I(len(aps)), _P(off), _P(sub), _D(k), _D(alpha), _P(P), _P(d))
    return P, d


def synth(amp, Pt, dt, Pr, dr_, k, r0, dr, ns, sigma):
    out = np.zeros((len(Pt), len(Pr), ns), np.complex64)
    amp = np.ascontiguousarray(amp, np.complex64)
    _L.synth(_I(len(amp)), _P(amp), _I(len(Pt)), _I(len(Pr)), _P(Pt), _P(dt), _P(Pr), _P(dr_), _D(k), _D(r0), _D(dr),
             _I(ns), _D(sigma), _P(out))
    return out


def das(pix, ct, cr, wt, wr, k, r0, dr, data):
    sh = pix.shape[:-1]
    pix = np.ascontiguousarray(pix.reshape(-1, 3), float)
    data = np.ascontiguousarray(data, np.complex64)
    ct, cr = np.ascontiguousarray(ct, float), np.ascontiguousarray(cr, float)
    wt, wr = np.ascontiguousarray(wt, np.float32), np.ascontiguousarray(wr, np.float32)
    out = np.zeros(len(pix), np.complex64)
    _L.das(_I(len(pix)), _P(pix), _I(len(ct)), _I(len(cr)), _P(ct), _P(cr), _P(wt), _P(wr), _D(k), _D(r0), _D(dr),
           _I(data.shape[2]), _P(data), _P(out))
    return out.reshape(sh)


def visible(s, o, Z, g, x0, y0, fish=None):
    s, o, Z = np.ascontiguousarray(s, float), np.asarray(o, float), np.ascontiguousarray(Z, np.float32)
    fc, fh, fa = fish if fish is not None else (np.zeros(3), np.array([1.0, 0]), np.zeros(3))
    v = np.zeros(len(s), np.uint8)
    _L.visible(_I(len(s)), _P(s), _P(o), _P(Z), _I(Z.shape[0]), _I(Z.shape[1]), _D(g), _D(x0), _D(y0),
               _P(np.asarray(fc, float)), _P(np.asarray(fh, float)), _P(np.asarray(fa, float)), _P(v))
    return v.astype(bool)


def gap(P, m):
    P = np.ascontiguousarray(P, np.float32); O = np.zeros_like(P); n = P.shape[-1]
    _L.gap(_I(P.size // n), _I(n), _I(m), _P(P), _P(O))
    return O
