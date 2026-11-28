# Wader-Pocket Pod (`pocket-poe`) Wiring & Pinout Guide

Complete harness, wire-color, and status-LED reference for building the self-powered `4S 606090` (`59.2 Wh`, `~4.8 h`
on `128-ch` / `~7.0 h` on `32-ch`) Pocket Pod (ADR-0038). Every small passive on `pocket-poe` is `0805` or `1206`;
`LED1` and `LED2` are large `5050` 6-pin RGB LEDs mounted on **`B.Cu`** facing **up** into `0.40 mm` monolithic
translucent windows on the inside of the ASA lid.

## 1. `J1` — Waterproof IP67 USB-C 6-Wire Pigtail (`6-pin JST-PH 2.0 mm`)

Connects the external IP67 panel-mount USB-C female pigtail (e.g., `JBL-EC USB-20C-F-06F159L` Option 4) to `pocket-poe`.

| `J1` Pin | Signal | Standard / Common Wire Color | Notes |
| --- | --- | --- | --- |
| **`1`** | `VBUS_IN` | **Red** (thick, `22 AWG`) | `5 V` wall charger OR `9/12/15/20 V` USB-C PD input |
| **`2`** | `GND` | **Black** (thick, `22 AWG`) | Common return |
| **`3`** | `USB_CC1` | **Yellow** *(or Blue — verify!)* | USB-C PD negotiation (`CH224K` Pin 7) |
| **`4`** | `USB_CC2` | **Orange** *(or Yellow — verify!)* | USB-C PD negotiation (`CH224K` Pin 6) |
| **`5`** | `USB_DP` | **Green** | USB 2.0 `D+` (`BQ25798` BC1.2 wall-charger detection) |
| **`6`** | `USB_DM` | **White** | USB 2.0 `D−` (`BQ25798` BC1.2 wall-charger detection) |

> **Mandatory multimeter check before crimping `J1`:** `Red = VBUS`, `Black = GND`, `Green = D+`, and `White = D−` follow
> standard USB 2.0 colors, but Chinese 6-wire USB-C pigtails are **not standardized** on `CC1`/`CC2` wire colors. Plug a
> cheap USB-C male breakout board into the IP67 socket and beep continuity for all 6 wires (`A4/B9=VBUS`, `A1/B12=GND`,
> `A5=CC1`, `B5=CC2`, `A6=D+`, `A7=D−`) before connecting to `J1`.

## 2. `J2A`–`J2D` — Four Plug-In `606090` Li-Po Pouches (`4 × JST-PH 2.0 mm`)

Desolder the tiny built-in `1S` (`DW01A`) PCM from each of the four `606090` (`3.7 V / 4000 mAh`, `6.0 × 60 × 90 mm`)
pouches and reuse its **`JST-PH 2.0 mm` 2-pin plug** soldered directly onto the bare cell tabs (zero `1S`-PCMs-in-series
fault risk!). `pocket-poe` provides the complete onboard `4S` BMS: `4 × HYCON HY2213-BB3A` `4.20 V ±25 mV` cell
balancing, **`11.50 V` (`2.88 V/cell`) hard UVLO cutoff (`U3` Ch 2 + `Q8/Q9` `AO3401A`)**, `3.0 A` PTC (`F1`), and
`0–45 °C` hardware NTC charge cutoff (`J3`).

| Header | Cell Position | Pin `1` (`+`, **Red**) | Pin `2` (`−`, **Black**) |
| --- | --- | --- | --- |
| **`J2A`** | Cell 1 (bottom) | `BAT_B1` (`+3.7 V`) | `GND` (`0 V`) |
| **`J2B`** | Cell 2 | `BAT_B2` (`+7.4 V`) | `BAT_B1` (`+3.7 V`) |
| **`J2C`** | Cell 3 | `BAT_B3` (`+11.1 V`) | `BAT_B2` (`+7.4 V`) |
| **`J2D`** | Cell 4 (top) | `VBAT_4S` (`+14.8 V`) | `BAT_B3` (`+11.1 V`) |

> **Pre-assembly safety checks (`PWR-3`):**
> 1. Verify `Pin 1 = + Red`, `Pin 2 = − Black` on every battery's `JST-PH` plug with a multimeter (some vendors reverse
>    `JST-PH` polarity!).
> 2. Charge or balance all 4 cells to within **`±0.02 V`** of each other before first plugging them in.

## 3. `J3`, `J4`, `J5` — NTC Safety Sensor, Waterproof ON/OFF Switch & Router `5 V`

| Header | Connector | Pin `1` | Pin `2` | Purpose |
| --- | --- | --- | --- | --- |
| **`J3`** | `JST-SH 2P` (`1.0 mm`) | `CHG_TS` | `GND` | **`10 kΩ` (`B = 3950`) NTC thermistor** taped to the `706090` cells; hardware `0–45 °C` charge cutoff (`PWR-3`) |
| **`J4`** | `JST-XH 2P` (`2.5 mm`) | `VBUS_F` | `VBUS_SW` | **IP67 `M12` waterproof latching ON/OFF switch** (`GQ12/DS12`); when **OFF**, `Cudy TR3000` + Stake head draw `0 mA` while USB-C charging and `LED1` still work |
| **`J5`** | `JST-XH 2P` (`2.5 mm`) | `+5V_TR` (**Red**) | `GND` (**Black**) | **Regulated `5.07 V / 3.0 A`** power pigtail (`18 AWG`) to naked `Cudy TR3000` USB-C power input |

