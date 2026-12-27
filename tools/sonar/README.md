# tools/sonar — host tooling for the 4x64 MIMO raw-capture head

Gateware under test: `fpga/fls_fpga/mimo/` on Colorlight i9 v7.2
(`LFE5U-45F`, 64x ADS7046, 4x MD1213/TC6320 TX, 8 MB SDRAM, 1000BASE-T UDP).

## Wire protocol (extends `docs/protocol.md` / `tools/protocol/fls1.py`)

| Msg | Dir | Payload |
| --- | --- | --- |
| `RAW_CHUNK` 0x0009 | head -> host | 32 B header + n_words*4 B packed data |
| `RESEND_REQ` 0x000A | host -> head | u16 chunk_idx |
| `CONTROL` 0x0005 | host -> head | capture/TX register block (72 B, see `fpga/fls_fpga/mimo/mimo_control.py`) |
| `STATUS` 0x0003 | head -> host | ~1 Hz discovery beacon: u32 = `"FLS0"` + trip_flags<<24 |

RAW_CHUNK header (8 x u32 LE): `chunk_idx|count<<16`, `word_offset`,
`n_words | gain_hi<<16 | overflow<<17`, `ping_seq`, `fs_hz`,
`temp_raw | hv_raw<<16`, `n_samples`, `settings_id`.

Data words: dense 12-bit packing — each sample is a 768-bit little-endian
bitstream (24 x u32 words = 96 B/sample); lane i occupies bits
[12i, 12i+12). Ping = n_samples*24 words = chunk_count * CHUNK_WORDS (256)
chunks, last chunk short. Chunk boundaries are word-aligned (not
sample-aligned): concatenate all chunk data, then decode. Window stays
resident in SDRAM until the next ping: `RESEND_REQ` re-emits a chunk.
Full 20 m two-way window: 28.1 ms x 2.162 MSPS = 60,767 samples = 5.8 MB
< 8 MB SDRAM (2M words); a window that would overflow is truncated and
flagged `overflow`, never address-wrapped.

## .flscap file format (fits bench/results/)

`"FLSC"` + u16 version + u16 header_len + JSON metadata + n_samples x 64 x
int16 LE (12-bit codes zero-extended). Decode: `flscap.read_flscap()`.

## Smoke procedures

```bash
# 1. link + board id + trip flags (no TX needed)
python3 tools/sonar/smoke.py board-id
# 2. heartbeat must run continuously while TX/HV enabled (safety interlock)
python3 tools/sonar/smoke.py control --heartbeat --rearm
# 3. ADC pattern/noise (CAL injection loopback or quiet channel scan)
python3 tools/sonar/smoke.py adc-test --n-samples 4096 --out bench/results/<set>/adc.flscap
# 4. TX into dummy load (single channel first: --tx-mask 0x1)
python3 tools/sonar/smoke.py tx-dummy --freq-hz 550000 --burst-cycles 20000 --tx-mask 0x1
# 5. capture a full window
python3 tools/sonar/capture.py --out bench/results/<set>/ping.flscap --timeout 20
# 6. quick-look metrics + SVG plots
python3 tools/sonar/quicklook.py bench/results/<set>/ping.flscap
```

Hard safety (gateware-enforced, host cannot override): burst length cap,
<= 50 % duty window cap, dead-time between half-bridge gates, TX/HV off at
reset / on heartbeat loss / over-temp / out-of-water (SUB_OSC) / HV trip.
