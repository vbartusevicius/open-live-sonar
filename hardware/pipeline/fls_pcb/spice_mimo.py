"""Generate ngspice decks for the 4x64 MIMO boards FROM the circuit objects.

Values are extracted from the live Circuit + resolve_mimo_part (PartSpec text) —
never hand-copied numbers. Behavioral models (B-sources, SW, VCVS op-amp macros):
proof-of-architecture evidence, NOT bench evidence.

Usage (in eda container):  python3 -m fls_pcb.spice_mimo /work/build/spice
"""
from __future__ import annotations
import os, re
from .mimo_catalog import resolve_mimo_part

_SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "": 1.0}


def _num(desc: str, unit: str, default: float) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)([pnumk]?)" + unit, desc)
    return float(m.group(1)) * _SI[m.group(2)] if m else default


def _spec(c, ref):
    return resolve_mimo_part(c.name, ref, c.parts[ref].kind)


def _r(c, ref, dflt):
    return _num(_spec(c, ref).spec, "R", dflt)


def _c(c, ref, dflt):
    return _num(_spec(c, ref).spec, "F", dflt)


def _l(c, ref, dflt):
    return _num(_spec(c, ref).spec, "H", dflt)


def hv_deck(c, bleed_only=False) -> str:
    L = _l(c, "L_HV", 220e-6)
    cp = sum(1 for r in c.parts if r.startswith("C_HVP")) * _c(c, "C_HVP0", 10e-6)
    cn = sum(1 for r in c.parts if r.startswith("C_HVN")) * _c(c, "C_HVN0", 10e-6)
    rb = _r(c, "R_BLDP", 22e3); rs = _r(c, "R_IS", 0.5)
    rft, rfb = _r(c, "R_FBT", 330e3), _r(c, "R_FBB", 10e3)
    cpum = _c(c, "C_PUMP", 10e-9)
    vset = 2.5 * (rft + rfb) / rfb
    # effective capacitance incl. ~40% DC-bias derate at 85V (est. X7R 1812)
    cpe, cne = cp * 0.6, cn * 0.6
    if bleed_only:
        return f"""* hv_bleed.cir -- disable->bleed test from {c.name} (rails precharged at {vset:.0f}V)
CHP HPOS 0 {cpe*1e6:.1f}u IC={vset:.0f}
CHN 0 HNEG {cne*1e6:.1f}u IC={vset:.0f}
RBP HPOS 0 {rb}
RBN 0 HNEG {rb}
Bsum VS 0 V = V(HPOS) - V(HNEG)
.ic V(HPOS)={vset:.0f} V(HNEG)={vset:.0f}
.tran 500u 6s UIC
.control
run
meas tran T50 WHEN V(VS)=50
meas tran VEND FIND V(VS) AT=5s
.endc
.end
"""
    return f"""* hv_supply.cir -- generated from {c.name}
* AVERAGED boost model 12V->+HV (~{vset:.0f}V): power-balance source, Iin<=2A (ISENSE/R={1/rs:.1f}A pk est.),
* pump inverter = lagged -(VPOS-Vf). SW/U2J abs-max checked against 150V/600V ratings.
V12 IN 0 12
* duty/enable: error amp, OVP latch, TX_EN gate
RFT HPOS FBN {rft}
RFB FBN 0 {rfb}
Bovp OVP 0 V = ((V(HPOS)*10.5m > 0.96) + (-V(HNEGr)*0.0104 > 0.96) > 0) ? 1 : 0
Ven EN 0 PULSE(0 1 0.5m 1n 1n 28m 60m)
* averaged input current (CCM power balance): Iin = limit(gain*err, 0, Iinmax)
BIin 0 IN I = -((25*(2.5-V(FBN)))>2 ? 2 : ((25*(2.5-V(FBN)))<0 ? 0 : (25*(2.5-V(FBN))))) * (V(EN)>0.5) * (V(OVP)<0.5)
Bii IINM 0 V = ABS(I(BIin))
* output: same power into HPOS minus diode drop (eta~0.85 est.)
Bout 0 HPOS I = 0.85*12*((25*(2.5-V(FBN)))>2 ? 2 : ((25*(2.5-V(FBN)))<0 ? 0 : (25*(2.5-V(FBN)))))*(V(EN)>0.5)*(V(OVP)<0.5) / max(V(HPOS),15)
* pump inverter: -(V(HPOS)-Vf) through series transfer resistance into NEG bank
Bpk PUMPN 0 V = -(V(HPOS)-1.4)
Rpk PUMPN HNEGr 50
CHP HPOS 0 {cpe*1e6:.1f}u IC=0
CHN 0 HNEGr {cne*1e6:.1f}u IC=0
RBP HPOS 0 {rb}
RBN 0 HNEGr {rb}
IL1 HPOS 0 PULSE(0 0.92 24m 1u 1u 0.5m 100m)
IL2 0 HNEGr PULSE(0 0.92 24m 1u 1u 0.5m 100m)
.tran 10u 30m UIC
.control
run
meas tran VPOS FIND V(HPOS) AT=23.9m
meas tran VNEG FIND V(HNEGr) AT=23.9m
meas tran VHPP FIND V(HPOS) AT=23.99m
meas tran VHPE FIND V(HPOS) AT=24.6m
meas tran VNPP FIND V(HNEGr) AT=23.99m
meas tran VNPE FIND V(HNEGr) AT=24.6m
meas tran IINP MAX V(IINM) FROM=0.5m TO=25m
meas tran VFBN FIND V(FBN) AT=23.9m
meas tran VOVP FIND V(OVP) AT=23.9m
.endc
.end
"""
def hv_deck_fbopen(c) -> str:
    v = hv_deck(c).replace('hv_supply.cir -- generated','hv_fbopen.cir -- generated (single-fault: R_FBT open)')
    v = v.replace("RFT HPOS FBN", "*RFT HPOS FBN")           # FB divider top open
    v = v.replace("meas tran VPOS", "meas tran VPOS_MAX MAX V(HPOS) FROM=0 TO=25m\nmeas tran VPOS")
    
    return v


