"""Periodic I2C telemetry poller for IMU (0x68), Mag (0x30), ADS1115 (0x48), and HDC2080 (0x40)."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal

from .i2c_master import I2cMaster
from .sensor_hub import I2C_ADDR_ADC, I2C_ADDR_HUM, I2C_ADDR_IMU, I2C_ADDR_MAG


class TelemetryPoller(Elaboratable):
    """Polls all 4 carrier I2C sensors round-robin and latches live telemetry + online status mask."""

    def __init__(self, i2c_clk_div: int = 8) -> None:
        self.i2c_clk_div = i2c_clk_div
        self.poll_start = Signal(name="tel_poll_start")
        self.poll_done = Signal(name="tel_poll_done")
        self.busy = Signal(name="tel_busy")

        # Bitmask: [0]=IMU 0x68, [1]=Mag 0x30, [2]=ADS1115 0x48, [3]=HDC2080 0x40
        self.sensors_online = Signal(4, name="tel_sensors_online")
        self.imu_raw = Signal(8, name="tel_imu_raw")
        self.mag_raw = Signal(8, name="tel_mag_raw")
        self.adc_raw = Signal(16, name="tel_adc_raw")
        self.hum_raw = Signal(8, name="tel_hum_raw")

        # Open-drain I2C bus interface (SENS_SDA + I2C_SCL)
        self.scl_oe = Signal(name="tel_scl_oe")
        self.sda_oe = Signal(name="tel_sda_oe")
        self.sda_in = Signal(init=1, name="tel_sda_in")

    def elaborate(self, platform) -> Module:
        m = Module()
        i2c = I2cMaster(clk_div=self.i2c_clk_div)
        m.submodules.i2c = i2c
        m.d.comb += [self.scl_oe.eq(i2c.scl_oe), self.sda_oe.eq(i2c.sda_oe), i2c.sda_in.eq(self.sda_in)]

        step = Signal(2)
        m.d.sync += self.poll_done.eq(0)

        with m.FSM(name="telemetry_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                with m.If(self.poll_start):
                    m.d.sync += [step.eq(0), self.sensors_online.eq(0)]
                    m.next = "ISSUE"

            with m.State("ISSUE"):
                m.d.comb += [self.busy.eq(1), i2c.start.eq(1), i2c.rw.eq(1), i2c.probe_only.eq(0)]
                with m.Switch(step):
                    with m.Case(0):
                        m.d.comb += i2c.addr7.eq(I2C_ADDR_IMU)
                    with m.Case(1):
                        m.d.comb += i2c.addr7.eq(I2C_ADDR_MAG)
                    with m.Case(2):
                        m.d.comb += i2c.addr7.eq(I2C_ADDR_ADC)
                    with m.Case(3):
                        m.d.comb += i2c.addr7.eq(I2C_ADDR_HUM)
                m.next = "WAIT"

            with m.State("WAIT"):
                m.d.comb += self.busy.eq(1)
                with m.If(i2c.done):
                    with m.Switch(step):
                        with m.Case(0):
                            m.d.sync += [self.sensors_online[0].eq(i2c.ack_ok), self.imu_raw.eq(i2c.rx_data)]
                        with m.Case(1):
                            m.d.sync += [self.sensors_online[1].eq(i2c.ack_ok), self.mag_raw.eq(i2c.rx_data)]
                        with m.Case(2):
                            m.d.sync += [self.sensors_online[2].eq(i2c.ack_ok), self.adc_raw.eq(i2c.rx_data << 8)]
                        with m.Case(3):
                            m.d.sync += [self.sensors_online[3].eq(i2c.ack_ok), self.hum_raw.eq(i2c.rx_data)]
                    with m.If(step == 3):
                        m.d.sync += self.poll_done.eq(1)
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += step.eq(step + 1)
                        m.next = "ISSUE"

        return m
