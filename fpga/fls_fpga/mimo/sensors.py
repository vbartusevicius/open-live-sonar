"""I2C sensor block for the carrier bus (contract: SHTC3 + IMU + MAG on
I2C_SDA/SCL, 4k7 pullups on carrier).

I2cMaster: byte-transaction engine, open-drain SDA/SCL (o=0 pulls low,
released = carrier pullup). One transaction =
[START, addr+W, wbytes, RSTART, addr+R, rbytes, STOP]; read bytes are ACKed
except the last (NACK before STOP). Default 100 kHz at 80 MHz sys clock.
Bit timing: SDA set while SCL low, SCL raised one half-period later (data
setup >= half cycle), reads sampled at end of SCL-high.

SensorPoller (every poll_interval):
  SHTC3 (0x70): WAKE 0x3517 -> ~1 ms -> MEAS 0x7CA2 -> ~13 ms -> read 6B;
    T raw + RH raw; CRC-8 (poly 0x31, init 0xFF) checked -> temp_valid.
  ICM-42688-P (0x68): WHO_AM_I reg 0x75 -> imu_id + imu_valid.
  MMC5983MA  (0x30): PRODUCT_ID reg 0x2F -> mag_id + mag_valid.
On NACK/CRC fail the *_valid flag is 0 -- no fake values are emitted.
"""

from __future__ import annotations

from amaranth import Const, Elaboratable, Module, Mux, Signal


