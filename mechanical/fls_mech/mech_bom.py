"""Order-ready mechanical BOM generator (build/mechanical/<32ch|128ch>/mechanical_bom.csv)."""

import csv
import math
from pathlib import Path

from . import budget
from .enclosure import lugs
from .params import Params, offset_rect


def _rect_perim(r: tuple) -> float:
    x0, y0, x1, y1, rad = r
    return 2.0 * ((x1 - x0) + (y1 - y0)) - 8.0 * rad + 2.0 * math.pi * rad


def _std_metric_id(raw_id: float) -> float:
    stds = (40, 42, 43, 44, 45, 70, 72, 75, 80, 82, 85, 88, 90, 95, 155, 160, 165, 170, 172, 175, 180, 185)
    return float(min(stds, key=lambda d: abs(d - raw_id)))


def mechanical_bom_rows(p: Params) -> list:
    n_mod = p.n_modules
    n_rx_posts = 4 * n_mod
    n_tx_posts = 2
    n_posts = n_rx_posts + n_tx_posts
    n_car_mounts = len(p.carrier_mounts())
    n_lugs = len(lugs(p))

    rx_gb = offset_rect(p.rx_bezel_rect, -p.bezel_groove_depth)
    tx_gb = offset_rect(p.tx_bezel_rect, -p.bezel_groove_depth)
    rx_id = _std_metric_id(_rect_perim(rx_gb) / math.pi / 1.02)
    tx_id = _std_metric_id(_rect_perim(tx_gb) / math.pi / 1.02)
    lid_o = budget.oring(p)
    lid_id = _std_metric_id(lid_o["id_2pct"])

    rx_mpn = f"OR-{int(rx_id)}X2.5-NBR70"
    tx_mpn = f"OR-{int(tx_id)}X2.5-NBR70"
    lid_mpn = f"OR-{int(lid_id)}X4.0-NBR70"

    return [
        # --- Seals & O-rings (exact ID x CS)
        ("ORING_RX_BEZEL", "Seals", "1 (+2 spare)", f"{rx_id:.1f} mm ID x {p.eseal_cs:.2f} mm CS NBR 70A (DIN 3771)",
         "Trelleborg / Freudenberg", rx_mpn,
         "", "", f"OR{int(rx_id)}X2.5", "JLCMC / Eriks ISO 3601 NBR70",
         f"Front radial seal on SUS304 rx-bezel-{p.channels}ch groove (groove perim {_rect_perim(rx_gb):.1f} mm, ~2% stretch)"),
        ("ORING_TX_BEZEL", "Seals", "1 (+2 spare)", f"{tx_id:.1f} mm ID x {p.eseal_cs:.2f} mm CS NBR 70A (DIN 3771)",
         "Trelleborg / Freudenberg", tx_mpn,
         "", "", f"OR{int(tx_id)}X2.5", "JLCMC / Eriks ISO 3601 NBR70",
         f"Front radial seal on SUS304 tx-bezel groove (groove perim {_rect_perim(tx_gb):.1f} mm, ~2% stretch)"),
        ("ORING_REAR_LID", "Seals", "1 (+2 spare)", f"{lid_id:.1f} mm ID x {p.oring_cs:.2f} mm CS NBR 70A (DIN 3771)",
         "Trelleborg / Freudenberg", lid_mpn,
         "", "", f"OR{int(lid_id)}X4", "JLCMC / Eriks ISO 3601 NBR70",
         f"Rear dry-lid radial spigot seal (groove perim {lid_o['perimeter']:.1f} mm, squeeze {100*lid_o['nominal']:.1f}%)"),
        ("ORING_M12_GLAND", "Seals", "1 (+2 spare)", "12.0 mm ID x 2.0 mm CS NBR 70A flat/O-ring gland gasket",
         "OBO Bettermann / Parker", "OBO-2022762-OR12",
         "536-2022762", "OR12X2-NBR70", "OR12X2", "elietkabelis.lt / Lemona / TME OR12X2",
         "Face gasket seated on the Ø22 mm rear-lid spotface under the OBO V-TEC VM12 IP68 gland"),

        # --- Single Rear-Lid EU/LT IP68 Compression Cable Gland, Strain Relief & Desiccant
        ("GLAND_M12_IP68", "Subsea Port", "1", "M12x1.5 IP68 (5 bar) compression cable gland w/ locknut (3.5-7.0 mm OD Cat6 FTP)",
         "OBO Bettermann", "V-TEC VM12+ (2022762)",
         "536-2022762", "OBO-2022762-ND", "OBO-2022762", "elietkabelis.lt (OBO V-TEC VM12 IP68) / Lemona / TME",
         "EU/LT stocked IP68 compression gland w/ EPDM lamella sleeve & M12 locknut; add silicone/RTV fill on jacket for 5 m"),
        ("TIE_CAT6_SR", "Strain Relief", "2", "100 x 2.5 mm PA66 UV-black internal cable tie",
         "HellermannTyton / Panduit", "T18R-PA66-BK",
         "546-111-01872", "298-10524-ND", "T18R-BK", "JLCMC / LCSC C2915622",
         "Anchors Cat6 FTP jacket to internal lid strain-relief saddle boss ahead of J6 header"),
        ("DESICCANT_1G", "Dry Cavity", "1 (+5 spare)", "0.5-1.0 g indicating silica-gel Tyvek packet (<= 19 x 36 x 4 mm)",
         "Blue Robotics / Multisorb", "BR-100019",
         "517-02-00040AG104", "SCS-DESICCANT-1G-ND", "DESICCANT-1G", "Blue Robotics BR-100019 (6-pack) / Multisorb 02-00040AG104",
         "Slides into ventilated cage on rear lid inner face; blue=dry, pink=bake 30 min @ 120 C"),

        # --- Brass Heat-Set Inserts
        ("INS_M2P5_POST", "Inserts", str(n_posts), "M2.5 x 4.0 mm x OD 3.5 mm knurled brass heat-set insert",
         "PEM / CNC Kitchen / Ruthex", "IUB-M2.5-1",
         "517-IUB-M2.5-1", "1528-4257-ND", "BN37885-M2.5", "JLCMC M2.5x4x3.5 Brass Insert",
         f"Melt-in inserts in {n_rx_posts} RX module posts + {n_tx_posts} TX posts inside ASA shell"),
        ("INS_M3_LUG", "Inserts", str(n_lugs), "M3 x 4.0 mm x OD 4.0 mm knurled brass heat-set insert",
         "Adafruit / PEM / Ruthex", "4255",
         "485-4255", "1528-4255-ND", "BN37885-M3", "JLCMC M3x4x4.0 Brass Insert",
         f"Melt-in inserts in {n_lugs} external rear rim lugs clamping the rear lid"),
        ("INS_1_4_20_CLAMP", "Inserts", "1", '1/4"-20 x 8.0 mm x OD 8.0 mm heavy-duty brass insert',
         "PEM / E-Z LOK", "IUB-0420-1",
         "517-IUB-0420-1", "EZ-240-4-ND", "", "JLCMC / CNC Kitchen 1/4-20x8 Brass Insert",
         "Epoxy/heat-set into 8.0 mm bottom (-Y) shell pad (opposite the top +Y J8 foil pocket)"),

        # --- Stainless Screws, Standoffs & DIN 988 Shims
        ("SHIM_M2P5_0P1", "Shims", str(n_posts * 3), "2.5 x 5.0 x 0.10 mm SUS304 precision shim washer (DIN 988)",
         "Bossard / Accu", "DIN988-2.5X5X0.1-A2",
         "", "", "DIN988-2.5X5X0.1", "JLCMC DIN988 M2.5x5x0.1 SUS304 / Accu HSW-2.5-5-0.1-A2",
         "Nominal 3 x 0.10 mm = 0.30 mm per post; depth-gauged to set 0.70 mm spring-pin stroke"),
        ("SHIM_M2P5_0P05", "Shims", str(n_posts * 2), "2.5 x 5.0 x 0.05 mm SUS304 fine-trim shim washer (DIN 988)",
         "Bossard / Accu", "DIN988-2.5X5X0.05-A2",
         "", "", "DIN988-2.5X5X0.05", "JLCMC DIN988 M2.5x5x0.05 SUS304 / Accu HSW-2.5-5-0.05-A2",
         "Fine 0.05 mm trim step keeping post-top height within +-0.05 mm"),
        ("STANDOFF_M2P5_CAR", "Standoffs", str(n_car_mounts), "M2.5 x 3.0 mm F/F hex/round brass/SUS304 spacer (OD 4.5 mm)",
         "Wurth Elektronik / Harwin", "970030251",
         "710-970030251", "970030251-ND", "TFF-M2.5X3", "JLCMC M2.5x3 SUS304 Spacer",
         f"Lifts carrier PCB 3.0 mm above SUS304 stiffener bars at {n_car_mounts} carrier_mounts()"),
        ("SCREW_M2_BAR", "Fasteners", str(12 * n_mod + 3), "M2 x 8 mm socket head cap screw, A2-70 SUS304 (ISO 4762)",
         "Wurth / Bossard", "ISO4762-M2X8-A2",
         "", "1528-M2X8-ND", "DIN912-M2X8-A2", "JLCMC DIN912 M2x8 SUS304",
         "Clamps stacked 2x3.0 mm SUS304 stiffener bars into M2x3 SMT standoffs on rx-adc-32 & tx-board"),
        ("SCREW_M2_FRONT", "Fasteners", str(6 * n_mod), "M2 x 5 mm pan/socket screw, A2-70 SUS304 (ISO 7380)",
         "Wurth / Bossard", "ISO7380-M2X5-A2",
         "534-29301", "", "ISO7380-M2X5-A2", "JLCMC ISO7380 M2x5 SUS304",
         "Clamps rx-adc-32 inner rib-line holes down onto rx-front-32 M2x3 SMT standoffs"),
        ("SCREW_M2P5_TX", "Fasteners", str(n_tx_posts), "M2.5 x 20 mm socket head cap screw, A4-70 SUS316 (ISO 4762)",
         "Wurth / Bossard", "ISO4762-M2.5X20-A4",
         "", "36-29315-ND", "DIN912-M2.5X20-A4", "JLCMC DIN912 M2.5x20 SUS316",
         "Bolts the 2 TX-board post stacks (10.6 mm stack + 0.3 mm shim + 4 mm insert)"),
        ("SCREW_M2P5_CAR", "Fasteners", str(n_car_mounts), "M2.5 x 25 mm socket head cap screw, A4-70 SUS316 (ISO 4762)",
         "Wurth / Bossard", "ISO4762-M2.5X25-A4",
         "", "36-29316-ND", "DIN912-M2.5X25-A4", "JLCMC DIN912 M2.5x25 SUS316",
         f"All {n_car_mounts} RX sandwich bolts through carrier + 3 mm spacer + RX stack/empty-spacer + shim into M2.5 insert"),
        ("SCREW_M3_LID", "Fasteners", str(n_lugs), "M3 x 12 mm socket head cap screw + M3 washer, A4-70 SUS316 (ISO 4762)",
         "Wurth / Bossard", "ISO4762-M3X12-A4",
         "534-29312", "1528-4259-ND", "DIN912-M3X12-A4", "JLCMC DIN912 M3X12 SUS316",
         f"Axial rear lid retention bolts into {n_lugs} external M3 brass lug inserts"),

        # --- JLCCNC Custom SUS304 Parts & Bottom (-Y) Ø7 mm / M8 Pole Clamp Hardware
        ("JLCCNC_BEZELS", "JLCCNC SUS304", "1 set", f"CNC SUS304 rx-bezel-{p.channels}ch.step + tx-bezel.step",
         "JLCCNC", f"FLS-BEZEL-SET-{p.channels}CH",
         "", "", "", "JLCCNC CNC Machining (SUS304, Ra 1.6 um O-ring groove)",
         "L-shaped cartridge bezels with machined external 2.50 mm radial O-ring grooves"),
        ("JLCCNC_RIBS_BARS", "JLCCNC SUS304", "1 set",
         f"3.0 mm SUS304 sheet: {2*n_mod}x rx-rib + 2x tx-rib + {4*n_mod}x module-stiffener-bar + 2x tx-stiffener-bar",
         "JLCCNC", f"FLS-SHEET3MM-{p.channels}CH",
         "", "", "", "JLCCNC Laser/CNC 3.0 mm SUS304 (.step / .dxf)",
         "All internal support ribs and 2-layer stacked PCB stiffener bars from single 3.0 mm SUS304 gauge"),
        ("JLCCNC_EMPTY_SPACER", "JLCCNC SUS304", "0" if p.channels == 32 else "12",
         f"OD 6.0 x ID 2.70 x {p.empty_slot_spacer_h:.2f} mm SUS304 spacer",
         "JLCCNC", "FLS-EMPTY-SLOT-SPACER",
         "", "", "", "JLCCNC CNC Turning SUS304 (empty-slot-spacer.step)",
         "4 per empty RX slot (up to 12 for 1-slot day-one build in 128ch) so all 16 M2.5x25 carrier bolts torque solid"),
        ("JLCCNC_POLE_CLAMP", "JLCCNC SUS304", "1 set",
         "CNC SUS304 bottom (-Y) 360-deg swivel + +-30-deg fine-tilt mount (M8 top stud + Ø7.0 mm pole-hugging V-jaw)",
         "JLCCNC", "FLS-CLAMP-ASSY-7MM-M8",
         "", "", "", "JLCCNC CNC SUS304 (clamp-*.step / .dxf) / PCBWay CNC",
         "Mounts on bottom (-Y) pad opposite +Y foil: threads into pole's M8 female top OR hugs Ø7.0 mm pole shaft"),
        ("CLAMP_FASTENERS", "Pole Clamp", "1 kit",
         'SUS316: 1x 1/4"-20x14, 1x Ø4x8 dowel, 2x M6x30 tilt/lock, 1x M8x25 stud + M8 jam nut (into pole M8 female top), 2x M5x20 (Ø7 mm jaw), 1x M4x20 fine-tilt',
         "Wurth / Bossard / JLCMC", "FLS-CLAMP-HW-7MM-M8-A4",
         "", "", "DIN912-M8X25-A4", "JLCMC SUS316 Fastener Kit + PTFE Ø34x0.2 thrust washer",
         "M8x25 stud threads into pole's top M8 female socket; 2x M5x20 tighten split V-jaw to hug Ø7.0 mm pole shaft"),

        # --- Resins, RTV, Lubricants & Printing Filament
        ("RESIN_HARD_PU", "Potting & Adhesives", "1 kit", "Shore-D 80 rigid low-viscosity polyurethane casting resin (0.9 kg)",
         "Smooth-On / Wevo-Chemie", "TASK-4-TRIAL / PU-552",
         "805-UR5604RP250G", "", "EL-UR5604-250G", "FormX EU (Smooth-On Task 4) / Wevo-Chemie WEVO-PU-552",
         "1.00 mm rear bezel perimeter channel fill (>20 kN shear, >= 100 MOhm @ 500 VDC; ADR-0035)"),
        ("RTV_RIB_PAD", "Potting & Adhesives", "1 tube", "Neutral-cure non-corrosive electronic RTV silicone (82.8 mL / 90 mL)",
         "Momentive / Dow", "RTV162 / DOWSIL-3145",
         "590-RTV162-82.8ML", "RTV162-ND", "LOCTITE-SI-595", "Mouser / DigiKey / TME",
         "0.30 mm acoustic isolation bond line between SUS304 support ribs and vendor plate border (-48 dB crosstalk)"),
        ("EPOXY_SHELL_SEAL", "Potting & Adhesives", "1 kit", "Low-viscosity laminating / coating epoxy resin (250 g)",
         "MG Chemicals / West System", "832HD-250ML",
         "590-832HD-250ML", "473-832HD-250ML-ND", "MG-832HD-250ML", "Mouser / DigiKey / TME",
         "Thin internal pore-sealing coat brushed onto FDM ASA shell & lid dry cavity before pressure test"),
        ("GREASE_ORING", "Potting & Adhesives", "1 tube", "Silicone O-ring valve lubricant & sealant (150 g)",
         "Dow / Molykote", "MOLYKOTE-111",
         "590-MOLYKOTE-111", "2194-MOLYKOTE111-ND", "MOLYKOTE-111-100G", "Blue Robotics BR-100237 / Mouser / TME",
         "Lubricates 2.5 mm bezel O-rings, 4.0 mm lid O-ring, M10 bulkhead O-rings, and L-lip release during PU pour"),
        ("FILAMENT_SHELL", "3D Print", "1 spool (1 kg)",
         "1.75 mm ASA (32ch) / Carbon-Fiber ASA-CF (128ch, CTE ~20 ppm/K)",
         "Prusament / Polymaker / Bambu", "PM70853-ASA-BK" if p.channels == 32 else "BM-ASA-CF-1.75-BK",
         "849-PM70853", "1942-PM70853-ND", "POLYMAKER-ASA-BK", "Polymaker PolyLite ASA / Bambu ASA-CF",
         "Print at 100% infill, >= 5 perimeters, wet-sand O-ring bores P400->P1000; NEVER use nylon"),
    ]


def write_mechanical_bom(p: Params, out_csv: Path) -> Path:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    rows = mechanical_bom_rows(p)
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Item", "Category", "Qty", "Size_or_Spec", "Manufacturer", "MPN",
                    "Mouser_SKU", "DigiKey_SKU", "TME_SKU", "JLCMC_BlueRobotics_Other", "Notes"])
        for row in rows:
            w.writerow(row)
    return out_csv
