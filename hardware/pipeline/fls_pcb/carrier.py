"""ECP5 Carrier PCB schematic netlist for 32-ch (1-slot) and 128-ch (1..4-slot modular) heads."""

from .circuit import Circuit
from .layout import to_carrier

HV_NETS = ("+HV", "-HV", "HV_SECP", "HV_SECN", "HV_GP", "HV_GN", "HV_BLP_M", "HV_BLN_M",
           "HV_LED_M", "HV_LED_A", "HV_OVP_MP", "HV_OVP_MN", "TX_DRV", "TX_DMID", "TX_TUNE", "TX1_HV")

CARRIER_PWR_NETS = ("+12V_POE", "+12V_RAW", "POE_RAW_P", "POE_RAW_N", "+5V", "+5V_FILT", "+5V_ANA",
                    *(f"+5V_ANA_S{s}" for s in range(1, 5)), "+3V3", "+3V3_CLK", "+10V_DRV",
                    "VCM_OUT", *(f"VCM_S{s}" for s in range(1, 5)), "VREF_2V5", "TX_RTN")

QUIET_NETS = ("TCXO_16M", "FPGA_CLK16M", "CLK_8M192", "LO_S0_SYNC", "LO_S1_SYNC", "VREF_2V5", "VREF_FILT",
              "VCM_BUF", "VCM_OUT", *(f"VCM_S{s}" for s in range(1, 5)), "+5V_ANA",
              *(f"+5V_ANA_S{s}" for s in range(1, 5)), "+3V3_CLK", "SUB_PAD", "SUB_IN",
              *(f"S{s}_{k}{sfx}" for s in range(1, 5) for k in ("CLK_IN", "LO_S0", "LO_S1") for sfx in ("", "_DRV")))


def _j1_pin_nets(slot_idx: int, rows: int = 1, multi: bool = False) -> list:
    s = slot_idx + 1
    row_ctrl = ["ROW_A_EN", "ROW_C_EN"] if rows > 1 else []
    vcm_net = f"VCM_S{s}" if multi else "VCM_OUT"
    ana_net = f"+5V_ANA_S{s}" if multi else "+5V_ANA"
    bot = ([f"S{s}_DOUT{n}" for n in (7, 5, 3, 1)]
           + [f"S{s}_CS", f"S{s}_DRDY", *row_ctrl, "CAL_PULSE", "I2C_SCL", f"S{s}_SDA", vcm_net, ana_net, "+3V3"])
    top = ([f"S{s}_DOUT{n}" for n in (0, 2, 4, 6)]
           + [f"S{s}_SCLK", "SPI_DIN", f"S{s}_SYNC", f"S{s}_CLK_IN", f"S{s}_LO_S0", f"S{s}_LO_S1"])

    def pack(sigs):
        row = ["GND"] * 25
        for i, sig in enumerate(sigs):
            row[int((i + 0.5) * 25 / len(sigs))] = sig
        return row

    return pack(bot) + pack(top)


def _sodimm_gpio_pool() -> list:
    """Verified Colorlight i9 v7.2 / i5 v7.0 LVCMOS33 SODIMM pins left->right (excludes Pin 41, NC, PCLKT 89/91)."""
    nc = {41, 43, 45, 47, 53, 55, 56, 84, 86, 89, 91, 105, 106, 107, 108, 157, 158}
    return [p for p in range(42, 157) if p not in nc]


