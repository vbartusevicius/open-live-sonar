# Colorlight i9 v7.2 FPGA bring-up (4x64 MIMO capture)

Status: gateware **simulated and built** in Docker; nothing on this page is
bench-validated. First power-up must produce measured notes under
`bench/results/` before any capture claim.

## Hardware facts

- FPGA: `LFE5U-45F-6BG381C` (ECP5, CABGA381, speed grade 6).
- Ethernet PHY1 (ETH2): Broadcom **B50612D** 1000BASE-T, RGMII to the FPGA.
  MDIO is parked (input) in the current gateware: the PHY comes up on its
  board strap defaults (RGMII, auto-negotiation). Bench check: read ID regs
  (MDIO addr TBD, likely `0x01`) and confirm RGMII delay straps before
  trusting link behavior.
- RGMII skew: the gateware drives `GTXCLK` from PLL `CLKOS2` at 90 deg
  (2 ns) — spec-compliant delay added FPGA-side, independent of PHY straps.
- SPI flash: W25Q64-compatible; FPGA boots in SPI mode.

## Build (Docker only)

```sh
docker compose run --rm -T fpga fpga/build_mimo_bitstream.py --synth
# -> build/fpga/mimo-4x64/fls_mimo_capture_4x64/*.bit (+ .config, _report.json)
# -> build/fpga/mimo-4x64/fls_mimo_smoke/*.bit       (LED + ETH ping + reg-read only)
```

nextpnr LFE5U-45F-6BG381C speed-6 runs on **3 seeds (0/1/2)** in
`build_mimo_bitstream.py`; the build exits non-zero unless every
constrained clock closes with ≥ 10 % margin on every seed
(`FREQ` lines in the .lpf constrain `clk`/80, `clk125`/125,
`ETH_RX_CLK`/125 — no unconstrained clocks). Latest numbers are
printed by the build at the end of each run (see `_seedN_report.json`).

Closing run (2026-12-26), achieved fmax per seed — capture top
clk80/clk125/ETH_RX_CLK: 94.37/145.92/158.55, 90.13/140.13/162.47,
100.31/147.32/172.27 MHz; smoke top: 103.81/144.63/170.68,
110.08/147.97/176.71, 100.51/138.14/182.08 MHz — all ≥ 1.10× required.

Changes since the 62–77 MHz `sync` builds:
- 2× `SyncFIFO` byte skids (depth 4, {last,byte}) registered between
  framer→UDP and UDP/svc→MAC (`core.py`, mirrored in the e2e harness);
- `CompositeSafetySupervisor` outputs (`tx_inhibit`, `hv_bst_en_safe`)
  registered — interlocks already latch, so +1 sys cycle is free margin;
- `EthServices` echo-path: latched `echo_ok` + incrementing write index
  + split hi/lo 20-bit checksum accumulators replace the per-byte
  `cnt-42` dynamic index and 16-bit barrel add (old `clk` crit path);
- `EthServices` reply template + echo buffer moved from 106:1 `Array`
  LUT muxes to distributed-RAM `Memory` (RAMW read ≈ 3 ns); the reply
  is now filled one byte/cycle in a `LOAD` FSM state with registered
  RAM write inputs, and IPv4/ICMP checksums run through a two-stage
  registered adder pipeline (`ip_sum_q`/`icmp_f_q` → `*_ck_q`) — the
  ~12.6 ns `ip_sum`/`icmp_f` carry+mux cone was the `clk` crit path;
- svc fixes folded in: reply dst MAC/THA now come from the *source*
  MAC (cnt 6..11, not broadcast dst), ARP `SPA`/`TPA` use `arp_spa`,
  cnt 28/29 double-capture resolved (was corrupting `arp_spa[0:1]`),
  and TX requests wait for `~in_frame` so the echo buffer/checksum
  are complete before `LOAD` reads them (was echoing garbage tail);
- TX_EN is now asserted only inside the ping TX window
  (`seq.tx_en & ~tx_inhibit`): the carrier gates the UC3843 boost and
  MD1213 OE with it, and the contract requires TX_EN low ≥ 50 µs before
  the first RX sample — guaranteed by `blank_samples ≥ 120 @ 2.4 MSPS`;
- ADS7046 power-up: first frame after enable is suppressed (SBAS785
  offset-cal conversion is invalid) and CS-high is clamped ≥ 80 ns
  (`cs_high_cycles`) regardless of the host-programmed sample period;
