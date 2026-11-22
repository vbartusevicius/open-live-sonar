#!/usr/bin/env python3
"""First-order array, range and data budgets for the live-sonar head.

Every number quoted in docs/acoustics.md is produced by this script; change the inputs here, re-run, and update the
doc from the output. Pure standard library (Python >= 3.9). These are textbook far-field approximations for an
unshaded uniform line array; they size the design, they do not replace a beam-pattern simulation or tank data.

    python3 tools/acoustics/array_budget.py
"""

import math

C_FRESH = 1480.0  # m/s, ~15 °C fresh water; the firmware must use a temperature-derived value
UNIFORM_3DB = 0.886  # -3 dB beamwidth constant of an unshaded line aperture (rad * L / lambda)
HANN_3DB = 1.44  # same for a Hann-tapered aperture (lower sidelobes, wider main lobe)


def wavelength(f_hz: float, c: float = C_FRESH) -> float:
    return c / f_hz


def max_pitch(lam: float, steer_deg: float) -> float:
    """Largest element pitch with no grating lobe in real space when steering to +-steer_deg."""
    return lam / (1.0 + math.sin(math.radians(steer_deg)))


def beamwidth_deg(lam: float, aperture: float, k: float = UNIFORM_3DB) -> float:
    return math.degrees(k * lam / aperture)


def cross_range(lam: float, aperture: float, r: float, k: float = UNIFORM_3DB) -> float:
    return k * lam / aperture * r


def fraunhofer(lam: float, aperture: float) -> float:
    return aperture**2 / lam


def max_ping_rate(range_m: float, c: float = C_FRESH) -> float:
    return c / (2.0 * range_m)


def francois_garrison(f_khz: float, t: float = 15.0, s: float = 0.0, depth: float = 5.0, ph: float = 8.0) -> float:
    """Absorption in dB/km (Francois & Garrison 1982). s = 0 gives the fresh-water (pure water) term only."""
    c = 1412.0 + 3.21 * t + 1.19 * s + 0.0167 * depth
    f2_ = f_khz**2
    boric = 0.0
    mgso4 = 0.0
    if s > 0:
        a1 = 8.86 / c * 10 ** (0.78 * ph - 5)
        f1 = 2.8 * math.sqrt(s / 35.0) * 10 ** (4 - 1245 / (273 + t))
        boric = a1 * f1 * f2_ / (f1**2 + f2_)
        a2 = 21.44 * s / c * (1 + 0.025 * t)
        p2 = 1 - 1.37e-4 * depth + 6.2e-9 * depth**2
        f2 = 8.17 * 10 ** (8 - 1990 / (273 + t)) / (1 + 0.0018 * (s - 35))
        mgso4 = a2 * p2 * f2 * f2_ / (f2**2 + f2_)
    p3 = 1 - 3.83e-5 * depth + 4.9e-10 * depth**2
    if t <= 20:
        a3 = 4.937e-4 - 2.59e-5 * t + 9.11e-7 * t**2 - 1.50e-8 * t**3
    else:
        a3 = 3.964e-4 - 1.146e-5 * t + 1.45e-7 * t**2 - 6.5e-10 * t**3
    return boric + mgso4 + a3 * p3 * f2_


def two_way_loss_db(r: float, alpha_db_per_m: float) -> float:
    """Two-way spherical spreading + absorption, re 1 m."""
    return 40.0 * math.log10(r) + 2.0 * alpha_db_per_m * r


def table(title: str, header: list, rows: list) -> None:
    print(f"\n## {title}\n")
    print("| " + " | ".join(header) + " |")
    print("|" + "|".join(" ---: " for _ in header) + "|")
    for row in rows:
        print("| " + " | ".join(row) + " |")


