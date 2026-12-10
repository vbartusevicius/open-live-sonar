"""SPICE macromodel library & libngspice runner for board-extracted end-to-end verification (ngspice 42+)."""

import ctypes
import ctypes.util
import tempfile
from pathlib import Path

_SENDCHAR = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_SENDSTAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_CONTEXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)

_LIB = None
_LOGS = []
_CB_CHAR = _SENDCHAR(lambda s, i, p: (_LOGS.append(s.decode("utf-8", "ignore")), 0)[1])
_CB_STAT = _SENDSTAT(lambda s, i, p: 0)
_CB_EXIT = _CONTEXIT(lambda st, im, q, i, p: 0)


def _ngspice():
    global _LIB
    if _LIB is None:
        path = ctypes.util.find_library("ngspice")
        if not path:
            raise RuntimeError("libngspice not found in container")
        _LIB = ctypes.CDLL(path)
        _LIB.ngSpice_Init(_CB_CHAR, _CB_STAT, _CB_EXIT, None, None, None, None)
    return _LIB


class _CIDict(dict):
    def __getitem__(self, key):
        return super().__getitem__(key.lower())

    def __contains__(self, key):
        return super().__contains__(key.lower())


def run_spice(deck: str, vectors: list) -> tuple:
    """Run a full SPICE deck in libngspice and return (case_insensitive_columns_dict, log_text)."""
    lib = _ngspice()
    _LOGS.clear()
    lib.ngSpice_Command(b"destroy all")
    lib.ngSpice_Command(b"remcirc")
    with tempfile.TemporaryDirectory() as td:
        cir_path = Path(td) / "sim.cir"
        dat_path = Path(td) / "out.dat"
        cir_path.write_text(deck, encoding="utf-8")
        lib.ngSpice_Command(f"source {cir_path}".encode())
        lib.ngSpice_Command(b"run")
        errs = [ln for ln in _LOGS if "stderr Error:" in ln or "Simulation interrupted" in ln]
        if errs:
            raise RuntimeError("ngspice error:\n" + "\n".join(errs[:15]) + "\n" + "\n".join(_LOGS[-15:]))
        if ".noise " in deck:
            lib.ngSpice_Command(b"setplot noise1")
        lib.ngSpice_Command(b"set wr_singlescale")
        lib.ngSpice_Command(b"set wr_vecnames")
        vec_str = " ".join(vectors)
        lib.ngSpice_Command(f"wrdata {dat_path} {vec_str}".encode())
        if not dat_path.exists():
            raise RuntimeError("ngspice wrdata produced no output:\n" + "\n".join(_LOGS[-25:]))
        lines = [ln.strip() for ln in dat_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    header = lines[0].split()
    cols = _CIDict({h.lower(): [] for h in header})
    for ln in lines[1:]:
        vals = [float(x) for x in ln.split()]
        if len(vals) == 1 + 2 * (len(header) - 1):
            # Complex .ac vectors in ngspice wrdata emit: freq Re(v1) Im(v1) Re(v2) Im(v2) ...
            cols[header[0].lower()].append(vals[0])
            for idx, h in enumerate(header[1:]):
                cols[h.lower()].append(vals[1 + 2 * idx])
        else:
            for h, v in zip(header, vals):
                cols[h.lower()].append(v)
    return cols, "\n".join(_LOGS)


SPICE_MODELS = """
.options rshunt=1e11
* ==============================================================================
* Vendor-spec macromodels & discrete semiconductor models (all pinouts datasheet-exact)
* ==============================================================================
.model D_BAV99    D(Is=2.5n Rs=1.2 N=1.75 Cjo=0.9p Tt=4n Bv=85 Ibv=1u)
.model D_B5819W   D(Is=18u Rs=0.06 N=1.06 Cjo=95p Tt=1n Bv=42 Ibv=10u)
.model D_SS56     D(Is=40u Rs=0.04 N=1.08 Cjo=180p Tt=1n Bv=60 Ibv=1m)
.model D_BAV21W   D(Is=1.5n Rs=1.8 N=1.80 Cjo=2.5p Tt=35n Bv=255 Ibv=1u)
.model D_SMBJ28A  D(Is=10n Rs=0.08 N=1.40 Cjo=450p Bv=31.1 Ibv=1m)
.model D_BZT52C12 D(Is=1.0n Rs=0.8 N=1.50 Cjo=35p Bv=12.0 Ibv=5m)
.model D_LED_RED  D(Is=1e-18 Rs=6.0 N=2.10 Cjo=12p Bv=5.0 Ibv=10u)

.model SW_PD   SW(Vt=1.40 Vh=0.05 Ron=12.0 Roff=10Meg)
.model SW_TAY  SW(Vt=0.50 Vh=0.05 Ron=5.0  Roff=100Meg)
.model SW_OE   SW(Vt=0.50 Vh=0.05 Ron=22.0 Roff=10Meg)

* Infineon BSP92P (-250V P-Ch SOT-223: 1=G, 2=D, 3=S, 4=D) & ST STN3NF25 (250V N-Ch SOT-223)
.model PMOS_HV PMOS(LEVEL=1 VTO=-1.65 KP=0.45 RD=3.5 RS=0.5 CBD=13p CBS=13p CGSO=80p CGDO=12p)
.model NMOS_HV NMOS(LEVEL=1 VTO=2.60  KP=1.20 RD=0.9 RS=0.2 CBD=25p CBS=25p CGSO=140p CGDO=18p)

.subckt BSP92PH6327XTSA1 G D1 S D2
R_TAB D1 D2 1m
M1 D1 G S S PMOS_HV
D_BODY D1 S D_BAV21W
.ends

.subckt BSP92P G D1 S D2
X1 G D1 S D2 BSP92PH6327XTSA1
.ends

.model NMOS_BSP125 NMOS(LEVEL=1 VTO=1.90 KP=0.12 RD=32.0 RS=1.5 CBD=8.2p CBS=8.2p CGSO=90p CGDO=10p)

.subckt BSP125H6327 G D1 S D2
R_TAB D1 D2 1m
M1 D1 G S S NMOS_BSP125
D_BODY S D1 D_BAV21W
.ends

.subckt STN3NF25 G D1 S D2
R_TAB D1 D2 1m
M1 D1 G S S NMOS_HV
D_BODY S D1 D_BAV21W
.ends

* BAV99 SOT-23-3: 1=Anode1, 2=Cathode2, 3=Common(Cathode1/Anode2)
.subckt BAV99_3 P1 P2 P3
D1 P1 P3 D_BAV99
D2 P3 P2 D_BAV99
.ends

* TI OPA2836IDGSR (VSSOP-10: 1=OUT1 2=IN1N 3=IN1P 4=PD1 5=VEE 6=PD2 7=IN2P 8=IN2N 9=OUT2 10=VCC)
* GBW = 205 MHz, Aol = 94 dB, en = 4.6 nV/rtHz (Rn=1278R), Cin = 1.3 pF, RRO, PD active-high
.subckt OPA2836_AMP OUT INN INP PD VEE VCC
R_GN VEE VEE_I 1u
R_PD PD VEE_I 2Meg
R_IN INP INN 120k
C_IN INP INN 1.3p
C_CM1 INP VEE_I 0.8p
C_CM2 INN VEE_I 0.8p
R_NOISE N_RN 0 1278
E_NOISE INP_N INP N_RN 0 1.0
E_GAIN N_G0 VEE_I INP_N INN 50000
R_P1 N_G0 N_G2 1k
C_P1 N_G2 VEE_I 38.82n
B_EN  N_EN  0 V = 0.25 * (1.0 + tanh(3.0 * (V(PD,VEE_I) - 1.4))) * (1.0 + tanh(3.0 * (V(VCC,VEE_I) - 2.6)))
B_LIM N_LIM 0 V = V(VEE_I) + 0.5*V(VCC,VEE_I) + V(N_EN) * (0.5*V(VCC,VEE_I) - 0.04) * tanh((V(N_G2,VEE_I) - 0.5*V(VCC,VEE_I)) / max(0.2, 0.5*V(VCC,VEE_I) - 0.04))
R_OUT N_LIM OUT 12.0
.ends

.subckt OPA2836IDGSR P1 P2 P3 P4 P5 P6 P7 P8 P9 P10
X1 P1 P2 P3 P4 P5 P10 OPA2836_AMP
X2 P9 P8 P7 P6 P5 P10 OPA2836_AMP
R_IQ P10 P5 2.25k
.ends

* TI SN74CBT3253CRGYR Dual 1:4 Tayloe FET Demux: TTL thresholds VIL=0.8V, VIH=2.0V -> Vth=1.40V, Ron=5.0R!
.subckt SN74CBT3253CRGYR OE1N S1 B14 B13 B12 B11 A1 GND A2 B21 B22 B23 B24 S0 OE2N VCC EP
R_EP  EP    GND   10m
R_GN  GND   GND_I 1u
R_O1  OE1N  OE1_I 1
R_O2  OE2N  OE2_I 1
C_O1  OE1_I GND_I 0.5p
C_O2  OE2_I GND_I 0.5p
B_VTH VTH 0 V = 1.40 + V(GND_I)
B_WS1 WS1 0 V = 0.5 * (1.0 + tanh(6.0 * (V(S1) - V(VTH))))
B_WS0 WS0 0 V = 0.5 * (1.0 + tanh(6.0 * (V(S0) - V(VTH))))
B_EN1 EN1 0 V = 0.25 * (1.0 + tanh(3.0 * (V(VCC,GND_I) - 4.0))) * (1.0 - tanh(4.0 * (V(OE1_I,GND_I) - 1.4)))
B_EN2 EN2 0 V = 0.25 * (1.0 + tanh(3.0 * (V(VCC,GND_I) - 4.0))) * (1.0 - tanh(4.0 * (V(OE2_I,GND_I) - 1.4)))
B_S10 A1 B11 I = (1e-9 + 0.20 * V(EN1) * (1.0 - V(WS1)) * (1.0 - V(WS0))) * V(A1, B11)
B_S11 A1 B12 I = (1e-9 + 0.20 * V(EN1) * (1.0 - V(WS1)) * V(WS0)) * V(A1, B12)
B_S12 A1 B13 I = (1e-9 + 0.20 * V(EN1) * V(WS1) * (1.0 - V(WS0))) * V(A1, B13)
B_S13 A1 B14 I = (1e-9 + 0.20 * V(EN1) * V(WS1) * V(WS0)) * V(A1, B14)
B_S20 A2 B21 I = (1e-9 + 0.20 * V(EN2) * (1.0 - V(WS1)) * (1.0 - V(WS0))) * V(A2, B21)
B_S21 A2 B22 I = (1e-9 + 0.20 * V(EN2) * (1.0 - V(WS1)) * V(WS0)) * V(A2, B22)
B_S22 A2 B23 I = (1e-9 + 0.20 * V(EN2) * V(WS1) * (1.0 - V(WS0))) * V(A2, B23)
B_S23 A2 B24 I = (1e-9 + 0.20 * V(EN2) * V(WS1) * V(WS0)) * V(A2, B24)
C_A1 A1 GND_I 4.5p
C_A2 A2 GND_I 4.5p
.ends

* TI ADS131M08IPBSR Analog Input Network (Pins 1..32): differential Rin=32k + Cin=4pF, CAP LDO=1.8V
.subckt ADS131M08IPBSR P1 P2 P3 P4 P5 P6 P7 P8 P9 P10 P11 P12 P13 P14 P15 P16 P17 P18 P19 P20 P21 P22 P23 P24 P25 P26 P27 P28 P29 P30 P31 P32
R_AIN0I P29 P30 32k
R_AIN0Q P32 P31 32k
R_AIN1I P1  P2  32k
R_AIN1Q P4  P3  32k
R_AIN2I P5  P6  32k
R_AIN2Q P8  P7  32k
R_AIN3I P9  P10 32k
R_AIN3Q P12 P11 32k
B_CAP N_CAP P25 V = (V(P26,P25) > 2.4) ? 1.80 : 0.0
R_CAP N_CAP P24 25
R_AVDD P15 P13 2.2k
R_DVDD P26 P25 3.3k
R_DG2  P28 P25 10m
R_CLK  P23 P25 100k
R_SCLK P19 P25 100k
R_DIN  P21 P25 100k
R_SYNC P16 P25 100k
R_CS   P17 P25 100k
R_DRDY P18 P25 100k
R_DOUT P20 P25 100k
R_NC14 P14 P13 10Meg
R_NC22 P22 P25 10Meg
R_NC27 P27 P25 10Meg
.ends

* TI SN74LVC125APWR Quad 3-State Buffer (1=1OE# 2=1A 3=1Y 4=2OE# 5=2A 6=2Y 7=GND 8=3Y 9=3A 10=3OE# 11=4Y 12=4A 13=4OE# 14=VCC)
.subckt LVC125_CH OE_N A Y GND VCC
R_GN  GND  GND_I 1u
R_OE  OE_N OE_I  1
R_AI  A    A_I   1
C_OE  OE_I GND_I 0.5p
C_IN  A_I  GND_I 3.0p
B_EN  N_EN  0     V = 0.25 * (1.0 + tanh(4.0 * (V(VCC,GND_I) - 1.65))) * (1.0 - tanh(5.0 * (V(OE_I,GND_I) - 0.35*V(VCC,GND_I))))
B_DRV N_DRV GND_I V = 0.5 * V(VCC,GND_I) * (1.0 + tanh(8.0 * (V(A_I,GND_I) - 0.5*V(VCC,GND_I))))
B_Y   N_DRV Y     I = (1e-8 + (1.0 / 22.0) * V(N_EN)) * V(N_DRV, Y)
.ends

.subckt SN74LVC125APWR P1 P2 P3 P4 P5 P6 P7 P8 P9 P10 P11 P12 P13 P14
X1 P1  P2  P3  P7 P14 LVC125_CH
X2 P4  P5  P6  P7 P14 LVC125_CH
X3 P10 P9  P8  P7 P14 LVC125_CH
X4 P13 P12 P11 P7 P14 LVC125_CH
.ends

* Abracon ASTX-H11-16.384MHZ-T 16.384 MHz TCXO (1=Tri-state 2=GND 3=OUT 4=VDD; T=61.03515625ns)
.subckt ASTX_H11_16_384MHZ_T TRI GND OUT VDD
R_GN  GND GND_I 1u
R_TRI TRI VDD 100k
V_OSC N_OSC 0 PULSE(0 1 5n 1.5n 1.5n 29.017578n 61.03515625n)
B_OUT N_OUT GND_I V = (V(VDD,GND_I) > 2.5 && V(TRI,GND_I) > 0.7*V(VDD,GND_I)) ? V(VDD,GND_I)*V(N_OSC) : 0.0
R_OUT N_OUT OUT 25.0
.ends

* TI SN74LVC74APWR Non-Overlapping Master-Slave Pos-Edge D-FF (1=1CLR# 2=1D 3=1CLK 4=1PRE# 5=1Q 6=1Q# 7=GND 8=2Q# 9=2Q 10=2PRE# 11=2CLK 12=2D 13=2CLR# 14=VCC)
.subckt LVC74_FF CLR_N D CLK PRE_N Q QN GND VCC
R_GN  GND  GND_I 1u
B_GM GM 0 V = (V(CLK,GND_I) < 0.40*V(VCC,GND_I)) ? 1.0 : 0.0
B_GS GS 0 V = (V(CLK,GND_I) > 0.60*V(VCC,GND_I)) ? 1.0 : 0.0
B_DB DB GND_I V = (V(D,GND_I) > 0.5*V(VCC,GND_I)) ? 1.0 : 0.0
S_M  DB NM GM 0 SW_OE
C_M  NM GND_I 2p IC=0
R_MH NM M_HOLD 20k
B_MB M_HOLD GND_I V = (V(NM,GND_I) > 0.5) ? 1.0 : 0.0
S_S  M_HOLD NS GS 0 SW_OE
C_S  NS GND_I 2p IC=0
R_SH NS S_HOLD 20k
B_SB S_HOLD GND_I V = (V(PRE_N,GND_I) < 0.4*V(VCC,GND_I)) ? 1.0 : ((V(CLR_N,GND_I) < 0.4*V(VCC,GND_I)) ? 0.0 : ((V(NS,GND_I) > 0.5) ? 1.0 : 0.0))
B_Q  NQ  GND_I V = V(VCC,GND_I) * V(S_HOLD,GND_I)
B_QN NQN GND_I V = V(VCC,GND_I) * (1.0 - V(S_HOLD,GND_I))
R_Q  NQ  Q  22.0
R_QN NQN QN 22.0
.ends

.subckt SN74LVC74APWR P1 P2 P3 P4 P5 P6 P7 P8 P9 P10 P11 P12 P13 P14
X1 P1  P2  P3  P4  P5 P6 P7 P14 LVC74_FF
X2 P13 P12 P11 P10 P9 P8 P7 P14 LVC74_FF
.ends

* SOT-23-5 Fixed Low-Noise LDOs (1=IN 2=GND 3=EN 4=NC 5=OUT)
.subckt LDO_FIXED IN GND EN NC OUT VSET=3.3
R_GN GND GND_I 1u
R_EN EN GND_I 2Meg
R_NC NC GND_I 10Meg
B_REG N_REG GND_I V = 0.5 * (1.0 + tanh(3.0 * (V(EN,GND_I) - 1.1))) * min(VSET, max(0.0, V(IN,GND_I) - 0.12))
R_OUT N_REG OUT 1m
.ends

.subckt TPS7A2050PDBVR P1 P2 P3 P4 P5
X1 P1 P2 P3 P4 P5 LDO_FIXED VSET=5.00
.ends
.subckt TPS7A2045PDBVR P1 P2 P3 P4 P5
X1 P1 P2 P3 P4 P5 LDO_FIXED VSET=4.50
.ends
.subckt TPS7A2033PDBVR P1 P2 P3 P4 P5
X1 P1 P2 P3 P4 P5 LDO_FIXED VSET=3.30
.ends
.subckt TPS7A2030PDBVR P1 P2 P3 P4 P5
X1 P1 P2 P3 P4 P5 LDO_FIXED VSET=3.00
.ends
.subckt LP2985_10DBVR P1 P2 P3 P4 P5
X1 P1 P2 P3 P4 P5 LDO_FIXED VSET=10.00
.ends

* TI REF3025AIDBZR SOT-23-3 (1=IN 2=OUT 3=GND) & OPA320AIDBVR SOT-23-5 (1=OUT 2=VEE 3=INP 4=INN 5=VCC)
.subckt REF3025AIDBZR IN OUT GND
R_GN GND GND_I 1u
B_REF N_R GND_I V = 1.250 * (1.0 + tanh(3.0 * (V(IN,GND_I) - 2.55)))
R_REF N_R OUT 0.5
.ends

.subckt OPA320AIDBVR OUT VEE INP INN VCC
R_GN VEE VEE_I 1u
E_GAIN N_G0 VEE_I INP INN 10000
R_P1 N_G0 N_G 1k
C_P1 N_G VEE_I 159n
B_OUT N_O 0 V = V(VEE_I) + 0.5*V(VCC,VEE_I) + 2.45 * tanh((V(N_G,VEE_I) - 0.5*V(VCC,VEE_I)) / 2.45)
R_O N_O OUT 0.2
.ends

* TI LMR14030SDDAR Behavioral DC/Average Buck (1=BOOT 2=VIN 3=EN 4=SYNC 5=FB 6=SS 7=GND 8=SW 9=EP; Vref=0.750V)
.subckt LMR14030SDDAR BOOT VIN EN SYNC FB SS GND SW EP
R_GN GND GND_I 1u
R_EP EP GND_I 10m
R_RT SYNC GND_I 1Meg
I_SS GND_I SS -4.2u
D_SS SS VIN D_BAV99
B_ERR 0 N_C I = (V(EN,GND_I) > 1.2 && V(VIN,GND_I) > 4.2) ? 2.0m * (0.750 - V(FB,GND_I)) : 0.0
R_C N_C 0 500k
C_C N_C 0 20n
B_SW N_SW GND_I V = (V(EN,GND_I) > 1.2) ? min(V(VIN,GND_I)*0.95, max(0.0, 2.5 + V(N_C))) : 0.0
R_SW N_SW SW 0.09
B_BT N_BT SW V = 4.5
R_BT N_BT BOOT 10
.ends

* TI LM393BIDR Dual Open-Collector Comparator SOIC-8 (SLCS005AH Table 4-1: 1=1OUT 2=1IN- 3=1IN+ 4=GND 5=2IN+ 6=2IN- 7=2OUT 8=VCC)
.subckt LM393BIDR OUT1 IN1N IN1P GND IN2P IN2N OUT2 VCC
R_GN GND GND_I 1u
B_C1 G1 0 V = (V(VCC,GND_I) > 2.0 && V(IN1N) > V(IN1P)) ? 1.0 : 0.0
B_C2 G2 0 V = (V(VCC,GND_I) > 2.0 && V(IN2N) > V(IN2P)) ? 1.0 : 0.0
S_OC1 OUT1 GND_I G1 0 SW_OE
S_OC2 OUT2 GND_I G2 0 SW_OE
.ends

* Microchip MD1213K6-G QFN-12 (1=INA 2=VL 3=INB 4=GND 5=VSS1 6=VSS2 7=OUTB 8=VH 9=OUTA 10=VDD2 11=VDD1 12=OE 13=EP)
* Datasheet Table 1-1: OE=L -> OUTA=VH, OUTB=VL; OE=H -> INA=H pulls OUTA=VL, INB=H pulls OUTB=VL (inverting!)
.subckt MD1213K6_G INA VL INB GND VSS1 VSS2 OUTB VH OUTA VDD2 VDD1 OE EP
R_GN GND  GND_I 1u
R_G1 VSS1 GND_I 10m
R_G2 VSS2 GND_I 10m
R_G3 VL   VL_I  10m
R_EP EP   GND_I 10m
R_V1 VDD1 VH    10m
R_V2 VDD2 VH    10m
B_OA N_OA GND_I V = (V(OE,GND_I) > 1.2 && V(INA,GND_I) > 0.5*V(OE,GND_I)) ? V(VL_I,GND_I) : V(VH,GND_I)
B_OB N_OB GND_I V = (V(OE,GND_I) > 1.2) ? ((V(INB,GND_I) > 0.5*V(OE,GND_I)) ? V(VL_I,GND_I) : V(VH,GND_I)) : V(VL_I,GND_I)
R_OA N_OA OUTA 4.5
R_OB N_OB OUTB 4.5
.ends

* TI SN74LVC1G14DBVR Schmitt Inverter SOT-23-5 (1=NC 2=A 3=GND 4=Y 5=VCC; Vt+=2.10V, Vt-=1.20V @ 3.3V)
* Positive hysteresis shifts internal threshold opposite to Y (-0.27*(Y - VCC/2)) with 0 DC load on pin A!
.subckt SN74LVC1G14DBVR NC A GND Y VCC
R_GN  GND GND_I 1u
R_NC  NC  GND_I 10Meg
C_IN  A   GND_I 3.5p
B_EFF N_EFF GND_I V = V(A,GND_I) - 0.27 * (V(Y_DEL,GND_I) - 0.5*V(VCC,GND_I))
B_INV N_Y   GND_I V = 0.5 * V(VCC,GND_I) * (1.0 - tanh(35.0 * (V(N_EFF,GND_I) - 0.5*V(VCC,GND_I))))
R_DEL N_Y   Y_DEL 100
C_DEL Y_DEL GND_I 15p
R_Y   N_Y   Y     22.0
.ends

* Passive I2C / Digital Slaves (load capacitance & leakage only during analog SPICE runs)
.subckt 24LC02BT_I_OT SCL VSS SDA NC VCC
R_VDD VCC VSS 50k
C_SDA SDA VSS 4p
C_SCL SCL VSS 4p
R_NC  NC  VSS 10Meg
.ends

* TI LM74700QDBVRQ1 Active Ideal-Diode / Reverse-Polarity + UVLO Controller SOT-23-6 (1=VCAP 2=GND 3=EN 4=CATH 5=GATE 6=ANODE)
.subckt LM74700QDBVRQ1 VCAP GND EN CATH GATE ANODE
R_GN  GND  GND_I 1u
R_EN  EN   GND_I 1Meg
B_ON  N_ON 0     V = 0.25 * (1.0 + tanh(4.0 * (V(EN,GND_I) - 1.24))) * (1.0 + tanh(20.0 * (V(ANODE,CATH) + 0.015)))
B_VG  N_VG 0     V = V(ANODE) + 10.0 * V(N_ON)
R_G   N_VG GATE  50.0
.ends

* Diodes Inc DMN6068SE-13 60V 5.2A 65mR N-MOSFET SOT-223 (1=G 2=D1 3=S 4=D2)
.model NMOS_ID NMOS(LEVEL=1 VTO=1.8 KP=8.0 RD=0.03 RS=0.02 CBD=80p CBS=80p CGSO=200p)
.subckt DMN6068SE_13 G D1 S D2
R_TAB D1 D2 1m
M1 D1 G S S NMOS_ID
D_BD S D1 D_B5819W
.ends

* ON Semi SRV05-4 4-Ch 0.5pF Ethernet ESD/Surge Array SOT-23-6 (1=IO1 2=GND 3=IO2 4=IO3 5=VP 6=IO4)
.subckt SRV05_4 IO1 GND IO2 IO3 VP IO4
C1 IO1 GND 0.5p
C2 IO2 GND 0.5p
C3 IO3 GND 0.5p
C4 IO4 GND 0.5p
D1 IO1 VP D_BAV99
D2 IO2 VP D_BAV99
D3 IO3 VP D_BAV99
D4 IO4 VP D_BAV99
DZ GND VP D_BZT52C12
.ends

* XINGLIGHT XL-5050RGBC 6-Pin 5050 RGB LED (C2843868: 1=B-, 2=R-, 3=G-, 4=G+, 5=R+, 6=B+)
.subckt XL_5050RGBC BK RK GK GA RA BA
DB BA BK D_LED_RED
DR RA RK D_LED_RED
DG GA GK D_LED_RED
.ends

* WCH CH224K USB-C PD 3.0 Sink ESSOP-10 (1=VDD 2=CFG2 3=CFG3 4=DP 5=DM 6=CC2 7=CC1 8=VBUS 9=CFG1 10=PG EP=GND)
.subckt CH224K VDD CFG2 CFG3 DP DM CC2 CC1 VBUS CFG1 PG EP
R_GN  EP GND_I 1u
R_VDD VDD GND_I 10k
R_VS  VBUS GND_I 100k
B_PD  N_PD 0     V = 0.5 * (1.0 + tanh(2.0 * (V(VBUS,GND_I) - 11.0)))
B_PGO PG   GND_I I = (1e-8 + 0.05 * V(N_PD)) * V(PG, GND_I)
.ends

* TI BQ25798RQMR 3.6-24V 1-4S Integrated Buck-Boost Charger w/ NVDC & 0-45C NTC VQFN-29
.subckt BQ25798RQMR STAT VB1 VB2 BT1 REGN DP DM VAC2 VAC1 ACD2 ACD1 QON CE SCL SDA TS ILIM BATP BT2 PROG INT BAT1 BAT2 SDRV SYS SW2 GND SW1 PMID
R_GN  GND  GND_I 1u
R_B12 BAT1 BAT2  1m
R_V12 VB1  VB2   1m
B_RG  REGN GND_I V = 2.50 * (1.0 + tanh(2.0 * (max(V(VB1,GND_I), V(BAT1,GND_I)) - 3.6)))
* Adapter present for ANY USB-C source 4.2V..24V (5V wall charger boost OR 20V PD power bank buck!)
B_VIN N_VI 0     V = 0.5 * (1.0 + tanh(4.0 * (V(VB1,GND_I) - 4.2)))
* Hardware 0-45C JEITA NTC window on TS (BQ25798: 34.4%..73.5% of REGN 5.0V -> 1.72V..3.675V)
B_TS  N_TS 0     V = 0.25 * (1.0 + tanh(45.0 * (V(TS,GND_I) - 1.72))) * (1.0 + tanh(45.0 * (3.675 - V(TS,GND_I))))
B_CE  N_CE 0     V = 0.5 * (1.0 + tanh(5.0 * (0.8 - V(CE,GND_I))))
B_EN  N_EN 0     V = V(N_VI) * V(N_TS) * V(N_CE)
B_NF  N_NF 0     V = 0.5 * (1.0 + tanh(10.0 * (16.75 - V(BAT1,GND_I))))
B_CHG N_CH 0     V = V(N_EN) * V(N_NF)
* Buck-boost charge current: scales automatically with VBUS (0.5A from 5V/1.5A wall boost -> 2.5A from 20V PD buck!)
B_IB  BAT1 GND_I I = -(0.45 + 0.12 * max(0.0, V(VB1,GND_I) - 4.5)) * V(N_CH)
* NVDC System Output (SYS): passes VBAT seamlessly in field, or regulates >= 12.2V / VBAT when USB-C plugged in
B_SY  N_SY 0     V = max(V(BAT1,GND_I), 12.2 * V(N_VI))
R_SY  N_SY SYS   0.04
* Active-low open-drain STAT pin driving RGB LED1 Red when charging
B_ST  STAT GND_I I = (1e-8 + 0.05 * V(N_CH)) * V(STAT, GND_I)
.ends

* HYCON HY2213-BB3A 4.20V 1-Cell Balance IC SOT-23-6 (1=NC 2=VDD 3=VSS 4=NC 5=NC 6=OUT)
.subckt HY2213_BB3A NC1 VDD VSS NC4 NC5 OUT
B_BAL OUT VSS V = 0.5 * V(VDD,VSS) * (1.0 + tanh(40.0 * (V(VDD,VSS) - 4.20)))
.ends

* Alpha & Omega AO3400A (N-Ch) & AO3401A (P-Ch) SOT-23-3 (1=G 2=S 3=D)
.model PMOS_ID PMOS(LEVEL=1 VTO=-1.3 KP=6.0 RD=0.025 RS=0.02 CBD=100p CBS=100p CGSO=250p)
.subckt AO3400A G S D
M1 D G S S NMOS_ID
.ends
.subckt AO3401A G S D
M1 D G S S PMOS_ID
.ends

* Butterworth-Van Dyke 512 kHz Water-Loaded PZT Element Models
.subckt BVD_RX_PZT SIG RTN V_ECHO
R_POGO1 P_SIG SIG 30m
R_POGO2 P_RTN RTN 30m
C0      P_SIG P_RTN 180p
R_LOSS  P_SIG P_RTN 2Meg
R_M     P_SIG N_M1  1.34k
L_M     N_M1  N_M2  2.302m
C_M     N_M2  N_M3  42.0p
E_ECHO  N_M3  P_RTN V_ECHO 0 1.0
.ends

.subckt BVD_TX_PZT SIG RTN
R_POGO1 P_SIG SIG 30m
R_POGO2 P_RTN RTN 30m
C0      P_SIG P_RTN 110p
R_RAD   P_SIG P_RTN 11.5k
R_M     P_SIG N_M1  2.8k
L_M     N_M1  N_M2  8.79m
C_M     N_M2  P_RTN 11.0p
.ends
"""
