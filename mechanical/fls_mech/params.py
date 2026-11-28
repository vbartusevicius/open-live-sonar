"""All stake-head mechanical dimensions in one place (mm, N, K).

Axes: X along the array (columns), Y up (rows), Z depth: Z = 0 is the plate's water face, +Z into the housing.
Origin X = Y = 0 is the plate corner at datum B (short edge) and datum A (long bottom edge).
Plate values come from docs/rfq-array-plate.md and tools/drawings/array_plate.py. (est.) marks inferences.
"""

from dataclasses import dataclass, field, replace

# Shell + lid processes. Default: 3D-printed FDM ASA (32 ch) and low-CTE FDM ASA-CF carbon-fiber ASA (128 ch, needed
# to prevent warping and keep 22 K cold-shrink < 0.03 mm across the 200 mm 4-slot span without dowels).
PROCESS = {
    "fdm-asa": {"tol_abs": 0.12, "tol_rel": 0.0005, "tol_z": 0.10, "cte": 69e-6, "name": "3D-printed FDM ASA"},
    "fdm-asa-cf": {"tol_abs": 0.10, "tol_rel": 0.0003, "tol_z": 0.10, "cte": 20e-6, "name": "3D-printed FDM ASA-CF"},
    "cnc-pc": {"tol_abs": 0.05, "tol_rel": 0.0, "tol_z": 0.05, "cte": 68e-6, "name": "JLCCNC machined PC (option)"},
    "jlc-fdm-asa": {"tol_abs": 0.3, "tol_rel": 0.004, "tol_z": 0.3, "cte": 69e-6, "name": "JLC3DP FDM ASA"},
}
DEFAULT_PROCESS = {32: "fdm-asa", 128: "fdm-asa-cf"}