def main() -> None:
    freqs_khz = [265, 455, 550, 800, 1000, 1100]
    steer = 67.5  # 135° sector, the LiveScope / ActiveTarget class
    aperture = 0.100  # m, a hand-holdable head (LVS34 housing is 162 mm long)

    rows = []
    for f in freqs_khz:
        lam = wavelength(f * 1e3)
        pitch = max_pitch(lam, steer)
        n = math.ceil(aperture / pitch)
        rows.append([
            f"{f}", f"{lam * 1e3:.2f}", f"{pitch * 1e3:.2f}", f"{n}",
            f"{beamwidth_deg(lam, aperture):.2f}", f"{beamwidth_deg(lam, aperture, HANN_3DB):.2f}",
            f"{cross_range(lam, aperture, 30.0) * 100:.0f}", f"{fraunhofer(lam, aperture):.1f}",
        ])
    table(
        f"Line array, {aperture * 1e3:.0f} mm aperture, steering ±{steer}° (no grating lobes)",
        ["f kHz", "λ mm", "max pitch mm", "elements", "θ-3dB uniform °", "θ-3dB Hann °",
         "cross-range @30 m cm", "far field L²/λ m"],
        rows,
    )

    rows = []
    for n in (16, 32, 64, 96, 128):
        for f in (550, 1000):
            lam = wavelength(f * 1e3)
            pitch = max_pitch(lam, steer)
            ap = n * pitch
            rows.append([
                f"{n}", f"{f}", f"{ap * 1e3:.0f}", f"{beamwidth_deg(lam, ap):.2f}",
                f"{cross_range(lam, ap, 30.0) * 100:.0f}",
            ])
    table("Channel count vs resolution (λ/1.92 pitch, ±67.5°)",
          ["elements", "f kHz", "aperture mm", "θ-3dB uniform °", "cross-range @30 m cm"], rows)

    # Reverse-engineer the aperture implied by published "target separation at 100 ft" (treated as the -3 dB width).
    rows = []
    for name, f_khz, sep_m, housing in (
        ("Garmin LVS34 (LiveScope Plus)", 1100, 0.356, 162),
        ("Garmin LVS34 (LiveScope Plus) @ low end", 530, 0.356, 162),
        ("Garmin LVS62 (LiveScope XR)", 550, 0.559, 208),
        ("Garmin LVS62 (LiveScope XR) @ low end", 265, 0.559, 208),
    ):
        lam = wavelength(f_khz * 1e3)
        ap = UNIFORM_3DB * lam / (sep_m / 30.48)
        n = math.ceil(ap / max_pitch(lam, steer))
        rows.append([name, f"{f_khz}", f"{sep_m * 100:.1f}", f"{ap * 1e3:.0f}", f"{housing}", f"{n}"])
    table("Aperture implied by published target separation @ 100 ft (estimate, not a teardown)",
          ["product", "f kHz", "sep cm", "implied aperture mm", "housing length mm", "elements @ λ/1.92"], rows)

    rows = []
    for elev in (20.0, 10.0):
        for f in (550, 1000):
            lam = wavelength(f * 1e3)
            h = UNIFORM_3DB * lam / math.radians(elev)
            rows.append([f"{elev:.0f}", f"{f}", f"{h * 1e3:.1f}"])
    table("Element height for the elevation (fan thickness) beam", ["elevation ° (-3 dB)", "f kHz", "height mm"],
          rows)

    rows = [[f"{r}", f"{max_ping_rate(r):.1f}", f"{2 * r / C_FRESH * 1e3:.1f}"] for r in (10, 20, 30, 45, 60, 100, 150)]
    table("Range vs maximum ping rate (one ping in flight)", ["range m", "max pings/s", "listen window ms"], rows)

    rows = []
    for f in freqs_khz:
        fresh = francois_garrison(f, t=15, s=0) / 1000
        cold = francois_garrison(f, t=4, s=0) / 1000
        brackish = francois_garrison(f, t=10, s=7) / 1000  # Baltic surface water is roughly 6-8 PSU
        sea = francois_garrison(f, t=15, s=35) / 1000
        rows.append([
            f"{f}", f"{fresh:.3f}", f"{cold:.3f}", f"{brackish:.3f}", f"{sea:.3f}",
            f"{two_way_loss_db(30, fresh):.0f}", f"{two_way_loss_db(60, fresh):.0f}",
            f"{two_way_loss_db(150, fresh):.0f}", f"{two_way_loss_db(60, sea):.0f}",
        ])
    table("Absorption (Francois-Garrison) and two-way loss re 1 m",
          ["f kHz", "α fresh 15 °C dB/m", "α fresh 4 °C dB/m", "α Baltic 7 PSU 10 °C dB/m", "α sea 35 PSU dB/m",
           "2-way 30 m fresh dB", "2-way 60 m fresh dB", "2-way 150 m fresh dB", "2-way 60 m sea dB"], rows)

    # Data path for the reference design: 128 channels, 1 MHz band, 30 m, 25 pings/s.
    n_ch, fs_adc, bits, range_m, beams, bins = 128, 5e6, 14, 30.0, 256, 2048
    pings = max_ping_rate(range_m)
    raw = n_ch * fs_adc * bits
    bb_rate = 2 * 1.5 * 400e3 / 2  # complex samples/s after DDC for a 400 kHz band (1.5x oversampled)
    bb = n_ch * bb_rate * 2 * 16
    per_ping_bb = n_ch * bins * 2 * 2  # bytes, 16-bit I + Q at the image range resolution
    das = beams * bins * n_ch * pings
    img = beams * bins * pings * 8
    table("Data path: 128 ch, 5 MSPS ADC, 30 m, 256 beams x 2048 range bins",
          ["stage", "rate"],
          [
              ["ADC raw (all channels)", f"{raw / 1e9:.1f} Gbit/s"],
              ["after DDC to complex baseband (400 kHz band)", f"{bb / 1e9:.2f} Gbit/s"],
              ["after range decimation to image bins", f"{per_ping_bb * pings * 8 / 1e6:.0f} Mbit/s"],
              ["delay-and-sum beamforming load", f"{das / 1e9:.2f} G complex MAC/s"],
              ["8-bit beamformed image to display", f"{img / 1e6:.0f} Mbit/s (uncompressed)"],
              ["max ping rate at 30 m", f"{pings:.1f} /s"],
          ])

    print("\n# Float head (castable)")
    castable()
    castable_ceiling()

    print("\n# Wading / stake head (horizontal look)")
    horizontal_look()

    print("\n# Stake head modular scaling (32 → 128)")
    modular_scaling()

    print("\n# Receive materials (PVDF on PCB, FR4 matching)")
    receive_materials()

    print("\n# Frequency choice (stake head)")
    frequency_choice()

    print("\n# Transmit element")
    transmit_element()