class I2cMaster(Elaboratable):
    def __init__(self, clk_hz: int = 80_000_000, i2c_hz: int = 100_000) -> None:
        self.half = clk_hz // (2 * i2c_hz)
        self.sda_o = Signal(init=1, name="i2c_sda_o")  # 0 = pull low
        self.scl_o = Signal(init=1, name="i2c_scl_o")
        self.sda_i = Signal(name="i2c_sda_i")

        self.req = Signal(name="i2c_req")
        self.dev = Signal(7, name="i2c_dev")
        self.wlen = Signal(3, name="i2c_wlen")       # 0..4
        self.wdata = Signal(32, name="i2c_wdata")    # wdata[0:8] sent first
        self.rlen = Signal(3, name="i2c_rlen")       # 0..6
        self.rdata = Signal(48, name="i2c_rdata")    # rdata[0:8] = first byte
        self.busy = Signal(name="i2c_busy")
        self.done = Signal(name="i2c_done")
        self.nack = Signal(name="i2c_nack")

    def elaborate(self, platform) -> Module:
        m = Module()
        half = self.half
        cnt = Signal(range(half + 1))
        bit = Signal(3)
        ph = Signal(2)            # 0=drive sda/scl low, 1=scl high, 2=scl low
        cur = Signal(8)
        rsh = Signal(8)           # read shift register
        w_idx = Signal(3)
        r_idx = Signal(3)
        reading = Signal()        # bit engine direction

        m.d.sync += self.done.eq(0)

        with m.FSM(name="i2c_fsm"):
            with m.State("IDLE"):
                m.d.sync += [self.busy.eq(0), self.scl_o.eq(1), self.sda_o.eq(1)]
                with m.If(self.req):
                    m.d.sync += [self.busy.eq(1), self.nack.eq(0),
                                 self.sda_o.eq(0), cnt.eq(half),  # START
                                 w_idx.eq(0), r_idx.eq(0), reading.eq(0)]
                    m.next = "START_HOLD"

            with m.State("START_HOLD"):
                with m.If(cnt == 0):
                    m.d.sync += [self.scl_o.eq(0), cnt.eq(half),
                                 cur.eq(self.dev << 1), bit.eq(0), ph.eq(0)]
                    m.next = "SEND"
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            # ---- byte out: ph0 drive bit (scl low), ph1 scl high, ph2 scl low+next ----
            with m.State("SEND"):
                with m.If(cnt == 0):
                    m.d.sync += cnt.eq(half)
                    with m.If(ph == 0):
                        m.d.sync += [self.sda_o.eq(cur[7]), ph.eq(1)]
                    with m.Elif(ph == 1):
                        m.d.sync += [self.scl_o.eq(1), ph.eq(2)]
                    with m.Else():
                        m.d.sync += [self.scl_o.eq(0), ph.eq(0)]
                        with m.If(bit == 7):
                            m.next = "GET_ACK"
                        with m.Else():
                            m.d.sync += [bit.eq(bit + 1),
                                         cur.eq(cur << 1)]
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            with m.State("GET_ACK"):
                with m.If(cnt == 0):
                    m.d.sync += cnt.eq(half)
                    with m.If(ph == 0):
                        m.d.sync += [self.sda_o.eq(1), ph.eq(1)]
                    with m.Elif(ph == 1):
                        m.d.sync += [self.scl_o.eq(1), ph.eq(2)]
                    with m.Else():
                        # end of SCL-high window: sample ACK now
                        with m.If(self.sda_i):
                            m.d.sync += self.nack.eq(1)
                        m.d.sync += [self.scl_o.eq(0), ph.eq(0), bit.eq(0)]
                        with m.If(reading):
                            m.next = "RECV"
                        with m.Elif(w_idx < self.wlen):
                            m.d.sync += [
                                cur.eq(self.wdata.word_select(w_idx, 8)),
                                w_idx.eq(w_idx + 1),
                            ]
                            m.next = "SEND"
                        with m.Elif(self.rlen != 0):
                            m.next = "RSTART"
                        with m.Else():
                            m.next = "STOP0"
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            with m.State("RSTART"):  # repeated start: sda high -> scl high -> sda low -> scl low
                with m.If(cnt == 0):
                    m.d.sync += cnt.eq(half)
                    with m.If(ph == 0):
                        m.d.sync += [self.sda_o.eq(1), self.scl_o.eq(1), ph.eq(1)]
                    with m.Elif(ph == 1):
                        m.d.sync += [self.sda_o.eq(0), ph.eq(2)]
                    with m.Else():
                        m.d.sync += [self.scl_o.eq(0), ph.eq(0),
                                     cur.eq((self.dev << 1) | 1), bit.eq(0),
                                     reading.eq(1)]
                        m.next = "SEND"
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            with m.State("RECV"):
                with m.If(cnt == 0):
                    m.d.sync += cnt.eq(half)
                    with m.If(ph == 0):
                        m.d.sync += [self.sda_o.eq(1), ph.eq(1)]
                    with m.Elif(ph == 1):
                        m.d.sync += [self.scl_o.eq(1), ph.eq(2)]
                    with m.Else():
                        # end of SCL-high window: sample the read bit now
                        m.d.sync += [self.scl_o.eq(0), ph.eq(0),
                                     rsh.eq((rsh << 1) | self.sda_i)]
                        with m.If(bit == 7):
                            m.d.sync += self.rdata.word_select(r_idx, 8).eq(
                                (rsh << 1) | self.sda_i)
                            m.next = "PUT_ACK"
                        with m.Else():
                            m.d.sync += bit.eq(bit + 1)
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            with m.State("PUT_ACK"):
                with m.If(cnt == 0):
                    m.d.sync += cnt.eq(half)
                    with m.If(ph == 0):
                        # ACK (pull low) for all but last byte; last -> NACK
                        m.d.sync += [
                            self.sda_o.eq(r_idx + 1 == self.rlen), ph.eq(1)]
                    with m.Elif(ph == 1):
                        m.d.sync += [self.scl_o.eq(1), ph.eq(2)]
                    with m.Else():
                        m.d.sync += [self.scl_o.eq(0), ph.eq(0), bit.eq(0)]
                        with m.If(r_idx + 1 == self.rlen):
                            m.next = "STOP0"
                        with m.Else():
                            m.d.sync += [r_idx.eq(r_idx + 1), rsh.eq(0)]
                            m.next = "RECV"
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            with m.State("STOP0"):
                with m.If(cnt == 0):
                    m.d.sync += [self.sda_o.eq(0), self.scl_o.eq(0), cnt.eq(half),
                                 ph.eq(1)]
                    m.next = "STOP1"
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

            with m.State("STOP1"):
                with m.If(cnt == 0):
                    m.d.sync += cnt.eq(half)
                    with m.If(ph == 1):
                        m.d.sync += [self.scl_o.eq(1), ph.eq(2)]
                    with m.Else():
                        m.d.sync += [self.sda_o.eq(1), self.done.eq(1),
                                     self.busy.eq(0)]
                        m.next = "IDLE"
                with m.Else():
                    m.d.sync += cnt.eq(cnt - 1)

        return m