## 4. `J6`, `J7`, `J8` & Stake-Head `carrier` `J6` — `1000BASE-T` Ethernet, Passive PoE & FTP Shield (`TIA/EIA-568B`)

All three `2 × 4` `2.0 mm` headers — pocket-pod **`J6`** (cut end of a `100 mm` flat Cat6 patch cable whose `RJ45`
plugs into naked `Cudy TR3000` `LAN`), pocket-pod **`J7`** (outdoor Cat6 FTP cable through `OBO V-TEC VM16+` IP68
gland), and wet Stake-head **`carrier` `J6`** (same Cat6 FTP cable entering through the rear-lid `OBO V-TEC VM12+`
IP68 gland) — use **identical 1-to-1 straight-through `TIA/EIA-568B` colors**:

| Header Pin | Cat6 Wire Color (`T568B`) | Pocket `J6` (`TR3000` `LAN`) | Pocket `J7` → Wet `carrier` `J6` (Cat6 FTP) |
| --- | --- | --- | --- |
| **`1`** | **White / Orange** | Pair 0 `+` (data) | Pair 0 `+` (1000BASE-T data) |
| **`2`** | **Orange** | Pair 0 `−` (data) | Pair 0 `−` (1000BASE-T data) |
| **`3`** | **White / Green** | Pair 1 `+` (data) | Pair 1 `+` (1000BASE-T data) |
| **`4`** | **Green** | Pair 1 `−` (data) | Pair 1 `−` (1000BASE-T data) |
| **`5`** | **Blue** | Pair 2 `+` (data) | Pair 2 `+` + **`+V_PoE`** (`13–17 V`) |
| **`6`** | **White / Blue** | Pair 2 `−` (data) | Pair 2 `−` + **`+V_PoE`** (`13–17 V`) |
| **`7`** | **White / Brown** | Pair 3 `+` (data) | Pair 3 `+` + **`PoE− / GND`** |
| **`8`** | **Brown** | Pair 3 `−` (data) | Pair 3 `−` + **`PoE− / GND`** |
| **Shield / Drain** | **Foil + Drain Wire** | *(unused on `J6`)* | **Pocket pod `J8` (`GND`):** solder drain wire here. **Wet Stake head (`carrier` `J6`):** **DO NOT CONNECT** — trim back & insulate with heat-shrink so PoE return current never rides the shield! |

### Wet Stake-Head `carrier` / `carrier-128` `J6` Physical Orientation (`carrier-back.svg`)

Looking at the **back side (`B.Cu`, `carrier-back.svg`)** of `carrier` or `carrier-128` where `J6` (`2 × 4` `2.0 mm`
pin header) is mounted near the rear-lid cable entry:

- **Left (outer edge) column, top → bottom:** Pins **`1` (Wht/Org), `3` (Wht/Grn), `5` (Blu / PoE+), `7` (Wht/Brn / PoE−)**
- **Right (inner) column, top → bottom:** Pins **`2` (Org), `4` (Grn), `6` (Wht/Blu / PoE+), `8` (Brn / PoE−)**
- Anchor the outer Cat6 jacket to the rear lid's internal strain-relief saddle boss with a `100 × 2.5 mm` zip-tie ahead
  of `carrier` `J6`, and keep the `4` twisted pairs tightly twisted all the way to the `2 × 4` housing (`≤ 12 mm`
  untwisted length) to preserve `1000BASE-T` Gigabit margin.

## 5. `LED1` & `LED2` — `5050` Back-Side RGB Status Indicators (Through `0.40 mm` ASA Lid)

- **`LED1` (Charger — active even with ON/OFF switch `J4` OFF!):**
  - **Green:** Ready / charging complete.
  - **Yellow / Red-Green:** Charging from `5 V` wall charger (`STAT` active).
  - **White / Magenta (Red + Blue):** Fast-charging from `20 V` USB-C PD power bank (`STAT` + `PD_PG` active).
  - **Cyan (Green + Blue):** `20 V` USB-C PD connected, pack full.
- **`LED2` (Sonar Power & Battery Health — active when ON/OFF switch `J4` is ON and `V_bat >= 11.50 V`):**
  - **Green:** Running normally (`V_bat >= 13.25 V`, PoE healthy).
  - **Yellow / Red-Green:** **Low battery warning (`11.50–13.25 V`)** — recharge soon; below **`11.50 V` (`2.88 V/cell`)**
    `Q9` hard-cuts all load automatically so cells never over-discharge.
  - **Cyan (Green + Blue):** Running live with high-power `20 V` USB-C PD power bank connected.
