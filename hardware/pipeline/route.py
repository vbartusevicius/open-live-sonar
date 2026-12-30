#!/usr/bin/env python3
"""KiCad side of routing (eda image): export the Specctra DSN, or import the router's SES and run the DRC.

    hardware/pipeline/route.sh tx-board [seconds]          # export → router → import + DRC
    docker compose run --rm -T eda "python3 hardware/pipeline/route.py export build/pcb/mimo-4x64/pocket-poe/pocket-poe.kicad_pcb"
    docker compose run --rm -T eda "python3 hardware/pipeline/route.py import build/pcb/mimo-4x64/pocket-poe/pocket-poe.kicad_pcb"
"""

import json
import re
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_score import score  # noqa: E402
from fls_pcb import ses as ses_io  # noqa: E402
from fls_pcb.nets import CARRIER_PWR_NETS, HV_NETS, QUIET_NETS  # noqa: E402
from fls_pcb.mimo_4x64 import MIMO_HVN_NETS, MIMO_HVP_NETS, MIMO_HVX_NETS  # noqa: E402


def _write_tune(tune: Path, net_names: set) -> None:
    groups = []
    if "A0_0" in net_names:
        groups.extend(f"group a_{ch}_{i} tolerance=0.5\n  A{ch}_{p}\n  A{ch}_{q}"
                      for ch in range(32) for i, (p, q) in enumerate(((0, 2), (1, 3))))
    if "S1_CLK_IN" in net_names:
        if "S4_CLK_IN" in net_names:
            for s in range(1, 5):
                nets = "\n  ".join(f"S{s}_{sig}" for sig in ("CLK_IN", "LO_S0", "LO_S1"))
                groups.append(f"group star_s{s} tolerance=1.0\n  {nets}")
        else:
            nets = "\n  ".join(f"S1_{sig}" for sig in ("CLK_IN", "LO_S0", "LO_S1", "SCLK", "SYNC"))
            groups.append(f"group star_s1 tolerance=2.0\n  {nets}")
        for idx in range(4):
            groups.append(f"group eth_d{idx} tolerance=0.5\n  ETH_D{idx}_P\n  ETH_D{idx}_N")
            groups.append(f"group cat_d{idx} tolerance=0.5\n  CAT_D{idx}_P\n  CAT_D{idx}_N")
    if groups:
        tune.write_text("\n".join(groups) + "\n", encoding="utf-8")
    else:
        tune.unlink(missing_ok=True)