class SensorPoller(Elaboratable):
    """Periodic SHTC3 + IMU + MAG reads; *_valid flags mark real data."""

    SHTC3 = 0x70
    IMU = 0x68
    MAG = 0x30

    def __init__(self, clk_hz: int = 80_000_000, poll_ms: int = 250) -> None:
        self.i2c = I2cMaster(clk_hz)
        self.poll_cycles = clk_hz * poll_ms // 1000
        self.ms = clk_hz // 1000

        self.temp_raw = Signal(16, name="sns_temp_raw")
        self.rh_raw = Signal(16, name="sns_rh_raw")
        self.temp_valid = Signal(name="sns_temp_valid")
        self.imu_id = Signal(8, name="sns_imu_id")
        self.imu_valid = Signal(name="sns_imu_valid")
        self.mag_id = Signal(8, name="sns_mag_id")
        self.mag_valid = Signal(name="sns_mag_valid")

        self.sda_o = Signal(init=1, name="sns_sda_o")
        self.scl_o = Signal(init=1, name="sns_scl_o")
        self.sda_i = Signal(name="sns_sda_i")

    def elaborate(self, platform) -> Module:
        m = Module()
        i2c = self.i2c
        m.submodules.i2c = i2c
        m.d.comb += [
            self.sda_o.eq(i2c.sda_o), self.scl_o.eq(i2c.scl_o),
            i2c.sda_i.eq(self.sda_i),
        ]

        timer = Signal(range(self.poll_cycles))
        wait = Signal(24)
        rb = Signal(48)
        crc_t = _crc8_2b(m, rb[0:8], rb[8:16], "ct")
        crc_h = _crc8_2b(m, rb[24:32], rb[32:40], "ch")

        m.d.sync += i2c.req.eq(0)

        def i2c_start(dev, wlen, wdata, rlen):
            return [i2c.dev.eq(dev), i2c.wlen.eq(wlen), i2c.wdata.eq(wdata),
                    i2c.rlen.eq(rlen), i2c.req.eq(1)]

        with m.FSM(name="sns_fsm"):
            with m.State("WAIT_POLL"):
                with m.If(timer == self.poll_cycles - 1):
                    m.d.sync += timer.eq(0)
                    m.next = "S_WAKE"
                with m.Else():
                    m.d.sync += timer.eq(timer + 1)

            with m.State("S_WAKE"):
                with m.If(~i2c.busy & ~i2c.req):
                    m.d.sync += i2c_start(self.SHTC3, 2, 0x1735, 0)  # MSB first: 0x3517
                with m.Elif(i2c.done):
                    m.d.sync += wait.eq(self.ms)   # >0.24 ms SHTC3 wake time
                    m.next = "S_MEAS"

            with m.State("S_MEAS"):
                with m.If(wait != 0):
                    m.d.sync += wait.eq(wait - 1)
                with m.Elif(~i2c.busy & ~i2c.req):
                    m.d.sync += i2c_start(self.SHTC3, 2, 0xA27C, 0)  # 0x7CA2
                with m.Elif(i2c.done):
                    m.d.sync += wait.eq(13 * self.ms)
                    m.next = "S_READ"

            with m.State("S_READ"):
                with m.If(wait != 0):
                    m.d.sync += wait.eq(wait - 1)
                with m.Elif(~i2c.busy & ~i2c.req):
                    m.d.sync += i2c_start(self.SHTC3, 0, 0, 6)
                with m.Elif(i2c.done):
                    m.d.sync += rb.eq(i2c.rdata)
                    m.next = "S_CHECK"

            with m.State("S_CHECK"):
                m.d.sync += [
                    self.temp_valid.eq(~i2c.nack & (crc_t == rb[16:24])
                                       & (crc_h == rb[40:48])),
                    self.temp_raw.eq(rb[0:16]),
                    self.rh_raw.eq(rb[24:40]),
                ]
                m.next = "S_IMU"

            with m.State("S_IMU"):
                with m.If(~i2c.busy & ~i2c.req):
                    m.d.sync += i2c_start(self.IMU, 1, 0x75, 1)  # WHO_AM_I
                with m.Elif(i2c.done):
                    m.d.sync += [self.imu_valid.eq(~i2c.nack),
                                 self.imu_id.eq(i2c.rdata[0:8])]
                    m.next = "S_MAG"

            with m.State("S_MAG"):
                with m.If(~i2c.busy & ~i2c.req):
                    m.d.sync += i2c_start(self.MAG, 1, 0x2F, 1)  # PRODUCT_ID
                with m.Elif(i2c.done):
                    m.d.sync += [self.mag_valid.eq(~i2c.nack),
                                 self.mag_id.eq(i2c.rdata[0:8])]
                    m.next = "WAIT_POLL"

        return m


def _crc8_2b(m: Module, b0, b1, prefix: str) -> Signal:
    """Combinational CRC-8 (poly 0x31, init 0xFF) over two 8-bit Values.

    Staged through intermediate signals: a nested expression DAG here makes
    the DSL's rhs check traverse it exponentially (elaboration never ends).
    """
    crc = Const(0xFF, 8)
    stage = 0
    for byte in (b0, b1):
        for k in range(8):
            msb = crc[7] ^ byte[7 - k]
            sh = (crc << 1)[0:8]
            nxt = Signal(8, name=f"{prefix}_s{stage}")
            m.d.comb += nxt.eq(Mux(msb, sh ^ 0x31, sh))
            crc = nxt
            stage += 1
    return crc