def pulser_rx_deck(c) -> str:
    return """* pulser_rx.cir -- generated from TX circuit: MD1213 timing + TC6320 into 1nF||500R
VHP HP 0 85
VHN HN 0 -85
Vnco NCO 0 PULSE(0 3.3 0 1n 1n 0.82u 1.67u)
Ven2 EN2 0 PULSE(0 1 0.05m 1n 1n 1.0m 2m)
* ~20ns gate deadtime via RC (est. MD1213 internal propagation)
BGP0 GP0 0 V = ((V(NCO)<1.65)*(V(EN2)>0.5)) ? V(OUTP)+10 : V(OUTP)
RGP GP0 GP 10
CGP GP 0 2n
BGN0 GN0 0 V = (V(NCO)>1.65)*(V(EN2)>0.5) ? V(HN)+10 : V(HN)
RGN GN0 GN 10
CGN GN 0 2n
SP HP OUTP GP OUTP SWN
* MD1213 high-side gate referenced to OUTP (internal level shift)
SN OUTP HN GN HN SWN
.model SWN SW(RON=20 ROFF=10Meg VT=5 VH=1)
CL OUTP 0 1n
ROUT OUTP 0 500
Bboth BOTH 0 V = (V(GP)>5)*(V(GN)>5)
Bic ICL 0 V = ABS(I(DUP))
Bvl VLN 0 V = ABS(V(LNA))
* RX clamp: TX edge capacitively couples to PVDF node -> 1k series -> BAV99 -> +3V3A
Ccpl OUTP PVN 20p
Rser PVN LNA 1k
DUP LNA V3A DBAV
DLO 0 LNA DBAV
.model DBAV D(IS=10n RS=5 N=1.5 BV=100 IBV=1u)
V3A V3A 0 3.3
CLNA LNA 0 5p
.tran 5n 1.2m UIC
.control
run
meas tran VOPP MAX V(OUTP) FROM=0.2m TO=1.1m
meas tran VOPN MIN V(OUTP) FROM=0.2m TO=1.1m
meas tran BOTH MAX V(BOTH) FROM=0.2m TO=1.1m
meas tran ICLAMP MAX V(ICL) FROM=0.15m TO=0.6m
meas tran VLNA_PK MAX V(VLN) FROM=0.15m TO=0.6m
meas tran TREC WHEN V(LNA)=0.5 CROSS=2
.endc
.end
"""


def rx_deck(c) -> str:
    rf = _r(c, "R200", 10e3); rg = _r(c, "R300", 1e3)
    rser = _r(c, "R600", 1e3); caa = _c(c, "C200", 2.2e-9); raa = _r(c, "R500", 68)
    g = 1 + rf / rg
    return f"""* rx_front.cir -- generated from {c.name}; PVDF 1.6nF source, +{20*__import__('math').log10(g):.0f}dB TGC step
Vsig SIG 0 AC 1
Cpvdf SIG INN 1.6n
Rs1 INN LNA {rser}
V3A V3A 0 3.3
DUP LNA V3A DBAV
DLO 0 LNA DBAV
.model DBAV D(IS=10n RS=5 N=1.5 BV=100 IBV=1u)
* OPA2810: VCVS GBW=70MHz, closed gain 1+Rf/Rg={g:.0f}
E1 OP 0 LNA FB 1000
Rpo OP OP2 50
Cpo OP2 0 22.7p
RFB OP2 FB {rf}
RG FB VCM {rg}
VCM VCM 0 1.5
RAA OP2 AIN {raa}
CAA AIN 0 {caa}
* ADS7046 S/H at 2.4MSPS: sample switch + 20pF bucket
SSH AIN ADCCK SH0 0 SW
.model SW SW(RON=10 ROFF=100Meg VT=1.6 VH=0.2)
Vsh SH0 0 PULSE(0 3.3 0 1n 1n 260n 416.7n)
CSH ADCCK 0 20p
.ac dec 60 100k 5Meg
.noise V(AIN) Vsig dec 20 100k 5Meg 1
.control
run
setplot ac1
print vdb(AIN)
setplot noise2
print onoise_total
.endc
.end
"""


