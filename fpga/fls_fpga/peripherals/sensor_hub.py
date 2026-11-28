"""Modular slot EEPROM presence prober (24LC02B 0x50 on S1..S4_SDA) and carrier sensor I2C hub."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal

from .i2c_master import I2cMaster

# Verified carrier I2C addresses (hardware/pipeline/tests/test_pinout_and_polarity.py)
I2C_ADDR_MAG = 0x30      # U51 MMC5983MA
I2C_ADDR_HUM = 0x40      # U54 HDC2080
I2C_ADDR_ADC = 0x48      # U52 ADS1115 (HV+, HV-, TX NTC, Bezel water NTC)
I2C_ADDR_EEPROM = 0x50   # U511 24LC02B per-slot ID/cal EEPROM
I2C_ADDR_DAC = 0x60      # U60 MCP4725 HV setpoint DAC
I2C_ADDR_IMU = 0x68      # U50 ICM-42688-P


class SensorHub(Elaboratable):
    """Probes 1..4 RX slots for EEPROM ACK and manages shared I2C_SCL / SENS_SDA telemetry bus."""

    def __init__(self, slots: int = 1, i2c_clk_div: int = 4) -> None:
        if slots not in (1, 4):
            raise ValueError("SensorHub supports 1 or 4 slots")
        self.slots = slots
        self.i2c_clk_div = i2c_clk_div

        self.probe_start = Signal(name="probe_start")
        self.dac_update = Signal(name="dac_update")
        self.dac_code = Signal(8, name="dac_code")

        self.probe_done = Signal(name="probe_done")
        self.slot_present_mask = Signal(slots, name="slot_present_mask")
        self.dac_done = Signal(name="dac_done")

        # Shared SCL + per-slot SDA lines + carrier SENS_SDA line
        self.scl_oe = Signal(name="hub_scl_oe")
        self.slot_sda_oe = Signal(slots, name="hub_slot_sda_oe")
        self.slot_sda_in = Signal(slots, init=(1 << slots) - 1, name="hub_slot_sda_in")
        self.sens_sda_oe = Signal(name="hub_sens_sda_oe")
        self.sens_sda_in = Signal(init=1, name="hub_sens_sda_in")

    def elaborate(self, platform) -> Module:
        m = Module()
        i2c = I2cMaster(clk_div=self.i2c_clk_div)
        m.submodules.i2c = i2c

        cur_slot = Signal(range(max(2, self.slots)))
        use_sens_bus = Signal()
        detected = Signal(self.slots)

        m.d.comb += self.scl_oe.eq(i2c.scl_oe)
        with m.If(use_sens_bus):
            m.d.comb += [
                self.sens_sda_oe.eq(i2c.sda_oe),
                i2c.sda_in.eq(self.sens_sda_in),
            ]
        with m.Else():
            for idx in range(self.slots):
                with m.If(cur_slot == idx):
                    m.d.comb += [
                        self.slot_sda_oe[idx].eq(i2c.sda_oe),
                        i2c.sda_in.eq(self.slot_sda_in[idx]),
                    ]

        m.d.sync += [self.probe_done.eq(0), self.dac_done.eq(0)]

        with m.FSM(name="sensor_hub_fsm"):
            with m.State("IDLE"):
                m.d.comb += i2c.start.eq(0)
                with m.If(self.probe_start):
                    m.d.sync += [cur_slot.eq(0), detected.eq(0), use_sens_bus.eq(0)]
                    m.next = "PROBE_START"
                with m.Elif(self.dac_update):
                    m.d.sync += use_sens_bus.eq(1)
                    m.next = "DAC_START"

            with m.State("PROBE_START"):
                m.d.comb += [
                    i2c.start.eq(1),
                    i2c.addr7.eq(I2C_ADDR_EEPROM),
                    i2c.rw.eq(0),
                    i2c.probe_only.eq(1),
                ]
                m.next = "PROBE_WAIT"

            with m.State("PROBE_WAIT"):
                with m.If(i2c.done):
                    next_mask = Signal(self.slots)
                    m.d.comb += next_mask.eq(detected | (i2c.ack_ok << cur_slot))
                    m.d.sync += detected.eq(next_mask)
                    with m.If(cur_slot == self.slots - 1):
                        m.d.sync += [self.slot_present_mask.eq(next_mask), self.probe_done.eq(1)]
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += cur_slot.eq(cur_slot + 1)
                        m.next = "PROBE_START"

            with m.State("DAC_START"):
                m.d.comb += [
                    i2c.start.eq(1),
                    i2c.addr7.eq(I2C_ADDR_DAC),
                    i2c.rw.eq(0),
                    i2c.probe_only.eq(0),
                    i2c.tx_data.eq(self.dac_code),
                ]
                m.next = "DAC_WAIT"

            with m.State("DAC_WAIT"):
                with m.If(i2c.done):
                    m.d.sync += self.dac_done.eq(1)
                    m.next = "IDLE"

        return m