@dataclass(frozen=True)
class Params:
    channels: int = 32
    frame_process: str = "fdm-asa"
    # ---- array plate (ADR-0033: 1 fixed 50 mm row, 512 kHz, 1.49 mm pitch for 120° wide fan)
    pitch: float = 1.49
    cols_per_module: int = 32
    rows: int = 1
    row_pitch: float = 50.0
    border: float = 5.0
    element_w: float = 1.29
    electrode_inset: float = 0.07
    pu_t: float = 1.0
    match_t: float = 1.5
    pzt_t: float = 4.3
    spot_w: float = 0.90
    spot_h: float = 3.0
    tab_w: float = 3.0
    tab_h: float = 2.0
    tab_x_from_piece_edge: float = 2.3        # tab centre from the 32-ch piece's active edge (inside module reach)
    tab_y: float = 1.8                        # ground pin / tab Y from nominal 0..60 frame (lands on PZT border)
    pzt_inset_x: float = 3.0                  # thinner 2.0 mm L/R inactive PZT border (= border 5.0 - 3.0)
    pzt_inset_y: float = 1.4                  # thinner 3.6 mm T/B inactive PZT border (fits rib + GND gold pad)
    pzt_corner_r: float = 2.0                 # CNC-ground/cut rounded corners on vendor plate
    spot_pos_tol: float = 0.02                # spot vs ground plate edge: same saw index (est., Loadpoint ±20 µm)
    plate_corner_r: float = 3.0               # bezel inner pocket corner R (= pzt_corner_r + 1.0 mm Hard PU channel)
    plate_size_tol: float = 0.05              # outer size ± (RFQ), edges ground flush through all layers
    plate_t_tol: float = 0.02
    plate_flatness: float = 0.02
    edge_spot_shift: float = 0.10             # module-edge columns: spot + pin 0.10 mm inward (0.205 mm pad to edge)
    # ---- TX strip (ADR-0021/0033): 1.5 × 49.75 active PZT-4 bar, outer 11.5 × 60, CHIRP-rated (Q ≤ 12, ≥ 10 µF HV cap)
    tx_w: float = 11.5
    tx_h: float = 60.0
    tx_web: float = 4.0
    tx_active_w: float = 1.50
    tx_kerf_margin: float = 0.25
    tx_pzt_er_clamped: float = 635.0          # PZT-4 (Navy I) clamped ε33^S / ε0 for high-drive 3 % CHIRP duty
    tx_pzt_tand: float = 0.004                # PZT-4 dielectric loss tan δ ≤ 0.4 % (5× lower self-heating than PZT-5A)
    tx_q_max: float = 12.0                    # max loaded TX Q so 512 kHz / Q ≥ 42.7 kHz covers 16.8 kHz LFM CHIRP
    tx_chirp_ms: float = 1.5                  # max LFM CHIRP burst length (TBP ≈ 25, +14 dB SNR; ≤ 3 % duty @ 20 Hz)
    tx_hv_cap_uf: float = 22.0                # min HV storage cap per rail for < 3 V droop at full 200 Vpp 1.5 ms CHIRP
    # ---- frame
    pad_len: float = 3.0
    lip_t: float = 2.0
    lip_overlap: float = 2.5                  # 2.5 mm border gap → > 60° unshadowed lip angle for 120° fan
    lip_chamfer: float = 1.0
    # front seal (ADR-0035): flat L-shaped SUS304 bezel; 2.50 mm O-ring sized for 3D-printed FDM ASA pocket bore!
    bezel_wall_32: float = 2.70               # 2.70 mm wall (1.05 mm solid root + 1.65 mm groove for 2.5 mm O-ring)
    bezel_wall_128: float = 2.70              # 2.70 mm wall + 7.80 mm height keeps 128-ch sag < 0.38 mm on 2.5 mm O-ring
    bezel_gap: float = 1.00                   # 1.00 mm Hard PU pouring channel around uniform 6.80 mm vendor plate
    bezel_lip_t: float = 1.00                 # 1.00 mm flat unstepped front L-lip (z = 0..1.00 mm)
    bezel_lip_overlap_32: float = 1.00        # L-lip overlap onto vendor plate's soft PU front rim (dams liquid Hard PU)
    bezel_lip_overlap_128: float = 1.00       # L-lip overlap on 128-ch
    bezel_fill_e: float = 2000.0              # MPa, rigid Shore-D 80 Hard PU potting resin (bonds directly to soft PU & PZT)
    oring_line_load: float = 2.2              # N/mm radial squeeze force of 2.5 mm 70-Shore-A O-ring at 24 % squeeze
    pzt_sigma_max: float = 30.0               # MPa conservative tensile fracture limit of sintered PZT ceramic
    pocket_clr: float = 0.25                  # radial clearance: bezel OD → sanded FDM ASA pocket bore
    eseal_cs: float = 2.50                    # 2.50 ± 0.08 mm metric O-ring cord (needed for >= 16 % squeeze on FDM ASA!)
    eseal_cs_tol: float = 0.08
    eseal_l: float = 1.90                     # gland radial depth: bezel groove bottom → FDM ASA bore (24.0 % nom squeeze)
    eseal_groove_w: float = 3.20              # axial groove width on bezel outer wall
    eseal_z0: float = 1.00                    # 1.00 mm solid steel front flange (groove z = 1.00..4.20 mm, flush with L-lip!)
    frame_wall: float = 3.0
    ring_margin: float = 0.5
    # ---- module (ADR-0028/0033: 47.3 mm wide for 1.49 mm pitch, ears above/below the plate)
    mod_w: float = 47.3
    mod_t: float = 1.6
    mod_ear: float = 7.5                      # board beyond the plate edge, top and bottom
    post_y: float = 4.3                       # post centre beyond the plate edge
    post_dx: float = 17.0                     # posts at slot centre ± post_dx (26 mm clear between bars)
    shim_nom: float = 0.3                     # posts printed this low, then measured and shimmed (DIN 988)
    shim_tol: float = 0.05                    # depth-gauge reading ±0.02 + 0.05 shim steps (est.)
    insert_od: float = 3.5                    # M2.5 brass insert (leaves >= 0.35 mm wall to rear bezel insertion chute)
    insert_len: float = 4.0
    boss_d: float = 7.6
    screw_d: float = 2.5
    screw_hole_d: float = 2.60                # close-fit M2.5 bolt hole (aligns module on 4 CNC-PC post inserts)
    stiff_material: str = "steel"             # "steel": SUS304 bars laser-cut by JLCCNC from the same 3 mm sheet as the
    stiff_w: float = 8.0                      # ribs; "al": Al 5052; "asa": printed ladder (PRINTED)
    stiff_t: float = 3.0                      # one bar layer = sheet thickness
    stiff_layers: int = 2                     # stacked layers per bar, screwed together at the standoffs (no composite
    tx_bar_w: float = 8.0                     # action counted); the TX board gets one 2-layer bar too
    standoff_h: float = 3.0                   # SMT standoffs M2 × 3 (JLCPCB-placed) lift the bars over the back-side parts
    standoff_d: float = 4.0                   # footprint Ø incl. pad (est.)
    tx_pcb_in: float = 5.5                    # TX board edge towards the modules, from the TX element axis
    tx_pcb_out: float = 12.0                  # outward edge: a 7 mm strip beside the bar for the HV connector
    tx_conn_h: float = 10.0                   # JST XH B4B-XH-A with its mated plug, above the TX board back (est.)
    tx_standoff_dx: float = 0.0               # centred on the TX post / element / bar axis (SMT on B.Cu)
    xbeam_w: float = 4.0                      # ladder cross-beams under the rib lines (ASA only)
    rib_material: str = "steel"               # "steel": SUS304 strip laser-cut by JLCCNC from 2.5 mm sheet; "asa"
    rib_h_tol: float = 0.08                   # sheet thickness tolerance (est.); printed ASA ±0.1
    rib_w: float = 3.0                        # 3 mm ribs on the module front (ADR-0029)
    pad_t: float = 0.3                        # dispensed RTV silicone bond line rib ↔ plate (ADR-0031); the steel rib's
    pad_z: float = 1.05                       # impedance step isolates. MRayl (est.); PRINTED variant: cork 0.8 mm
    pad_e: float = 2.0                        # MPa compressive (est.)
    pad_tol: float = 0.0                      # dispensed: fills the gap; a cut sheet pad adds its thickness tolerance
    rib_end_clr: float = 0.15                 # rib ends vs slot boundary / plate edge
    # ---- spring pin: requirement on the MPN (chosen in phase 1), generic SMT pogo class (est.)
    pin_free: float = 4.0
    pin_free_tol: float = 0.05
    pin_stroke_max: float = 1.5
    pin_work: tuple = (0.35, 1.05)
    pin_force: tuple = (0.3, 1.0)             # N at the ends of the working window, linear between
    pin_stroke_nom: float = 0.70
    pin_tip_d: float = 0.45
    pin_barrel_d: float = 1.0
    pin_place_tol: float = 0.05               # PCBA placement (est.)
    pin_play: float = 0.03                    # plunger radial play (est.)
    pcb_reg_tol: float = 0.05                 # drilled hole to copper pad (est.)
    pcb_bow: float = 0.05                     # between stiffeners, typical (est.; IPC max 0.75 %)
    solder_h_tol: float = 0.03
    dowel_tilt_deg: float = 0.5
    # ---- seal: one radial O-ring in the rear lid, metric 4.0 ± 0.10 mm cross-section. ±0.1 per printed gland surface
    # keeps it at 15-30 % squeeze; a 3.53 mm cord would reach 14 %
    oring_cs: float = 4.0
    oring_cs_tol: float = 0.10
    gland_l: float = 3.10
    oring_groove_w: float = 5.4
    bore_clr: float = 0.10
    bore_r: float = 12.0                      # lid groove bottom r 8.9 = 2.2 × cord
    housing_wall: float = 3.0
    screw_zone: float = 1.5                   # outboard gland land; the lid is held by axial M3 screws in lugs
    lug_d: float = 8.0                        # external lug at the rear rim, M3 heat-set insert (OD 4.0)
    lug_off: float = 2.0                      # screw axis outside the outer wall surface
    lug_len: float = 10.0
    gland_land: float = 1.5
    lid_t: float = 5.5                        # flat ASA lid at 5 m: sag < 0.5 mm, ≈ 5 MPa (budget.walls)
    e_print: float = 2000.0                   # MPa, ASA tensile modulus ≈ 1.95–2.0 GPa (Stratasys datasheet)
    m3_insert_od: float = 4.0
    m3_insert_len: float = 4.0
    # ---- dry side
    stacker_h: float = 12.0                   # 12 mm 50-pin stacker clears bars + 3 mm carrier standoffs (z_car=28.3)
    adc_t: float = 1.6                        # per-module back (ADC) board, ADR-0032: full 75 mm with post holes
    adc_trim: float = 0.0                     # matches mod_h (75 mm): outer standoffs pass through Ø4.8 mm post holes
    b2b_w: float = 24.0                       # front ↔ ADC board B2B, 100 pins 0.4 mm, 3.0 mm stack = standoff_h (est.)
    b2b_d: float = 5.0
    car_t: float = 1.6
    car_clr: float = 1.0
    car_boss: float = 6.0
    socket_h: float = 5.6                     # TE 1827341-4 / Foxconn AS0A426-N8SN-7F 8.0 mm DDR2-200: 5.6 mm under PCB
    i5_w: float = 67.6                        # Colorlight i9 v7.2 actual card width (mm)
    i5_h: float = 35.5                        # Colorlight i9 v7.2 actual card depth (67.6 x 35.5 mm)
    i5_t: float = 1.2
    i5_parts_h: float = 2.0
    i5_bot_parts_h: float = 1.3               # bottom-side SMDs hanging beneath Colorlight i9 PCB (leaves 4.3 mm clear)
    lid_clr: float = 2.0
    wetlink_hole: float = 12.2                # Single rear-lid M12x1.5 IP68 compression gland (OBO V-TEC VM12, 3.5-7 mm)
    wetlink_spot: float = 22.0                # Ø22 mm external spotfaced flat for M12 IP68 sealing ring
    wetlink_panel: float = 5.5                # flush with 5.5 mm hydrostatic lid wall (zero wall thinning)
    wetlink_nut_clr: float = 22.0
    m10_nut_od: float = 19.6                  # 17 mm hex M12 locknut corner dia
    m10_nut_flats: float = 17.0
    m10_stem_l: float = 10.5                  # 5.5 mm lid wall + 5.0 mm inner M12 hex locknut & thread engagement
    foil_w: float = 40.0                      # J8 top-wall (+Y, water surface side) capacitive foil X length
    foil_z: float = 20.0                      # J8 top-wall (+Y) capacitive foil Z width (20 x 40 mm)
    foil_pocket_d: float = 0.20               # shallow 0.20 mm dry-side locator pocket on +Y shell wall
    foil_metal_clr: float = 5.0               # min 3D clearance from J8 foil to all grounded internal metal
    foil_wall_extra: float = 4.2              # +Y bore headroom so boards/bars/inserts stay >= 5.0 mm from J8 foil
    pole_d_range: tuple = (6.5, 8.0)          # owner's Ø7.0 mm riverbed bankstick / pole shaft range (mm)
    pole_d_nom: float = 7.0                   # Ø7.0 mm pole shaft with M8 female thread at top
    pole_top_thread: str = "M8"
    clamp_pad: float = 40.0
    clamp_pad_t: float = 8.0                  # bottom (-Y) mounting pad opposite +Y foil; 8 mm leaves 3 mm wall
    clamp_insert_od: float = 8.0              # 1/4"-20 / M6 brass insert in bottom (-Y) shell pad
    clamp_insert_len: float = 8.0
    # ---- environment
    dt_cold: float = 22.0                     # assembly 20 °C → water −2 °C (MEC-6)
    cte_pzt: float = 4e-6                     # (est.) PZT-4/5A 2–6 µm/m/K
    cte_fr4: float = 14e-6
    depths: tuple = (2.0, 5.0)                # 5 m design depth (owner 2026-11-15)
    extra: dict = field(default_factory=dict)

    # ---------------------------------------------------------------- derived
    @property
    def n_modules(self) -> int:
        assert self.channels % self.cols_per_module == 0 and self.channels in (32, 64, 96, 128)
        return self.channels // self.cols_per_module

    @property
    def proc(self) -> dict:
        return PROCESS[self.frame_process]

    @property
    def slot_pitch(self) -> float:
        return self.cols_per_module * self.pitch

    @property
    def plate_w(self) -> float:
        return self.n_modules * self.slot_pitch + 2 * self.border

    @property
    def plate_h(self) -> float:
        return self.rows * self.row_pitch + 2 * self.border

    @property
    def bezel_wall(self) -> float:
        return self.bezel_wall_128 if self.channels > 32 else self.bezel_wall_32

    @property
    def bezel_lip_overlap(self) -> float:
        return self.bezel_lip_overlap_128 if self.channels > 32 else self.bezel_lip_overlap_32

    @property
    def bezel_groove_depth(self) -> float:
        """Radial groove cut depth into the bezel outer wall: gland depth minus bore clearance."""
        return round(self.eseal_l - self.pocket_clr, 3)

    @property
    def vendor_stack_t(self) -> float:
        """Uniform flat vendor plate thickness: 1.0 mm soft PU + 1.5 mm conductive matching + 4.3 mm PZT = 6.80 mm."""
        return round(self.pu_t + self.match_t + self.pzt_t, 4)

    @property
    def plate_t(self) -> float:
        """Total cartridge depth in pocket: 1.00 mm flat L-lip + 6.80 mm vendor plate resting on it = 7.80 mm."""
        return round(self.bezel_lip_t + self.vendor_stack_t, 4)

    @property
    def pzt_w(self) -> float:
        return round(self.plate_w - 2 * self.pzt_inset_x, 4)

    @property
    def pzt_h(self) -> float:
        return round(self.plate_h - 2 * self.pzt_inset_y, 4)

    @property
    def tx_pzt_w(self) -> float:
        return round(self.tx_w - 2 * self.pzt_inset_x, 4)

    @property
    def rx_inner_wall(self) -> tuple:
        ix, iy = self.pzt_inset_x - self.bezel_gap, self.pzt_inset_y - self.bezel_gap
        return (ix, iy, self.plate_w - ix, self.plate_h - iy, self.plate_corner_r)

    @property
    def tx_inner_wall(self) -> tuple:
        ix, iy = self.pzt_inset_x - self.bezel_gap, self.pzt_inset_y - self.bezel_gap
        return (self.tx_x0 + ix, iy, self.tx_x0 + self.tx_w - ix, self.tx_h - iy, self.plate_corner_r)

    @property
    def rx_bezel_rect(self) -> tuple:
        return offset_rect(self.rx_inner_wall, self.bezel_wall)

    @property
    def tx_bezel_rect(self) -> tuple:
        return offset_rect(self.tx_inner_wall, self.bezel_wall_32)

    @property
    def tx_x0(self) -> float:
        # Keep exact tx_web (4.0 mm) solid CNC-PC shell web between RX bezel outer X and TX bezel outer X
        rx_out_dx = self.bezel_wall - (self.pzt_inset_x - self.bezel_gap)
        tx_in_dx = self.bezel_wall_32 - (self.pzt_inset_x - self.bezel_gap)
        return round(self.plate_w + rx_out_dx + self.tx_web + tx_in_dx, 4)

    @property
    def tx_pcb_w(self) -> float:
        return self.tx_pcb_in + self.tx_pcb_out

    @property
    def pin_len(self) -> float:
        return self.pin_free - self.pin_stroke_nom

    @property
    def z_mod(self) -> float:
        """Module front face = post tops: this sets the pin stroke."""
        return self.plate_t + self.pin_len

    @property
    def mod_h(self) -> float:
        return self.plate_h + 2 * self.mod_ear

    @property
    def adc_h(self) -> float:
        return self.mod_h - 2 * self.adc_trim

    def slot_centre(self, k: int) -> float:
        return self.border + (k + 0.5) * self.slot_pitch

    def mod_x0(self, k: int) -> float:
        return self.slot_centre(k) - self.mod_w / 2

    def column_x(self, col: int) -> float:
        return self.border + (col + 0.5) * self.pitch

    def spot_x(self, col: int) -> float:
        """Gold spot (and pin) X: column centre, moved inward on each module's two edge columns."""
        c = col % self.cols_per_module
        sign = 1 if c == 0 else -1 if c == self.cols_per_module - 1 else 0
        return self.column_x(col) + sign * self.edge_spot_shift

    def row_y(self, r: int) -> float:
        return self.border + (r + 0.5) * self.row_pitch

    def pin_xy(self, k: int) -> list:
        """Signal pins of slot k, module-local first pin offset placed by the module origin (column-major)."""
        n = self.cols_per_module
        return [(self.spot_x(k * n + c), self.row_y(r)) for c in range(n) for r in range(self.rows)]

    def ground_xy(self, k: int) -> list:
        lo, hi = self.mod_x0(k), self.mod_x0(k) + self.mod_w
        return [(x, y) for x, y in self.tabs() if lo < x < hi]

    def kerf_rows_y(self) -> list:
        return [self.border + r * self.row_pitch for r in range(1, self.rows)]

    def tabs(self) -> list:
        out = []
        for k in range(self.n_modules):
            a0 = self.border + k * self.slot_pitch
            for x in (a0 + self.tab_x_from_piece_edge, a0 + self.slot_pitch - self.tab_x_from_piece_edge):
                out += [(x, self.tab_y), (x, self.plate_h - self.tab_y)]
        return out

    def carrier_mounts(self) -> list:
        """M2.5 post axes carrying carrier PCB: all 2x2=4 RX posts on 32-ch, all 2x8=16 RX posts on 128-ch."""
        return [pt for k in range(self.n_modules) for pt in self.posts(k)]

    @property
    def carrier_rect(self) -> tuple:
        """Pure rectangular carrier PCB (r=0): clears R12 bore corners, fits SODIMM latch pads, stops before tx J10."""
        cx1 = self.tx_x0 + self.tx_w / 2 + self.tx_bar_w / 2 + 4.25 - 2.875 - 0.555
        return (3.55, -6.40, round(cx1, 4), 66.40, 0.0)

    @property
    def sodimm_xy(self) -> tuple:
        cx = 38.60 if self.n_modules == 1 else (self.slot_centre(0) + self.slot_centre(self.n_modules - 1)) / 2
        cy = 40.35
        return (cx, cy, 53.10)

    def tx_tabs(self) -> list:
        """TX strip ground tabs (front common electrode, like the plate's): on the element axis, one per end border,
        between the two TX ribs; the TX board's two ground pins land on them."""
        cx = self.tx_x0 + self.tx_w / 2
        return [(cx, self.tab_y), (cx, self.tx_h - self.tab_y)]

    def posts(self, k: int) -> list:
        c = self.slot_centre(k)
        return [(c + s * self.post_dx, y) for s in (-1, 1) for y in (-self.post_y, self.plate_h + self.post_y)]

    def frame_tol(self, length: float) -> float:
        p = self.proc
        return max(p["tol_abs"], p["tol_rel"] * length)

    @property
    def screw_slot(self) -> tuple:
        """Close-fit M2.5 bolt hole (X, Y): 4 corner bolts + heat-set inserts align the module without dowels."""
        return (self.screw_hole_d, self.screw_hole_d)

    # ---- enclosure outlines: (x0, y0, x1, y1, r) rounded rectangles; one shell, rear lid only (ADR-0029)
    def contained(self) -> list:
        """Rectangles that must pass through the rear opening: RX & TX bezel pockets, module boards, TX board."""
        c = self.pocket_clr
        rx0, ry0, rx1, ry1, _ = self.rx_bezel_rect
        tx0, ty0, tx1, ty1, _ = self.tx_bezel_rect
        rects = [(rx0 - c, ry0 - c, rx1 + c, ry1 + c), (tx0 - c, ty0 - c, tx1 + c, ty1 + c)]
        rects += [(self.mod_x0(k), -self.mod_ear, self.mod_x0(k) + self.mod_w, self.plate_h + self.mod_ear)
                  for k in range(self.n_modules)]
        cx = self.tx_x0 + self.tx_w / 2
        return rects + [(cx - self.tx_pcb_in, -self.mod_ear, cx + self.tx_pcb_out, self.plate_h + self.mod_ear)]

    @property
    def bore(self) -> tuple:
        """Inner outline: holds the module ears/posts; its R corners must still contain every rectangle above."""
        r = self.bore_r
        y0 = -(max(self.mod_ear, self.post_y + self.boss_d / 2) + self.ring_margin)
        x0 = min(q[0] for q in self.contained())
        x1 = max(q[2] for q in self.contained())
        for rx0, ry0, rx1, _ in self.contained():
            dy = (y0 + r) - ry0
            if dy > 0:
                x0 = min(x0, rx0 - r + (r * r - dy * dy) ** 0.5 - 0.05)
                x1 = max(x1, rx1 + r - (r * r - dy * dy) ** 0.5 + 0.05)
        return (x0, y0, x1, self.plate_h - y0 + self.foil_wall_extra, r)

    @property
    def outer(self) -> tuple:
        x0, y0, x1, y1, rad = offset_rect(self.bore, self.housing_wall)
        return (x0, y0, x1, round(y1 + self.foil_pocket_d + 0.05, 4), rad)

    def foil_span(self) -> tuple:
        """(x0, z0, x1, z1) of the 20 x 40 mm J8 foil locator pocket on the dry +Y bore wall (>= 5 mm from GND metal)."""
        x0 = 15.0 if self.n_modules == 1 else 38.0
        z0 = 11.40
        return (x0, z0, x0 + self.foil_w, z0 + self.foil_z)

    def strain_relief_box(self) -> tuple:
        """Internal Cat6 zip-tie saddle boss on lid inner face between WetLink M10 port and J6."""
        rx0, ry0, rx1, _, _ = self.ring_inner
        cx, cy = (rx0 + rx1) / 2 - 28.2, ry0 + 3.5
        return (cx - 2.6, cy - 2.3, self.z_lid_flange - 5.5, cx + 2.6, cy + 2.3, self.z_lid_flange)

    def desiccant_box(self) -> tuple:
        """Slotted desiccant-pack cage on lid inner face in the open right-hand dry cavity past carrier."""
        _, _, rx1, _, _ = self.ring_inner
        return (rx1 - 6.8, 34.8, self.z_lid_flange - 17.5, rx1 - 0.6, 56.2, self.z_lid_flange)

    @property
    def empty_slot_spacer_h(self) -> float:
        """SUS304 post spacer height replacing an unpopulated RX module stack under carrier-128."""
        return round(self.z_car - self.z_mod, 4)

    @property
    def spigot(self) -> tuple:
        return offset_rect(self.bore, -self.bore_clr)

    @property
    def groove_bottom(self) -> tuple:
        return offset_rect(self.bore, -self.gland_l)

    @property
    def ring_inner(self) -> tuple:
        return offset_rect(self.groove_bottom, -self.frame_wall)

    @property
    def spigot_len(self) -> float:
        return self.screw_zone + self.oring_groove_w + self.gland_land

    # ---- Z stack
    @property
    def z_front(self) -> float:
        return -self.lip_t

    @property
    def z_car(self) -> float:
        return max(self.z_adc + self.adc_t + self.stacker_h, self.z_bar_top + 3.0)

    @property
    def z_adc(self) -> float:
        """Bottom of the per-module ADC board: on the lower standoff row (the front ↔ ADC B2B stack height)."""
        return self.z_mod + self.mod_t + self.standoff_h

    @property
    def z_bar0(self) -> float:
        """Bottom of the module bar stack: on the upper standoffs (metal bars) or directly on the ADC board (ladder)."""
        return self.z_adc + self.adc_t + (self.standoff_h if self.stiff_material != "asa" else 0.0)

    @property
    def z_tx_bar0(self) -> float:
        """The TX board has no second board: its bar sits on one standoff row."""
        return self.z_mod + self.mod_t + self.standoff_h

    @property
    def z_bar_top(self) -> float:
        layers = self.stiff_layers if self.stiff_material != "asa" else 1
        return self.z_bar0 + layers * self.stiff_t

    def standoffs(self, k: int) -> list:
        """Standoffs under each bar: at the rib lines, board centre, and at the posts."""
        c = self.slot_centre(k)
        ys = self.rib_lines() + [self.plate_h / 2, -self.post_y, self.plate_h + self.post_y]
        return [(c + s * self.post_dx, y) for s in (-1, 1) for y in ys]

    def adc_standoffs(self, k: int) -> list:
        """Inner standoff axes (rib lines + board centre) that clamp the trimmed ADC board."""
        c = self.slot_centre(k)
        return [(c + s * self.post_dx, y) for s in (-1, 1) for y in self.rib_lines() + [self.plate_h / 2]]

    def tx_standoffs(self) -> list:
        """TX standoffs: 2 at posts + 2 at rib lines + 1 at board centre (SMT on B.Cu; F.Cu TX1 separated by 1.6 mm FR4)."""
        cx = self.tx_x0 + self.tx_w / 2
        ys = self.rib_lines() + [self.plate_h / 2]
        return [(cx + self.tx_standoff_dx, y) for y in ys] + [(cx, -self.post_y), (cx, self.plate_h + self.post_y)]

    @property
    def z_i5_top(self) -> float:
        return self.z_car + self.car_t + self.socket_h + self.i5_t + self.i5_parts_h

    @property
    def z_lid_spigot(self) -> float:
        return self.z_lid_flange - self.spigot_len

    @property
    def z_lid_flange(self) -> float:
        """Shell rear face = lid inner face."""
        return max(self.z_i5_top + self.lid_clr, self.z_car + self.car_t + 0.5 + self.spigot_len)

    @property
    def flange_t(self) -> float:
        return self.lid_t

    @property
    def gland_tol(self) -> float:
        """Position error of one gland surface (radial): half the part tolerance."""
        return self.proc["tol_abs"] / 2

    @property
    def rib_h(self) -> float:
        return self.z_mod - self.plate_t - self.pad_t

    @property
    def rib_bond(self) -> float:
        return self.pad_t

    def rib_lines(self) -> list:
        return [self.border] + self.kerf_rows_y() + [self.plate_h - self.border]

    def rib_span(self, k: int) -> tuple:
        """Ribs stop at the module board's edges (no overhang past the board)."""
        return self.mod_x0(k) + self.rib_end_clr, self.mod_x0(k) + self.mod_w - self.rib_end_clr


def offset_rect(r: tuple, d: float) -> tuple:
    x0, y0, x1, y1, rad = r
    return (x0 - d, y0 - d, x1 + d, y1 + d, rad + d)


PRINTED = {"rib_material": "asa", "rib_h_tol": 0.1, "stiff_material": "asa", "stiff_w": 14.0, "stiff_t": 14.0,
           "stiff_layers": 1,
           "pad_t": 0.8, "pad_z": 0.3, "pad_e": 6.0, "pad_tol": 0.05, "frame_process": "fdm-asa"}


def for_channels(channels: int, **kw) -> Params:
    kw.setdefault("frame_process", DEFAULT_PROCESS.get(channels, "fdm-petg"))
    return replace(Params(), channels=channels, **kw)