def carrier_circuit(p) -> Circuit:
    c = Circuit("carrier" if p.channels == 32 else f"carrier-{p.channels}")
    n_mod = p.n_modules
    multi = n_mod > 1
    for k in range(n_mod):
        s = k + 1
        jref = f"J{s}"
        c.add(jref, "b2b_50_mate", "F", f"slot{k}", to_carrier(p, p.slot_centre(k), p.plate_h / 2))
        for idx, net in enumerate(_j1_pin_nets(k, p.rows, multi=multi)):
            c.connect(net, (jref, str(idx + 1)))
        # Per-slot EEPROM SDA pull-up (ACK=present, NACK=empty/skipped) + DRDY pull-up (prevents float on empty slots)
        c.passive(f"R{150 + k}", "r0402", "F", f"slot{k}", f"S{s}_SDA", "+3V3")
        if multi:
            c.passive(f"R{160 + k}", "r0402", "F", f"slot{k}", f"S{s}_DRDY", "+3V3")
        ana_net = f"+5V_ANA_S{s}" if multi else "+5V_ANA"
        c.passive(f"C{150 + 2 * k}", "c0402", "F", f"slot{k}", ana_net, "GND")
        c.passive(f"C{151 + 2 * k}", "c0402", "F", f"slot{k}", "+3V3", "GND")

    scx, _, sy_sock = p.sodimm_xy
    c.add("J5", "sodimm_200", "B", "sodimm", to_carrier(p, scx, sy_sock))
    for pin in ("2", "4", "6", "8", "10", "12"):
        c.connect("+5V", ("J5", pin))
    for pin in ("1", "3", "5", "7", "9", "11", "39", "40", "55", "56", "105", "106", "107", "108",
                "157", "158", "199", "200", "MP1", "MP2"):
        c.connect("GND", ("J5", pin))
    for p_pin, n_pin, idx in (("16", "18", 0), ("24", "22", 1), ("28", "30", 2), ("36", "34", 3)):
        c.connect(f"ETH_D{idx}_P", ("J5", p_pin))
        c.connect(f"ETH_D{idx}_N", ("J5", n_pin))
    c.connect("FPGA_CLK16M", ("J5", "89"))
    c.connect("SUB_OSC", ("J5", "91"))
    c.passive("C500", "c0603", "B", "sodimm", "+5V", "GND")
    for i in range(3):
        c.passive(f"C{501 + i}", "c0402", "B", "sodimm", "+5V", "GND")

    dq_balls = ("D3", "D2", "C4", "D4", "D5", "E3", "E2", "E1")
    for idx, cs_net in enumerate(("HR_CS0_N", "HR_CS1_N")):
        u = c.add(f"U{20 + idx}", "bga24_6x8", "B", "hyperram")
        c.connect("+3V3", (u, "B4"), (u, "D1"), (u, "E4"))
        c.connect("GND", (u, "B3"), (u, "C1"), (u, "E5"))
        c.connect(cs_net, (u, "A3")); c.connect("HR_RST_N", (u, "A4"))
        c.connect("HR_CK", (u, "B2")); c.connect("HR_RWDS", (u, "C3"))
        for bit, ball in enumerate(dq_balls):
            c.connect(f"HR_DQ{bit}", (u, ball))
        c.passive(f"R{200 + idx}", "r0402", "B", "hyperram", cs_net, "+3V3")
        c.passive(f"C{201 + 2 * idx}", "c0402", "B", "hyperram", "+3V3", "GND")
        c.passive(f"C{202 + 2 * idx}", "c0603", "B", "hyperram", "+3V3", "GND")
    c.passive("R202", "r0402", "B", "hyperram", "HR_RST_N", "+3V3")
    c.passive("C200", "c0402", "B", "hyperram", "HR_RST_N", "GND")
    c.passive("R203", "r0402", "B", "hyperram", "HR_CK_FPGA", "HR_CK")

    hr_sigs = ["HR_CS0_N", "HR_CS1_N", "HR_CK_FPGA", "HR_RWDS", *[f"HR_DQ{b}" for b in range(8)]]
    pool = _sodimm_gpio_pool()
    hr_pins = [p_ for p_ in pool if (64 <= p_ <= 78 if multi else 57 <= p_ <= 72)][:len(hr_sigs)]
    for sig, pin_no in zip(hr_sigs, hr_pins):
        c.connect(sig, ("J5", str(pin_no)))
    rem_pool = [p_ for p_ in pool if p_ not in set(hr_pins)]
    if not multi:
        other_sigs = [
            "BUCK_SYNC_2M", *[f"S1_DOUT{d}" for d in range(8)], "S1_CS", "S1_DRDY", "S1_SDA",
            "SPI_DIN", "I2C_SCL", "CAL_DRV", "LO_S0_FPGA", "LO_S1_FPGA", "SCLK_FPGA", "SYNC_FPGA",
            "SENS_SDA", "IMU_INT1", "IMU_CLK32K", "MAG_INT", "HK_ALRT", "HUM_INT", "HV_TRIP_N", "HV_BST_EN", "TX_INA", "TX_INB",
        ]
    else:
        c.passive("R164", "r0402", "B", "sodimm", "SPI_DIN_FPGA", "SPI_DIN")
        def _slot_sigs(s: int) -> list:
            return [*[f"S{s}_DOUT{d}" for d in range(8)], f"S{s}_CS", f"S{s}_DRDY", f"S{s}_SDA", f"S{s}_CLK_EN_N"]
        # Ordered left->right in x_kicad (HV/J4 -> Sens/J3 -> Clk/Mid -> Pwr/J2 -> J1) to eliminate cross-board weaves
        other_sigs = ["HV_TRIP_N", "HV_BST_EN", "TX_INA", "TX_INB", *_slot_sigs(4),
                      "SENS_SDA", "IMU_INT1", "IMU_CLK32K", "MAG_INT", "HK_ALRT", "HUM_INT", *_slot_sigs(3),
                      "LO_S0_FPGA", "LO_S1_FPGA", "SCLK_FPGA", "SYNC_FPGA", "SPI_DIN_FPGA", "CAL_DRV", "I2C_SCL",
                      "BUCK_SYNC_2M", *_slot_sigs(2), *_slot_sigs(1)]
    assert len(other_sigs) <= len(rem_pool)
    for i, sig in enumerate(other_sigs):
        c.connect(sig, ("J5", str(rem_pool[int(round(i * (len(rem_pool) - 1) / (len(other_sigs) - 1)))])))

    c.add("U30", "sot23_5", "F", "clk")
    c.connect("+5V", ("U30", "1"), ("U30", "3")); c.connect("GND", ("U30", "2")); c.connect("+3V3_CLK", ("U30", "5"))
    c.passive("C300", "c0402", "F", "clk", "+5V", "GND")
    c.passive("C301", "c0402", "F", "clk", "+3V3_CLK", "GND")

    c.add("Y1", "tcxo_3225", "F", "clk")
    c.connect("+3V3_CLK", ("Y1", "1"), ("Y1", "4")); c.connect("GND", ("Y1", "2")); c.connect("TCXO_16M", ("Y1", "3"))
    c.passive("C302", "c0402", "F", "clk", "+3V3_CLK", "GND")
    c.passive("R300", "r0402", "F", "clk", "TCXO_16M", "FPGA_CLK16M")

    c.add("U31", "tssop14", "F", "clk")
    c.connect("+3V3_CLK", ("U31", "1"), ("U31", "4"), ("U31", "10"), ("U31", "13"), ("U31", "14"))
    c.connect("GND", ("U31", "7")); c.connect("TCXO_16M", ("U31", "3"), ("U31", "11"))
    c.connect("CLK8M_BAR", ("U31", "2"), ("U31", "6")); c.connect("CLK_8M192", ("U31", "5"))
    c.connect("SYNC_FPGA", ("U31", "12")); c.connect("SYNC_SYNC", ("U31", "9"))
    c.passive("C303", "c0402", "F", "clk", "+3V3_CLK", "GND")

    c.add("U32", "tssop14", "F", "clk")
    c.connect("+3V3_CLK", ("U32", "1"), ("U32", "4"), ("U32", "10"), ("U32", "13"), ("U32", "14"))
    c.connect("GND", ("U32", "7")); c.connect("TCXO_16M", ("U32", "3"), ("U32", "11"))
    c.connect("LO_S0_FPGA", ("U32", "2")); c.connect("LO_S0_SYNC", ("U32", "5"))
    c.connect("LO_S1_FPGA", ("U32", "12")); c.connect("LO_S1_SYNC", ("U32", "9"))
    c.passive("C304", "c0402", "F", "clk", "+3V3_CLK", "GND")

    star_srcs = (("CLK_IN", "CLK_8M192"), ("LO_S0", "LO_S0_SYNC"), ("LO_S1", "LO_S1_SYNC"),
                 ("SCLK", "SCLK_FPGA"), ("SYNC", "SYNC_SYNC"))
    buf_chs = (("2", "3"), ("5", "6"), ("9", "8"), ("12", "11"))
    oe_pins = ("1", "4", "10", "13")
    if not multi:
        for b_idx in range(2):
            ub = c.add(f"U{33 + b_idx}", "tssop14", "F", "clk")
            c.connect("GND", *(tuple((ub, p_oe) for p_oe in ("1", "4", "7", "10", "13"))))
            c.connect("+3V3_CLK", (ub, "14"))
            c.passive(f"C{305 + b_idx}", "c0402", "F", "clk", "+3V3_CLK", "GND")
        for s_idx, (sname, src_net) in enumerate(star_srcs):
            ub = "U33" if s_idx < 4 else "U34"
            inp, outp = buf_chs[s_idx % 4]
            c.connect(src_net, (ub, inp)); c.connect(f"S1_{sname}_DRV", (ub, outp))
            c.passive(f"R{310 + s_idx}", "r0402", "F", "clk", f"S1_{sname}_DRV", f"S1_{sname}")
        for inp, _ in buf_chs[1:]:
            c.connect("GND", ("U34", inp))
    else:
        # Per-slot OE# gating (S1..S4_CLK_EN_N pulled high so empty slots stay silent Hi-Z; FPGA enables populated slots)
        for k in range(n_mod):
            c.passive(f"R{380 + k}", "r0402", "F", "clk", f"S{k + 1}_CLK_EN_N", "+3V3_CLK")
        for s_idx, (sname, src_net) in enumerate(star_srcs):
            ub = c.add(f"U{33 + s_idx}", "tssop14", "F", "clk")
            c.connect("GND", (ub, "7")); c.connect("+3V3_CLK", (ub, "14"))
            c.passive(f"C{305 + s_idx}", "c0402", "F", "clk", "+3V3_CLK", "GND")
            for k in range(n_mod):
                c.connect(f"S{k + 1}_CLK_EN_N", (ub, oe_pins[k]))
                inp, outp = buf_chs[k]
                drv = f"S{k + 1}_{sname}_DRV"
                c.connect(src_net, (ub, inp)); c.connect(drv, (ub, outp))
                c.passive(f"R{310 + 4 * s_idx + k}", "r0402", "F", "clk", drv, f"S{k + 1}_{sname}")

    c.add("U38", "sot23_3", "F", "vcm")
    u38_vdd = "+5V_ANA_S3" if multi else "+5V_ANA"
    c.connect(u38_vdd, ("U38", "1")); c.connect("VREF_2V5", ("U38", "2")); c.connect("GND", ("U38", "3"))
    c.passive("C330", "c0402", "F", "vcm", "VREF_2V5", "GND")
    c.passive("R334", "r0402", "F", "vcm", "VREF_2V5", "VREF_FILT")
    c.passive("C333", "c0402", "F", "vcm", "VREF_FILT", "GND")
    c.add("U39", "sot23_5", "F", "vcm")
    c.connect("VREF_FILT", ("U39", "3")); c.connect("GND", ("U39", "2")); c.connect(u38_vdd, ("U39", "5"))
    c.connect("VCM_BUF", ("U39", "1"), ("U39", "4"))
    c.passive("C331", "c0402", "F", "vcm", u38_vdd, "GND")
    if not multi:
        c.passive("R330", "r0402", "F", "vcm", "VCM_BUF", "VCM_OUT")
        c.passive("C332", "c0603", "F", "vcm", "VCM_OUT", "GND")
    else:
        for k in range(n_mod):
            r_iso = "R330" if k == 0 else f"R{334 + k}"
            c_vcm = "C332" if k == 0 else f"C{334 + k}"
            c.passive(r_iso, "r0402", "F", "vcm", "VCM_BUF", f"VCM_S{k + 1}")
            c.passive(c_vcm, "c0603", "F", f"slot{k}", f"VCM_S{k + 1}", "GND")
    c.passive("R331", "r0402", "F", "vcm", "CAL_DRV", "CAL_PULSE")
    c.passive("R332", "r0402", "F", "vcm", "CAL_PULSE", "GND")
    c.passive("R333", "r0402", "F", "vcm", "I2C_SCL", "+3V3")

    c.add("J6", "hdr_2x4", "B", "eth")
    c.add("T1", "eth_xfmr_24", "B", "eth")
    for idx, ((jp, jn), (tp, tn), ct, (pp, pn), pct) in enumerate((
        (("1", "2"), ("24", "23"), "22", ("1", "2"), "3"),
        (("3", "4"), ("21", "20"), "19", ("4", "5"), "6"),
        (("5", "6"), ("18", "17"), "16", ("7", "8"), "9"),
        (("7", "8"), ("15", "14"), "13", ("10", "11"), "12"),
    )):
        c.connect(f"CAT_D{idx}_P", ("J6", jp), ("T1", tp))
        c.connect(f"CAT_D{idx}_N", ("J6", jn), ("T1", tn))
        c.connect(f"ETH_D{idx}_P", ("T1", pp)); c.connect(f"ETH_D{idx}_N", ("T1", pn))
        c.connect(f"ETH_CT{idx}", ("T1", pct))
        c.passive(f"C{401 + idx}", "c0402", "B", "eth", f"ETH_CT{idx}", "GND")
        if idx < 2:
            c.connect(f"TCT{idx}", ("T1", ct))
            c.passive(f"R{400 + idx}", "r0402", "B", "eth", f"TCT{idx}", "BOB_SMITH")
    c.passive("C400", "c1206", "B", "eth", "BOB_SMITH", "GND")
    c.connect("POE_RAW_P", ("T1", "16")); c.connect("POE_RAW_N", ("T1", "13"))
    c.passive("D400", "sod123", "B", "poe", "POE_RAW_P", "+12V_RAW")
    c.passive("D401", "sod123", "B", "poe", "POE_RAW_N", "+12V_RAW")
    c.passive("D402", "sod123", "B", "poe", "GND", "POE_RAW_P")
    c.passive("D403", "sod123", "B", "poe", "GND", "POE_RAW_N")
    c.passive("D404", "smb", "B", "poe", "GND", "+12V_RAW")
    c.passive("C405", "c1206", "B", "poe", "+12V_RAW", "GND")
    c.passive("L400", "ind_4x4", "B", "poe", "+12V_RAW", "+12V_POE")
    c.passive("C406", "c1206", "B", "poe", "+12V_POE", "GND")

    c.add("U40", "soic8_ep", "B", "pwr")
    c.connect("B5_BOOT", ("U40", "1")); c.connect("+12V_POE", ("U40", "2"), ("U40", "3"))
    c.connect("B5_SYNC", ("U40", "4")); c.connect("B5_FB", ("U40", "5")); c.connect("B5_SS", ("U40", "6"))
    c.connect("GND", ("U40", "7"), ("U40", "EP")); c.connect("B5_SW", ("U40", "8"))
    c.passive("C410", "c0402", "B", "pwr", "B5_BOOT", "B5_SW")
    c.passive("R408", "r0402", "B", "pwr", "B5_SYNC", "GND")
    c.passive("C408", "c0402", "B", "pwr", "BUCK_SYNC_2M", "B5_SYNC")
    c.passive("C409", "c0402", "B", "pwr", "B5_SS", "GND")
    c.passive("L401", "ind_4x4", "B", "pwr", "B5_SW", "+5V")
    c.passive("R410", "r0402", "B", "pwr", "+5V", "B5_FB")
    c.passive("R411", "r0402", "B", "pwr", "B5_FB", "GND")
    c.passive("C411", "c0603", "B", "pwr", "+12V_POE", "GND")
    c.passive("C412", "c0603", "B", "pwr", "+5V", "GND")

    # TPS7A2045PDBVR (300 mA max): 1 LDO on 32-ch; 4 per-slot LDOs (U42..U45, 98 mA/slot) on 128-ch for 1..4-slot scaling
    c.passive("L402", "r0603", "F", "vcm", "+5V", "+5V_FILT")
    c.passive("C419", "c0402", "F", "vcm", "+5V_FILT", "GND")
    if not multi:
        c.add("U42", "sot23_5", "F", "vcm")
        c.connect("+5V_FILT", ("U42", "1"), ("U42", "3")); c.connect("GND", ("U42", "2")); c.connect("+5V_ANA", ("U42", "5"))
        c.passive("C413", "c0603", "F", "vcm", "+5V_ANA", "GND")
    else:
        for k in range(n_mod):
            ul = c.add(f"U{42 + k}", "sot23_5", "F", f"slot{k}")
            ana_s = f"+5V_ANA_S{k + 1}"
            c.connect("+5V_FILT", (ul, "1"), (ul, "3")); c.connect("GND", (ul, "2")); c.connect(ana_s, (ul, "5"))
            c.passive("C413" if k == 0 else f"C{420 + k}", "c0603", "F", f"slot{k}", ana_s, "GND")
            c.passive(f"C{424 + k}", "c0402", "F", f"slot{k}", "+5V_FILT", "GND")

    c.add("U41", "soic8_ep", "B", "pwr")
    c.connect("B3_BOOT", ("U41", "1")); c.connect("+5V", ("U41", "2"), ("U41", "3"))
    c.connect("B3_SYNC", ("U41", "4")); c.connect("B3_FB", ("U41", "5")); c.connect("B3_SS", ("U41", "6"))
    c.connect("GND", ("U41", "7"), ("U41", "EP")); c.connect("B3_SW", ("U41", "8"))
    c.passive("C416", "c0402", "B", "pwr", "B3_BOOT", "B3_SW")
    c.passive("R414", "r0402", "B", "pwr", "B3_SYNC", "GND")
    c.passive("C417", "c0402", "B", "pwr", "BUCK_SYNC_2M", "B3_SYNC")
    c.passive("C418", "c0402", "B", "pwr", "B3_SS", "GND")
    c.passive("L403", "ind_4x4", "B", "pwr", "B3_SW", "+3V3")
    c.passive("R412", "r0402", "B", "pwr", "+3V3", "B3_FB")
    c.passive("R413", "r0402", "B", "pwr", "B3_FB", "GND")
    c.passive("C414", "c0603", "B", "pwr", "+5V", "GND")
    c.passive("C415", "c0603", "B", "pwr", "+3V3", "GND")

    c.add("U50", "lga14_25x3", "B", "sens")
    c.connect("+3V3", ("U50", "5"), ("U50", "8"), ("U50", "12"))
    c.connect("GND", ("U50", "1"), ("U50", "6"))
    c.connect("IMU_INT1", ("U50", "4")); c.connect("IMU_CLK32K", ("U50", "9"))
    c.connect("I2C_SCL", ("U50", "13")); c.connect("SENS_SDA", ("U50", "14"))
    c.passive("C510", "c0402", "B", "sens", "+3V3", "GND")
    c.passive("R500", "r0402", "B", "sens", "SENS_SDA", "+3V3")

    c.add("U51", "lga16_3x3", "B", "sens")
    c.connect("+3V3", ("U51", "2"), ("U51", "4"), ("U51", "13"))
    c.connect("GND", ("U51", "9"), ("U51", "11"))
    c.connect("I2C_SCL", ("U51", "1")); c.connect("SENS_SDA", ("U51", "16")); c.connect("MAG_INT", ("U51", "15"))
    c.connect("MAG_CAP", ("U51", "10"))
    c.passive("C511", "c0603", "B", "sens", "MAG_CAP", "GND")
    c.passive("C512", "c0402", "B", "sens", "+3V3", "GND")

    c.add("U52", "vssop10", "B", "sens")
    c.connect("GND", ("U52", "1"), ("U52", "3")); c.connect("HK_ALRT", ("U52", "2"))
    c.connect("HV_SNS_P", ("U52", "4")); c.connect("HV_SNS_N", ("U52", "5"))
    c.connect("TX_NTC_SNS", ("U52", "6")); c.connect("BEZEL_NTC_SNS", ("U52", "7"))
    c.connect("+3V3", ("U52", "8")); c.connect("SENS_SDA", ("U52", "9")); c.connect("I2C_SCL", ("U52", "10"))
    c.passive("C514", "c0402", "B", "sens", "+3V3", "GND")
    c.passive("R504", "r0402", "B", "sens", "HK_ALRT", "+3V3")

    # U54: TI HDC2080DMBR internal dry-cavity humidity & leak-detection sensor (I2C 0x40 + HUM_INT hardware alarm)
    c.add("U54", "wson6_3x3", "B", "sens"); c.connect("SENS_SDA", ("U54", "1")); c.connect("GND", ("U54", "2"), ("U54", "3"))
    c.connect("HUM_INT", ("U54", "4")); c.connect("+3V3", ("U54", "5")); c.connect("I2C_SCL", ("U54", "6"))
    c.passive("C517", "c0402", "B", "sens", "+3V3", "GND")

    c.add("J7", "jst_sh_2", "B", "ntc")
    c.connect("BEZEL_NTC_SNS", ("J7", "1")); c.connect("GND", ("J7", "2"))
    c.passive("R501", "r0402", "B", "ntc", "BEZEL_NTC_SNS", "+3V3")
    c.passive("C515", "c0402", "B", "ntc", "BEZEL_NTC_SNS", "GND")

    c.add("J8", "jst_sh_2", "B", "sub")
    c.connect("SUB_PAD", ("J8", "1")); c.connect("GND", ("J8", "2"))
    c.passive("R502", "r0402", "B", "sub", "SUB_PAD", "SUB_IN")
    c.add("D50", "sot23_3", "B", "sub")
    c.connect("GND", ("D50", "1")); c.connect("+3V3", ("D50", "2")); c.connect("SUB_IN", ("D50", "3"))
    c.add("U53", "sot23_5", "B", "sub")
    c.connect("SUB_IN", ("U53", "2")); c.connect("GND", ("U53", "3"))
    c.connect("SUB_OSC", ("U53", "4")); c.connect("+3V3", ("U53", "5"))
    c.passive("R503", "r0402", "B", "sub", "SUB_OSC", "SUB_IN")
    c.passive("C516", "c0402", "B", "sub", "+3V3", "GND")

    c.add("U60", "sot23_6", "B", "tx_lv")
    c.connect("HV_CTRL", ("U60", "1")); c.connect("GND", ("U60", "2"), ("U60", "6")); c.connect("+3V3", ("U60", "3"))
    c.connect("SENS_SDA", ("U60", "4")); c.connect("I2C_SCL", ("U60", "5"))
    c.passive("C600", "c0402", "B", "tx_lv", "+3V3", "GND")
    c.passive("R612", "r0402", "B", "tx_lv", "HV_CTRL", "BST_FB")
    c.passive("R613", "r0402", "B", "tx_lv", "HV_SNS_P", "BST_FB")

    c.add("U61", "soic8", "B", "tx_lv")
    c.connect("BST_PRI_SW", ("U61", "1")); c.connect("+12V_POE", ("U61", "2")); c.connect("BST_VCC", ("U61", "3"))
    c.connect("GND", ("U61", "4")); c.connect("BST_RT", ("U61", "5")); c.connect("BST_FB", ("U61", "6"))
    c.connect("BST_COMP", ("U61", "7")); c.connect("HV_HW_EN", ("U61", "8"))
    c.passive("C601", "c0603", "B", "tx_lv", "+12V_POE", "GND")
    c.passive("C603", "c0603", "B", "tx_lv", "BST_VCC", "GND")
    c.passive("R614", "r0402", "B", "tx_lv", "BST_RT", "GND")
    c.passive("C604", "c0402", "B", "tx_lv", "BST_COMP", "BST_FB")

    c.add("U62", "soic8", "B", "tx_lv")
    c.connect("HV_TRIP_N", ("U62", "1"), ("U62", "7"))
    c.connect("HV_SNS_P", ("U62", "2")); c.connect("VREF_2V5", ("U62", "3"))
    c.connect("GND", ("U62", "4")); c.connect("HV_SNS_N", ("U62", "5"))
    c.connect("HV_NEG_TH", ("U62", "6")); c.connect("+5V", ("U62", "8"))
    c.passive("R602", "r0402", "B", "tx_lv", "HV_SNS_P", "GND")
    c.passive("R605", "r0402", "B", "tx_lv", "HV_SNS_N", "VREF_2V5")
    c.passive("R610", "r0402", "B", "tx_lv", "VREF_2V5", "HV_NEG_TH")
    c.passive("R611", "r0402", "B", "tx_lv", "HV_NEG_TH", "GND")
    c.passive("R606", "r0402", "B", "tx_lv", "HV_TRIP_N", "+3V3")
    c.passive("R607", "r0402", "B", "tx_lv", "HV_BST_EN", "HV_HW_EN")
    c.passive("D606", "sod123", "B", "tx_lv", "HV_HW_EN", "HV_TRIP_N")
    c.passive("C602", "c0402", "B", "tx_lv", "+5V", "GND")

    c.add("U63", "sot23_5", "B", "tx_lv")
    c.connect("+12V_POE", ("U63", "1"), ("U63", "3")); c.connect("GND", ("U63", "2")); c.connect("+10V_DRV", ("U63", "5"))
    c.passive("C610", "c0402", "B", "tx_lv", "+12V_POE", "GND")
    c.passive("C611", "c0603", "B", "tx_lv", "+10V_DRV", "GND")

    c.add("U64", "qfn12_4x4", "B", "tx_lv")
    c.connect("TX_INA", ("U64", "1")); c.connect("TX_INB", ("U64", "3")); c.connect("HV_HW_EN", ("U64", "12"))
    c.connect("GND", ("U64", "2"), ("U64", "4"), ("U64", "5"), ("U64", "6"), ("U64", "EP"))
    c.connect("+10V_DRV", ("U64", "8"), ("U64", "10"), ("U64", "11"))
    c.connect("DRV_OUTB", ("U64", "7")); c.connect("DRV_OUTA", ("U64", "9"))
    c.passive("C612", "c0402", "B", "tx_lv", "+10V_DRV", "GND")
    c.passive("C613", "c0402", "B", "tx_lv", "+10V_DRV", "GND")
    c.passive("RT1", "r0402", "B", "tx_lv", "TX_NTC_SNS", "GND")
    c.passive("R608", "r0402", "B", "tx_lv", "TX_NTC_SNS", "+3V3")

    c.add("T2", "xfmr_hv_8", "B", "hv_fence")
    c.connect("+12V_POE", ("T2", "1"), ("T2", "2")); c.connect("BST_PRI_SW", ("T2", "3"), ("T2", "4"))
    c.connect("HV_SECP", ("T2", "8")); c.connect("TX_RTN", ("T2", "6"), ("T2", "7")); c.connect("HV_SECN", ("T2", "5"))
    c.passive("C620", "c1206", "B", "hv_fence", "DRV_OUTA", "HV_GP")
    c.passive("C621", "c1206", "F", "hv_fence", "DRV_OUTB", "HV_GN")
    c.passive("R600", "r1206", "F", "hv_fence", "HV_SNS_P", "HV_OVP_MP")
    c.passive("R603", "r1206", "F", "hv_fence", "HV_SNS_N", "HV_OVP_MN")
    c.passive("R609", "r1206", "F", "hv_fence", "GND", "TX_RTN")

    c.passive("D600", "sod123_hv", "F", "hv", "HV_SECP", "+HV")
    c.passive("D601", "sod123_hv", "F", "hv", "-HV", "HV_SECN")
    for i in range(3):
        c.passive(f"C{630 + i}", "c1812", "F", "hv", "+HV", "TX_RTN")
        c.passive(f"C{633 + i}", "c1812", "F", "hv", "-HV", "TX_RTN")
    c.passive("R601", "r1206", "F", "hv", "HV_OVP_MP", "+HV")
    c.passive("R604", "r1206", "F", "hv", "HV_OVP_MN", "-HV")
    c.passive("R640", "r1206", "F", "hv", "+HV", "HV_BLP_M")
    c.passive("R641", "r1206", "F", "hv", "HV_BLP_M", "TX_RTN")
    c.passive("R642", "r1206", "F", "hv", "-HV", "HV_BLN_M")
    c.passive("R643", "r1206", "F", "hv", "HV_BLN_M", "TX_RTN")
    c.passive("R644", "r1206", "F", "hv", "+HV", "HV_LED_M")
    c.passive("R645", "r1206", "F", "hv", "HV_LED_M", "HV_LED_A")
    c.passive("D610", "led0805", "B", "hv", "HV_LED_A", "TX_RTN")

    c.add("Q1", "sot223_hv", "B", "hv")
    c.connect("HV_GP", ("Q1", "1")); c.connect("TX_DRV", ("Q1", "2"), ("Q1", "4")); c.connect("+HV", ("Q1", "3"))
    c.passive("R650", "r1206", "B", "hv", "HV_GP", "+HV")
    c.passive("D602", "sod123_hv", "B", "hv", "HV_GP", "+HV")

    c.add("Q2", "sot223_hv", "F", "hv")
    c.connect("HV_GN", ("Q2", "1")); c.connect("TX_DRV", ("Q2", "2"), ("Q2", "4")); c.connect("-HV", ("Q2", "3"))
    c.passive("R651", "r1206", "F", "hv", "HV_GN", "-HV")
    c.passive("D603", "sod123_hv", "F", "hv", "-HV", "HV_GN")

    c.passive("R652", "r1206", "F", "hv", "TX_DRV", "TX_DMID")
    c.passive("R653", "r1206", "F", "hv", "TX_DMID", "TX_TUNE")
    c.passive("L602", "ind_6x6_hv", "B", "hv", "TX_TUNE", "TX1_HV")
    c.passive("D604", "sod123_hv", "F", "hv", "TX1_HV", "+HV")
    c.passive("D605", "sod123_hv", "F", "hv", "-HV", "TX1_HV")

    c.add("J10", "jst_xh_2", "B", "hv")
    c.connect("TX1_HV", ("J10", "1")); c.connect("TX_RTN", ("J10", "2"))
    return c