def main() -> None:
    mode, src = sys.argv[1], Path(sys.argv[2])
    dsn, ses = src.with_suffix(".dsn"), src.with_suffix(".ses")
    board = pcbnew.LoadBoard(str(src))
    if mode == "export":
        ses.unlink(missing_ok=True)
        pcbnew.ExportSpecctraDSN(board, str(dsn))
        plane_layers = {board.GetLayerName(z.GetLayer()) for z in board.Zones()
                        if isinstance(z, pcbnew.ZONE) and not z.GetIsRuleArea()}
        txt = dsn.read_text(encoding="utf-8")
        for lname in plane_layers:
            txt = txt.replace(f"(layer {lname}\n      (type signal)", f"(layer {lname}\n      (type power)", 1)
        txt = txt.replace("(clearance 100)", "(clearance 103)").replace("(clearance 1000)", "(clearance 1030)")
        net_names = {n.GetNetname() for n in board.GetNetsByName().values()}
        hv = [n for n in HV_NETS if n in net_names]
        mimo_hv = [n for n in (*MIMO_HVP_NETS, *MIMO_HVN_NETS, *MIMO_HVX_NETS) if n in net_names]
        mclk = [n for n in ("TCXO_16M", "FPGA_CLK16M", "VREF_FILT")
                if n in net_names] if "S4_CLK_IN" not in net_names else []
        sclk = [n for n in ("S1_CLK_IN", "S1_LO_S0", "S1_LO_S1", "VCM_OUT")
                if n in net_names] if "S4_CLK_IN" not in net_names else []
        quiet = [n for n in ("CLKIN", "CLK_IN", "CLKIN_DRV", "SCLK", "SCLK_IN", "SCLK_DRV",
                             "LO_S0", "LO_S1", "LO_S0_IN", "LO_S1_IN", "LO_S0_DRV", "LO_S1_DRV", *QUIET_NETS)
                 if n in net_names and n not in mclk]
        hi_cur = [n for n in ("BAT_B1", "BAT_B2", "BAT_B3", "VBUS_F", "VBUS_PRE", "VBUS_SW",
                              "B5_SW", "+5V_TR", "POE_F", "POE_SH", "POE_PLUS") if n in net_names]
        qfn_cur = [n for n in ("VBUS_IN", "VBAT_4S", "VSYS_NVDC", "CHG_SW1", "CHG_SW2", "CHG_PMID") if n in net_names]
        poe_pair = [n for n in ("CAT_D2_P", "CAT_D2_N", "CAT_D3_P", "CAT_D3_N") if n in net_names]
        pwr = [n for n in ("+5VA", "+5V_IN", "+3V3", "+3V3_IN", "AVDD", "DVDD", "VCM", "VCM_IN", *CARRIER_PWR_NETS)
               if n in net_names and n not in quiet and n not in mclk and n not in hi_cur and n not in qfn_cur]
        special = set(hv + mimo_hv + hi_cur + qfn_cur + poe_pair + pwr + quiet + mclk)
        if special:
            def _strip(m):
                toks = [t for t in m.group(1).split() if t not in special and t.strip('"') not in special]
                return f"(class kicad_default {' '.join(toks)}\n      (circuit"
            txt = re.sub(r"\(class kicad_default\s+([\s\S]*?)\n\s*\(circuit", _strip, txt, count=1)
        cls = ""
        if hv:
            q_hv = " ".join(f'"{n}"' if any(c in n for c in "+-") else n for n in hv)
            cls += f'    (class HV {q_hv}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n      (rule (width 250) (clearance 1045)))\n'
        if mimo_hv:
            # Voltage-difference classes mirroring the KiCad .kicad_dru / netclass matrix.
            # KiCad exports the three netclasses as "HVP,Default" etc. with the 1250 um fallback;
            # patch their rule blocks to add the class-to-class clearances:
            #   intra-domain (G_Px<->HV_POS, G_Nx<->HV_NEG): 200 um  (|dV| <= ~25 V, VZGS)
            #   HV vs non-HV (GND/logic/12 V):                 1000 um (<= ~95 V, B2 51-100 = 0.6)
            #   cross-domain HV (incl. MIMO_TX*):              1250 um (<= ~190 V, B2 151-250 = 1.25)
            # Pad<->pad is fixed geometry (hv_term 0.2 mm zone lives in the courtyards).
            _patch = {
                "HVP": "(clearance 1250) (clearance 200 (type HVP_HVP))"
                       " (clearance 1250 (type HVP_HVN)) (clearance 1250 (type HVP_HVX))",
                "HVN": "(clearance 1250) (clearance 200 (type HVN_HVN))"
                       " (clearance 1250 (type HVN_HVP)) (clearance 1250 (type HVN_HVX))",
                "HVX": "(clearance 1250) (clearance 1250 (type HVX_HVX))"
                       " (clearance 1250 (type HVX_HVP)) (clearance 1250 (type HVX_HVN))",
            }
            for cname, rule in _patch.items():
                start = txt.find(f"(class {cname},Default")
                assert start >= 0, f"{cname},Default class missing from DSN"
                # Rename the class to a plain name so the (type A_B) pair keys resolve:
                # Specctra class-pair types are "<class>_<class>", and "HVP,Default" would
                # never equal the "HVP_HVP" type written below.
                txt = txt.replace(f"(class {cname},Default", f"(class {cname}", 1)
                rule_at = txt.find("(rule", start)
                assert rule_at >= 0, f"{cname},Default rule block missing from DSN"
                txt = txt[:rule_at + 5] + f" {rule}" + txt[rule_at + 5:]
        if hi_cur:
            q_hc = " ".join(f'"{n}"' if any(c in n for c in "+-") else n for n in hi_cur)
            cls += (f'    (class HighCurrent {q_hc}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n'
                    f'      (rule (width 700) (clearance 140) (clearance 103 (type wire_smd)) (clearance 103 (type via_smd))))\n')
        if qfn_cur:
            q_qc = " ".join(f'"{n}"' if any(c in n for c in "+-") else n for n in qfn_cur)
            cls += (f'    (class QfnPower {q_qc}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n'
                    f'      (rule (width 420) (clearance 120) (clearance 103 (type wire_smd)) (clearance 103 (type via_smd))))\n')
        if poe_pair:
            cls += (f'    (class PoEPair {" ".join(poe_pair)}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n'
                    f'      (rule (width 320) (clearance 120) (clearance 103 (type wire_smd))))\n')
        if pwr:
            q_pwr = " ".join(f'"{n}"' if any(c in n for c in "+-") else n for n in pwr)
            cls += f'    (class Power {q_pwr}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n      (rule (width 240) (clearance 103)))\n'
        if mclk:
            cls += (f'    (class ClkMaster {" ".join(mclk)}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n'
                    f'      (rule (width 130) (clearance 235) (clearance 103 (type wire_smd))'
                    f' (clearance 103 (type smd_smd)) (clearance 103 (type via_smd))))\n')
        if sclk:
            cls += (f'    (class ClkSlot {" ".join(sclk)}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n'
                    f'      (rule (width 130) (clearance 190) (clearance 103 (type wire_smd))'
                    f' (clearance 103 (type smd_smd)) (clearance 103 (type via_smd))))\n')
        if quiet:
            q_qt = " ".join(f'"{n}"' if any(c in n for c in "+-") else n for n in quiet)
            cls += f'    (class Quiet {q_qt}\n      (circuit (use_via "Via[0-3]_400:200_um"))\n      (rule (width 130) (clearance 103) (clearance 250 (type wire_wire))))\n'
        if cls:
            txt = txt.replace("  (network\n", f"  (network\n{cls}", 1)
        dsn.write_text(txt, encoding="utf-8")
        _write_tune(src.with_suffix(".tune"), net_names)
        print(dsn)
        return
    if not ses.exists():
        sys.exit(f"no session file {ses}; see {src.with_name(src.stem + '-route.log')}")
    print(ses_io.load(board, str(ses)))
    out = src.with_name(src.stem + "-routed.kicad_pcb")
    for ext in (".kicad_pro", ".kicad_prl", ".kicad_dru"):
        p = src.with_suffix(ext)
        dst = out.with_suffix(ext)
        if p.exists():
            dst.write_bytes(p.read_bytes())
        else:
            dst.unlink(missing_ok=True)
    board.Save(str(out))
    del board
    result = score(out)
    out.with_suffix(".score.json").write_text(json.dumps(result, indent=1))
    print(out, result)


if __name__ == "__main__":
    main()