def piston_beamwidth_deg(lam: float, diameter: float) -> float:
    """-3 dB two-sided beamwidth of a circular piston (one-way)."""
    return math.degrees(1.02 * lam / diameter)


def castable() -> None:
    """Float head (ADR-0009): small array in a castable puck, narrow sector, I/Q baseband at ADC rates <= 32 kSPS."""
    sector = 30.0  # ±30° down-looking fan; ~±10° of it is reserved for roll stabilisation
    rows = []
    for f in (455, 500, 800):
        lam = wavelength(f * 1e3)
        pitch = max_pitch(lam, sector)
        for n in (8, 16, 24, 32):
            ap = n * pitch
            th = beamwidth_deg(lam, ap)
            rows.append([
                f"{f}", f"{n}", f"{pitch * 1e3:.2f}", f"{ap * 1e3:.0f}", f"{th:.2f}",
                f"{cross_range(lam, ap, 5.0) * 100:.0f}", f"{cross_range(lam, ap, 10.0) * 100:.0f}",
                f"{2 * sector / th:.0f}",
            ])
    table(f"Float array, ±{sector:.0f}° sector", ["f kHz", "elements", "pitch mm", "aperture mm", "θ-3dB °",
                                                 "cross-range @5 m cm", "cross-range @10 m cm",
                                                 "resolvable beams"], rows)

    rows = []
    for depth in (5, 10, 20):
        swath = 2 * depth * math.tan(math.radians(sector - 10))
        rows.append([f"{depth}", f"{swath:.1f}"])
    table("Bottom swath across the drag direction (±20° displayed after stabilisation)", ["depth m", "swath m"], rows)

    rows = []
    for f, d_mm in ((100, 60), (200, 25), (200, 30), (240, 25), (500, 32)):
        lam = wavelength(f * 1e3)
        a4 = francois_garrison(f, t=4, s=0) / 1000
        rows.append([
            f"{f}", f"{d_mm}", f"{piston_beamwidth_deg(lam, d_mm / 1e3):.0f}", f"{a4:.3f}",
            f"{two_way_loss_db(50, a4):.0f}", f"{two_way_loss_db(100, a4):.0f}",
        ])
    table("Deep (vendace, under ice) single-beam channel, fresh 4 °C",
          ["f kHz", "disc Ø mm", "beam -3 dB °", "α dB/m", "2-way 50 m dB", "2-way 100 m dB"], rows)

    # I/Q baseband per element: 2 × ADC channel per element, 16-bit after digital TVG.
    rows = []
    fs, bytes_per_value = 32e3, 2
    for n in (16, 32):
        for range_m, fps in ((10, 20), (20, 15), (30, 10)):
            samples = 2 * range_m / C_FRESH * fs
            mbps = n * 2 * bytes_per_value * samples * fps * 8 / 1e6
            rows.append([f"{n}", f"{range_m}", f"{fps}", f"{samples:.0f}", f"{mbps:.1f}"])
    table("Raw I/Q stream puck → phone (32 kSPS complex, 16-bit I and Q, no compression)",
          ["elements", "range m", "pings/s", "samples/ping", "Mbit/s"], rows)
    print("\nComplex bandwidth with the ADS131M08 sinc3 filter at 32 kSPS ≈ 2 × 0.262 × 32 kHz ≈ "
          f"{2 * 0.262 * 32:.1f} kHz → range resolution ≈ {C_FRESH / (2 * 2 * 0.262 * 32e3) * 100:.1f} cm")

    # Power (est.): per-part typical values from datasheets / module measurements; refine on the bench.
    loads = {
        "16 × LNA + mixer + filter (≈ 1.5 mA @ 3.3 V each)": 16 * 1.5e-3 * 3.3,
        "4 × ADS131M08 (6 mW each)": 4 * 6e-3,
        "iCE40UP5K (TX timing, LO, ADC aggregation)": 0.02,
        "TX: 100 Vpp burst, 20 cycles, 15 pings/s incl. boost losses": 0.10,
        "ESP32-S3, Wi-Fi AP streaming ~5 Mbit/s (average)": 0.45,
        "IMU + magnetometer + temperature": 0.01,
        "Deep channel (when active)": 0.05,
        "Regulator losses (~12 %)": 0.0,
    }
    total = sum(loads.values())
    loads["Regulator losses (~12 %)"] = 0.12 * total
    total *= 1.12
    rows = [[k, f"{v * 1000:.0f}"] for k, v in loads.items()] + [["**total (16 ch)**", f"**{total * 1000:.0f}**"]]
    table("Float power budget (est.)", ["load", "mW"], rows)

    rows = []
    for name, wh, grams in (("LiPo 1S 2000 mAh", 7.4, 38), ("Li-ion 18650 3500 mAh", 12.6, 47),
                            ("LiPo 1S 3000 mAh", 11.1, 55)):
        rows.append([name, f"{wh}", f"{grams}", f"{wh / total:.1f}", f"{wh / (total * 1.6):.1f}"])
    table("Battery runtime (80 % usable not applied; cold reduces capacity further)",
          ["cell", "Wh", "mass g", "h @ estimate", "h @ estimate × 1.6 (margin)"], rows)