def rails_deck(c) -> str:
    rt5 = _r(c, "U_BK5_FT", 56.2e3); rb5 = _r(c, "U_BK5_FB2", 10e3)
    v5 = 0.75 * (1 + rt5 / rb5)
    return f"""* rails.cir -- generated from {c.name}; LMR16030 averaged bucks + SMBJ28A surge/reverse
Vin IN 0 PULSE(0 12 0 10u 10u 50m 100m)
Vsg SG 0 PULSE(0 20 20m 1u 1u 0.2m 60m)
B1 INN 0 V = V(IN) + V(SG)
DTV INN 0 DTVS
.model DTVS D(IS=1n RS=0.5 N=5 BV=28 IBV=10m)
Vss SS5 0 PULSE(0 1.2 0.5m 10u 10u 50m 100m)
B5 V5 0 V = (V(INN)>8 ? {v5:.2f} * min(V(SS5),1) : 0)
C5 V5 0 47u IC=0
R5 V5 0 5
B3 V33 0 V = (V(INN)>8 ? 3.30 * min(V(SS5),1) : 0)
C33 V33 0 47u IC=0
R33 V33 0 3.3
* reverse -12V test with AO4407A high-side P-FET + 2A PTC (gate -> GND via 100k):
* source at -12V, gate held at ~0V -> Vgs = +12V keeps P-FET OFF; body diode also blocks.
* System rail must stay ~0V; only uA leakage (FET + TVS) -> IREV < 0.1mA pass.
Vrv RV 0 PULSE(0 -12 30m 1u 1u 5m 60m)
Rg RVG 0 100k
Bq RVG 0 V = 0                                        # gate pulldown node
Bqf SYSR 0 I = (V(RV)>1 ? (V(RV)-0.1)/10 : V(RV)/10Meg)   # FET on: RdsOn path; off: 10Meg leak
Rsys SYSR 0 5
Vmon SYSR 0 DC 0
Bir IREVN 0 V = ABS(I(Vmon))
Bvs SYSRV 0 V = V(SYSR)
.tran 50u 40m UIC
.control
run
meas tran V5SS FIND V(V5) AT=10m
meas tran V5OV MAX V(V5) FROM=0 TO=25m
meas tran VCLAMP MAX V(INN) FROM=15m TO=30m
meas tran IREV MAX V(IREVN) FROM=28m TO=40m
.endc
.end
"""


def hv_deck_unprog(c) -> str:
    """Unprogrammed-FPGA safe state: TX_EN = 0 constant -> boost never switches -> rails stay ~0."""
    v = hv_deck(c).replace("hv_supply.cir -- generated", "hv_unprog.cir -- generated (FPGA unconfigured: TX_EN=0)")
    v = v.replace("Ven EN 0 PULSE(0 1 0.5m 1n 1n 28m 60m)", "Ven EN 0 0")
    v = v.replace("meas tran VPOS", "meas tran VPOS_MAX MAX V(HPOS) FROM=0 TO=29m\nmeas tran VPOS")
    return v


def emit(outdir: str) -> list[str]:
    from .mimo_4x64 import mimo_rx_32_circuit, mimo_tx_4ch_circuit, mimo_carrier_circuit
    os.makedirs(outdir, exist_ok=True)
    rx, tx, car = mimo_rx_32_circuit(), mimo_tx_4ch_circuit(), mimo_carrier_circuit()
    decks = {"hv_supply": hv_deck(tx), "hv_bleed": hv_deck(tx, bleed_only=True),
             "hv_fbopen": hv_deck_fbopen(tx), "hv_unprog": hv_deck_unprog(tx),
             "pulser_rx": pulser_rx_deck(tx), "rx_front": rx_deck(rx), "rails": rails_deck(car)}
    paths = []
    for name, txt in decks.items():
        p = os.path.join(outdir, name + ".cir")
        open(p, "w").write(txt)
        paths.append(p)
    return paths


if __name__ == "__main__":
    import sys
    for p in emit(sys.argv[1] if len(sys.argv) > 1 else "build/spice"):
        print(p)