- HV metadata: HV_MON_P/N (SODIMM 133/134) are routed on the current
  carrier — LM393LV open-collector window-comparator flags (released =
  rail present). `hv_valid = 1`, `hv_raw = {…, n_flag, p_flag}`,
  `hv_present = p & n`. Polarity and trip thresholds need bench
  verification against the HV bank.

Utilization (capture top): LUT4 8899/43848 (20 %), FF 6909/43848 (16 %),
DP16KD 3/108, MULT18 1/72, IO 146/245, PLL 2/4. The packet store is an
explicit `DP16KD` instance in `eth_mac.py` (2Kx9, NOREG output + 2 FF
read stages); Amaranth `Memory` remains the simulation path.

## First load (JTAG, SRAM only — no flash write)

1. i9 carrier alone, 12 V only. No RX/TX boards.
2. JTAG header: TCK/TMS/TDI/TDO + GND. Any FT2232/FT232H JTAG cable.
3. Load SRAM image (volatiles only — safest first boot):

   ```sh
   openFPGALoader -b colorlight-i9 build/fpga/mimo-4x64/fls_mimo_smoke/fls_mimo_smoke.bit
   ```

4. Expected smoke result (all to be measured, none assumed):
   - heartbeat LED toggles;
   - `ping 10.51.2.10` answers on ETH2 (fixed IP, ARP + ICMP responder);
   - register read via FLS1 CONTROL frame returns version word.
5. Record evidence in `bench/results/` before touching flash.

## Flash programming & recovery

- Write flash only after the SRAM smoke test passes:
  `openFPGALoader -b colorlight-i9 -f build/fpga/mimo-4x64/fls_mimo_smoke/fls_mimo_smoke.bit`
- Recovery: a bad flash image cannot brick the board — hold the FPGA in JTAG,
  load a known-good `.bit` to SRAM, then re-write flash. Keep the first
  working smoke `.bit` as the local golden image.
- OTA multiboot (`OtaUpdater` + W25Q64 golden guard in gateware) is simulated
  only; do not rely on it until flash writes are bench-verified.

## Known limits (do not over-claim)

- SDRAM write budget at full rate: 64 ch × 12 bit × 2.162 MSPS =
  1660 Mbit/s raw payload. The packer emits dense 24 words/sample
  (768 b = 96 B/sample, no per-word tag) = 51.9 Mwords/s of 32-bit
  writes = 1660 Mbit/s on the bus. BL4 chained bursts deliver ~78 Mw/s
  at 80 MHz → ~65 % write-slot occupancy plus refresh (~1.2 %:
  8 k rows / 64 ms = every 7.8 µs) and ACT/PRE turnarounds — feasible
  on paper while the write stream is sequential; sustained margin,
  worst-case read-back turnaround, and headroom for a resend read during
  capture remain bench items. Window capacity: 2M words = 8 MB →
  87,381 samples (40.4 ms) max; the 20 m window uses 60,767 × 24 =
  1,458,408 words = 5.83 MB (70 %).
- Clock plan: two PLLs (lcm(80,125) = 2000 MHz exceeds the ECP5 VCO
  range — one PLL cannot make both). PLL_SYS 48 → 80 MHz (VCO 480),
  PLL_ETH 48 → 125 + 125@90° (VCO 500). 80 MHz was chosen from the
  budget: 51.9 Mw/s writes + ~3 % activate/precharge/refresh + margin
  needs ~65 MHz; 80 MHz keeps ~25 % headroom and relaxes timing closure.
- ADS7046 CS-high ≥ 80 ns is enforced in gateware (`cs_high_cycles`);
  sustained 64-lane write throughput still needs bench measurement.
- ADS7046 I/O timing (per contract + SBAS785): SCLK = 40 MHz from the
  80 MHz sync domain (tCLK 25 ns ≥ 16.66 ns); SDO launches ≤ ~10 ns after
  the SCLK edge (td_CKDO max @20 pF); gateware samples SDO mid-bit on the
  SCLK falling edge ≈ 12.5 ns after launch → margin ≈ 0.5–2 ns after
  td_CKDO + ~1.4 ns matched SCLK/SDO flight time — THIN. Bench check:
  measure actual SDO eye vs SCLK on the carrier before trusting capture;
  if marginal, drop SCLK to 20 MHz (`sclk_half=2`, margin ≈ 13 ns,
  fs ≈ 1.19 MSPS).
- PHY straps, SCLK/SDO I/O margins, SDRAM timings: all need bench numbers.