def castable_ceiling() -> None:
    """What a castable can and cannot reach: aperture fixed by the puck, power fixed by the battery (est.)."""
    per_ch_lowrate = 1.5e-3 * 3.3 + 2 * 6e-3 / 8  # W: LNA+mixer+filter, ADS131M08 share (I and Q = 2 of 8 inputs)
    fixed = 0.45 + 0.02 + 0.10 + 0.01  # W: ESP32-S3 Wi-Fi, iCE40, TX, IMU
    onboard_bf = 0.6  # W: ECP5-class FPGA beamforming when raw I/Q no longer fits the Wi-Fi link (est.)
    wifi_budget_mbps = 8.0  # reliable throughput assumed from a float at 50 m (to be measured, R-RF-1)
    wh_per_g = 0.25  # small Li-ion incl. protection (18650: 12.6 Wh / 47 g = 0.27)
    base_mass, tile_mass, hours, margin = 93.0, 8.0, 3.0, 1.6  # g puck without battery, g per extra 16-ch tile

    rows = []
    for label, f_khz, n, ap_note in (
        ("Float v1", 500, 16, ""), ("Float 32", 500, 32, ""), ("Float 32 @ 900 kHz", 900, 32, ""),
        ("Float 64 @ 900 kHz", 900, 64, ""), ("Float 90 @ 1 MHz", 1000, 90, ""),
    ):
        lam = wavelength(f_khz * 1e3)
        ap = n * max_pitch(lam, 30.0)
        th = beamwidth_deg(lam, ap)
        raw = n * 2 * 2 * (2 * 20 / C_FRESH * 32e3) * 15 * 8 / 1e6
        bf = raw > wifi_budget_mbps
        power = (n * per_ch_lowrate + fixed + (onboard_bf if bf else 0.0)) * 1.12
        battery_g = power * hours * margin / wh_per_g
        mass = base_mass + (n // 16 - 1) * tile_mass + battery_g
        a = francois_garrison(f_khz, t=4) / 1000
        rows.append([
            label, f"{n}", f"{ap * 1e3:.0f}", f"{th:.1f}", f"{cross_range(lam, ap, 10.0) * 100:.0f}",
            f"{two_way_loss_db(30, a):.0f}", f"{raw:.0f}", "puck" if bf else "phone", f"{power:.2f}",
            f"{battery_g:.0f}", f"{mass:.0f}",
        ])
    # LiveScope-class in a puck: direct sampling, medical AFE ~25 mW/ch, SoC/FPGA ~5 W, 128 ch at 1 MHz, ±67.5°.
    lam = wavelength(1.0e6)
    ap = 128 * max_pitch(lam, 67.5)
    power = (128 * 0.025 + 5.0 + 0.45 + 0.3) * 1.12
    battery_g = power * hours * margin / wh_per_g
    a = francois_garrison(1000, t=4) / 1000
    rows.append([
        "LiveScope-class puck", "128", f"{ap * 1e3:.0f}", f"{beamwidth_deg(lam, ap):.2f}",
        f"{cross_range(lam, ap, 10.0) * 100:.0f}", f"{two_way_loss_db(30, a):.0f}", "> 100", "puck",
        f"{power:.1f}", f"{battery_g:.0f}", f"≈ {250 + battery_g:.0f}",
    ])
    table("Castable ceiling (±30° sector unless noted; 3 h × 1.6 margin battery; est.)",
          ["config", "elements", "aperture mm", "θ-3dB °", "cross-range @10 m cm", "2-way 30 m 4 °C dB",
           "raw I/Q Mbit/s @20 m 15 fps", "beamforming", "power W", "battery g", "puck mass g"], rows)


def horizontal_look() -> None:
    """Wading / stake head looking across a shallow river (Perspective-style fan, ADR pending).

    Geometric model: head at mid-depth, beam level; the clear-view range is where the vertical beam edge reaches
    the surface or the bottom: (depth / 2) / tan(θ_v / 2). With LiveScope's 20° beam this gives 2.8 × depth,
    matching the anglers' "clear view ≈ 2.5–3 × depth" rule. It is an upper bound: waves, bottom slope, boulders,
    levelling error and elevation sidelobes reduce it.
    """
    rows = []
    for depth in (1.0, 1.5, 2.0, 3.0, 4.0):
        cells = [f"{depth:.1f}"]
        for th_v in (20.0, 10.0, 5.0, 3.0, 2.0):
            cells.append(f"{(depth / 2) / math.tan(math.radians(th_v / 2)):.0f}")
        rows.append(cells)
    table("Clear horizontal range (m) vs depth and vertical beam (head at mid-depth, level)",
          ["depth m", "20° (LiveScope)", "10°", "5°", "3°", "2°"], rows)

    rows = []
    for th_v in (20.0, 10.0, 5.0, 3.0, 2.0):
        cells = [f"{th_v:.0f}"]
        for f in (500, 800, 1000):
            cells.append(f"{UNIFORM_3DB * wavelength(f * 1e3) / math.radians(th_v) * 1e3:.0f}")
        cells.append(f"{2 * 10 * math.tan(math.radians(th_v / 2)) * 100:.0f}")
        rows.append(cells)
    table("Element height for the vertical beam, and slab thickness it sees at 10 m",
          ["vertical beam °", "height @500 kHz mm", "height @800 kHz mm", "height @1 MHz mm", "slab @10 m cm"], rows)

    rows = []
    for n in (16, 32, 64, 128):
        for f in (500, 800):
            lam = wavelength(f * 1e3)
            ap = n * max_pitch(lam, 67.5)
            rows.append([f"{n}", f"{f}", f"{ap * 1e3:.0f}", f"{beamwidth_deg(lam, ap):.1f}",
                         f"{cross_range(lam, ap, 10.0) * 100:.0f}", f"{cross_range(lam, ap, 20.0) * 100:.0f}"])
    table("135° fan (±67.5°): channels vs sharpness", ["elements", "f kHz", "array length mm", "θ-3dB °",
                                                       "separation @10 m cm", "separation @20 m cm"], rows)


def modular_scaling() -> None:
    """Stake head 32 → 128 channels at ~500 kHz: 90° vs 135° sector, and what scales with N (ADR-0016, est.)."""
    f = 500e3
    lam = wavelength(f)
    rows = []
    for sector in (45.0, 67.5):
        pitch = max_pitch(lam, sector)
        for n in (32, 64, 96, 128):
            ap = n * pitch
            th = beamwidth_deg(lam, ap)
            edge = th / math.cos(math.radians(sector))
            rows.append([f"±{sector:g}° ({2 * sector:g}°)", f"{n}", f"{pitch * 1e3:.2f}", f"{ap * 1e3:.0f}",
                         f"{th:.2f}", f"{edge:.2f}", f"{cross_range(lam, ap, 20.0) * 100:.0f}"])
    table("90° vs 135° at 500 kHz: broadside and edge-of-sector sharpness",
          ["sector", "elements", "pitch mm", "array mm", "θ broadside °", "θ at sector edge °",
           "separation @20 m cm (broadside)"], rows)

    per_ch = 1.5e-3 * 3.3 + 2 * 6e-3 / 8  # W per channel: LNA/mixer/filter + ADS131M08 share (I + Q)
    head_fixed = 0.5 + 0.5 + 0.2 + 0.05  # W: ECP5-25 module, one GbE PHY, TX, IMU/temperature (est.)
    fs, range_m, fps, oversample = 32e3, 40.0, 15, 1.5
    bins = 2 * range_m / C_FRESH * fs * 2  # range bins at 2× the ≈ 4.4 cm resolution
    rows = []
    for n in (32, 64, 96, 128):
        ap = n * max_pitch(lam, 45.0)
        beams = math.ceil(oversample * 90.0 / beamwidth_deg(lam, ap))
        mac = beams * bins * n * fps
        nfft = 1 << math.ceil(math.log2(2 * n))  # zero-padded spatial FFT, ~2× beam oversampling
        fft_mac = bins * fps * (n + nfft / 2 * math.log2(nfft))  # Fresnel focusing weights + radix-2 FFT
        raw_mbps = n * 2 * 2 * fs * 8 / 1e6
        beam_mbps = beams * bins * fps * 8 / 1e6
        head_w = (n * per_ch + head_fixed) * 1.12
        rows.append([f"{n}", f"{n // 4}", f"{raw_mbps:.0f}", f"{raw_mbps / 8 * 3600 / 1000:.0f}", f"{beams}",
                     f"{mac / 1e9:.2f}", f"{fft_mac / 1e6:.0f}", f"{beam_mbps:.0f}", f"{head_w:.1f}"])
    table("What scales with channel count (90°, 40 m range, 15 fps; est.)",
          ["elements", "ADS131M08 (I+Q)", "raw I/Q Mbit/s", "raw recording GB/h", "beams formed",
           "delay-and-sum G complex MAC/s", "Fresnel-FFT M complex MAC/s", "8-bit beam frames Mbit/s",
           "head power W"], rows)


def receive_materials() -> None:
    """PVDF-on-PCB receive elements and FR4 as a PZT matching layer (ADR-0019; datasheet values, est.)."""
    eps0, f = 8.854e-12, 500e3
    g33, eps_r = 0.330, 12.0  # PVDF, TE Connectivity DT-series datasheet (|g33| = 330e-3 V·m/N)
    w, h_row = 1.5e-3, 17e-3  # element width (1.73 mm pitch − kerf) and one row height
    rows = []
    for t_um in (28, 52, 110, 2 * 110):
        t = t_um * 1e-6
        m = g33 * t  # open-circuit voltage sensitivity below thickness resonance, V/Pa
        c = eps0 * eps_r * w * h_row / t
        z = 1 / (2 * math.pi * f * c)
        rows.append([f"{t_um}" + (" (2 layers)" if t_um == 220 else ""), f"{m * 1e6:.0f}",
                     f"{20 * math.log10(m * 1e-6):.0f}", f"{c * 1e12:.0f}", f"{3 * c * 1e12:.0f}", f"{z / 1e3:.1f}"])
    table("PVDF receive element on a PCB pad (1.5 × 17 mm per row; below resonance)",
          ["film µm", "sensitivity µV/Pa", "dB re 1 V/µPa", "C per row pF", "C 3 rows pF", "|Z| per row @500 kHz kΩ"],
          rows)

    rows = []
    z_pzt, z_water = 33.0, 1.5
    ideal_single = math.sqrt(z_pzt * z_water)
    ideal_broadband = (z_pzt * z_water**2) ** (1 / 3)
    for v in (3000.0, 3300.0, 3600.0):
        rho = 1.85
        rows.append([f"{v:.0f}", f"{rho * v / 1000:.1f}", f"{v / (4 * f) * 1e3:.2f}"])
    table(f"FR4 as a λ/4 matching layer at 500 kHz (ideal Z: {ideal_single:.1f} MRayl narrowband, "
          f"{ideal_broadband:.1f} MRayl broadband)", ["FR4 longitudinal velocity m/s (laminate-dependent)",
                                                       "Z MRayl (ρ = 1.85 g/cm³)", "λ/4 thickness mm"], rows)


def frequency_choice() -> None:
    """Stake head, 128 ch, 90°: what changes between 500, 800 and 1,100 kHz (same channel count)."""
    rows = []
    for f_khz in (500, 800, 1100):
        lam = wavelength(f_khz * 1e3)
        pitch = max_pitch(lam, 45.0)
        ap = 128 * pitch
        h3 = UNIFORM_3DB * lam / math.radians(3.0)
        a4 = francois_garrison(f_khz, t=4) / 1000
        a15 = francois_garrison(f_khz, t=15) / 1000
        rows.append([
            f"{f_khz}", f"{pitch * 1e3:.2f}", f"{ap * 1e3:.0f}", f"{beamwidth_deg(lam, ap):.2f}", f"{h3 * 1e3:.0f}",
            f"{fraunhofer(lam, ap):.1f}", f"{a4:.3f}", f"{two_way_loss_db(20, a4):.0f}", f"{two_way_loss_db(40, a4):.0f}",
            f"{two_way_loss_db(40, a15):.0f}", f"{two_way_loss_db(60, a4):.0f}",
        ])
    table("128 ch, 90°: 500 vs 800 vs 1,100 kHz",
          ["f kHz", "pitch mm", "array mm", "θ broadside °", "element height for 3° mm", "near field L²/λ m",
           "α 4 °C dB/m", "2-way 20 m 4 °C dB", "2-way 40 m 4 °C dB", "2-way 40 m 15 °C dB", "2-way 60 m 4 °C dB"],
          rows)


def transmit_element() -> None:
    """Separate TX strip: size for the fan, electrical load and a rough source level (order of magnitude, est.)."""
    rho_c = 1.48e6  # water, Rayl
    eps0, eps_r_pzt, d33, q_loaded = 8.854e-12, 1300.0, 300e-12, 5.0  # PZT-4 class; loaded mechanical Q (est.)
    rows = []
    for f_khz in (500, 512):
        f = f_khz * 1e3
        lam = wavelength(f)
        width = UNIFORM_3DB * lam / math.radians(100.0)  # ≈ ±50° horizontal coverage
        for height_mm in (17.0, 50.0):
            h = height_mm * 1e-3
            area = width * h
            thick = 2.2e-3 * 500e3 / f * 1.95  # ≈ half-wave thickness in PZT (v ≈ 4.3 km/s)
            c = eps0 * eps_r_pzt * area / thick
            for vpp in (50.0, 100.0, 200.0):
                amp = vpp / 2
                x = d33 * amp * q_loaded
                u = 2 * math.pi * f * x
                p0 = rho_c * u
                p1m = p0 * area / (lam * 1.0)  # far-field on-axis pressure of a baffled piston at 1 m
                i_pk = amp * 2 * math.pi * f * c
                rows.append([f"{f_khz}", f"{width * 1e3:.1f} × {height_mm:.0f}",
                             f"{math.degrees(UNIFORM_3DB * lam / h):.0f}", f"{c * 1e12:.0f}", f"{vpp:.0f}",
                             f"{i_pk * 1e3:.0f}", f"{20 * math.log10(p1m / 1e-6):.0f}"])
    table("TX strip element (PZT-4 class, loaded Q ≈ 5; rough order of magnitude)",
          ["f kHz", "size mm (w × h)", "vertical beam °", "C pF", "drive Vpp", "peak current mA",
           "source level dB re 1 µPa @ 1 m (est.)"], rows)


if __name__ == "__main__":
    main()
