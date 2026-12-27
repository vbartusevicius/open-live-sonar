"""ECP5 hardware pin adapter binding SonarCore to exact carrier / carrier-128 LPF port names."""

from __future__ import annotations

from amaranth import ClockDomain, ClockSignal, Elaboratable, Module, Signal

from ..comms.eth_mac import RgmiiPacketMac
from ..comms.rgmii_phy import RgmiiIoLogic
from ..core.builder import SonarCore


class Ecp5CarrierTop(Elaboratable):
    """Adapts platform-independent SonarCore signals to exact Colorlight i9 + carrier PCB pins."""

    def __init__(self, core: SonarCore) -> None:
        self.core = core
        self.profile = core.profile

        self.FPGA_CLK16M = Signal(name="FPGA_CLK16M")
        self.SUB_OSC = Signal(name="SUB_OSC")
        self.BUCK_SYNC_2M = Signal(name="BUCK_SYNC_2M")
        self.IMU_CLK32K = Signal(name="IMU_CLK32K")
        self.LO_S0_FPGA = Signal(name="LO_S0_FPGA")
        self.LO_S1_FPGA = Signal(name="LO_S1_FPGA")
        self.SCLK_FPGA = Signal(name="SCLK_FPGA")
        self.SYNC_FPGA = Signal(name="SYNC_FPGA")
        din_name = "SPI_DIN_FPGA" if "SPI_DIN_FPGA" in self.profile.signal_to_ball else "SPI_DIN"
        self.SPI_DIN = Signal(name=din_name)
        self.CAL_DRV = Signal(name="CAL_DRV")
        self.HV_TRIP_N = Signal(name="HV_TRIP_N")
        self.HV_BST_EN = Signal(name="HV_BST_EN")
        self.TX_INA = Signal(name="TX_INA")
        self.TX_INB = Signal(name="TX_INB")
        self.HUM_INT = Signal(name="HUM_INT")
        self.I2C_SCL = Signal(name="I2C_SCL")
        self.SENS_SDA = Signal(name="SENS_SDA")
        self.HR_CS0_N = Signal(name="HR_CS0_N")
        self.HR_CS1_N = Signal(name="HR_CS1_N")
        self.HR_CK_FPGA = Signal(name="HR_CK_FPGA")
        self.ETH_RST_N = Signal(name="ETH_RST_N")
        self.ETH_MDC = Signal(name="ETH_MDC")
        self.ETH_MDIO = Signal(name="ETH_MDIO")
        self.ETH_TX_CLK = Signal(name="ETH_TX_CLK")
        self.ETH_TX_CTL = Signal(name="ETH_TX_CTL")
        self.ETH_TXD = [Signal(name=f"ETH_TXD{i}") for i in range(4)]
        self.ETH_RX_CLK = Signal(name="ETH_RX_CLK")
        self.ETH_RX_CTL = Signal(name="ETH_RX_CTL")
        self.ETH_RXD = [Signal(name=f"ETH_RXD{i}") for i in range(4)]
        self.FLASH_CS_N = Signal(name="FLASH_CS_N")
        self.FLASH_MOSI = Signal(name="FLASH_MOSI")
        self.FLASH_MISO = Signal(name="FLASH_MISO")
        self.USER_LED_N = Signal(name="USER_LED_N")

        self.slot_cs = [Signal(name=f"S{s}_CS") for s in range(1, self.profile.slots + 1)]
        self.slot_drdy = [Signal(name=f"S{s}_DRDY") for s in range(1, self.profile.slots + 1)]
        self.slot_sda = [Signal(name=f"S{s}_SDA") for s in range(1, self.profile.slots + 1)]
        self.slot_dout = [
            [Signal(name=f"S{s}_DOUT{d}") for d in range(8)]
            for s in range(1, self.profile.slots + 1)
        ]
        self.slot_clk_en_n = (
            [Signal(name=f"S{s}_CLK_EN_N") for s in range(1, self.profile.slots + 1)]
            if self.profile.has_per_slot_clk_gate
            else []
        )

        self._ports: list[Signal] = [
            self.FPGA_CLK16M, self.SUB_OSC, self.BUCK_SYNC_2M, self.IMU_CLK32K,
            self.LO_S0_FPGA, self.LO_S1_FPGA, self.SCLK_FPGA, self.SYNC_FPGA,
            self.SPI_DIN, self.CAL_DRV, self.HV_TRIP_N, self.HV_BST_EN,
            self.TX_INA, self.TX_INB, self.HUM_INT, self.I2C_SCL, self.SENS_SDA,
            self.HR_CS0_N, self.HR_CS1_N, self.HR_CK_FPGA,
            self.ETH_RST_N, self.ETH_MDC, self.ETH_MDIO, self.ETH_TX_CLK, self.ETH_TX_CTL, *self.ETH_TXD,
            self.ETH_RX_CLK, self.ETH_RX_CTL, *self.ETH_RXD,
            self.FLASH_CS_N, self.FLASH_MOSI, self.FLASH_MISO, self.USER_LED_N,
            *self.slot_cs, *self.slot_drdy, *self.slot_sda,
            *(sig for lanes in self.slot_dout for sig in lanes),
            *self.slot_clk_en_n,
        ]

    def ports(self) -> list[Signal]:
        return list(self._ports)

    def port_names(self) -> set[str]:
        return {p.name for p in self._ports}

    def elaborate(self, platform) -> Module:
        m = Module()
        m.domains.sync = ClockDomain("sync")
        m.d.comb += ClockSignal("sync").eq(self.FPGA_CLK16M)
        # Provisional: legacy 16 MHz top has no dedicated 125 MHz Ethernet
        # clock pins routed; eth domains hang off the sys clock until this
        # design migrates to the MimoTop clock plan (docs/fpga-mimo.md).
        m.domains.eth_tx = ClockDomain("eth_tx")
        m.domains.eth_rx = ClockDomain("eth_rx")
        m.d.comb += [
            ClockSignal("eth_tx").eq(self.FPGA_CLK16M),
            ClockSignal("eth_rx").eq(self.ETH_RX_CLK),
        ]
        # PHY reset stretch: hold B50612D in reset ~10 ms after config done.
        phy_rst_cnt = Signal(21)
        self._phy_rst_n = Signal(name="phy_rst_n")
        with m.If(~phy_rst_cnt.all()):
            m.d.sync += phy_rst_cnt.eq(phy_rst_cnt + 1)
        m.d.comb += self._phy_rst_n.eq(phy_rst_cnt.all())
        m.submodules.core = self.core
        io = RgmiiIoLogic(use_iologic=False)
        mac = RgmiiPacketMac()
        m.submodules.rgmii_io = io
        m.submodules.rgmii_mac = mac

        c = self.core
        sub = c.sub
        m.d.comb += [
            c.sub_osc.eq(self.SUB_OSC),
            c.hv_trip_n.eq(self.HV_TRIP_N),
            c.hum_int.eq(self.HUM_INT),
            self.BUCK_SYNC_2M.eq(sub.clock_tree.buck_sync_2m),
            self.IMU_CLK32K.eq(sub.clock_tree.imu_clk32k),
            self.LO_S0_FPGA.eq(sub.clock_tree.lo_s0),
            self.LO_S1_FPGA.eq(sub.clock_tree.lo_s1),
            self.SCLK_FPGA.eq(sub.rx_bank.sclk),
            self.SYNC_FPGA.eq(c.sync_out),
            self.SPI_DIN.eq(sub.rx_bank.din),
            self.CAL_DRV.eq(c.cal_drv),
            self.HV_BST_EN.eq(sub.safety.hv_bst_en_safe),
            self.TX_INA.eq(sub.pulser.tx_ina),
            self.TX_INB.eq(sub.pulser.tx_inb),
            self.I2C_SCL.eq(~(sub.sensor_hub.scl_oe | sub.telemetry.scl_oe)),
            sub.sensor_hub.sens_sda_in.eq(self.SENS_SDA),
            sub.telemetry.sda_in.eq(self.SENS_SDA),
            self.HR_CS0_N.eq(sub.hyperram.cs0_n),
            self.HR_CS1_N.eq(sub.hyperram.cs1_n),
            self.HR_CK_FPGA.eq(sub.hyperram.ck),
            self.ETH_RST_N.eq(self._phy_rst_n),
            self.ETH_MDC.eq(sub.mdio.mdc),
            sub.mdio.mdio_i.eq(self.ETH_MDIO),
            self.ETH_TX_CLK.eq(io.txc_o),
            self.ETH_TX_CTL.eq(io.tx_ctl_o),
            io.rxc_i.eq(self.ETH_RX_CLK),
            io.rx_ctl_i.eq(self.ETH_RX_CTL),
            sub.rgmii_rx.rx_valid.eq(mac.rx_valid),
            sub.rgmii_rx.rx_byte_in.eq(mac.rx_byte),
            sub.rgmii_rx.rx_last.eq(mac.rx_last),
            mac.rx_dv_i.eq(io.rx_dv),
            mac.rx_err_i.eq(io.rx_err),
            mac.rx_byte_i.eq(io.rx_byte),
            mac.tx_w_en.eq(sub.rgmii_tx.out_valid),
            mac.tx_w_data.eq(sub.rgmii_tx.out_byte),
            mac.tx_w_last.eq(sub.rgmii_tx.out_last),
            sub.rgmii_tx.out_ready.eq(mac.tx_w_ready),
            io.tx_en.eq(mac.tx_en),
            io.tx_err.eq(mac.tx_err),
            io.tx_byte.eq(mac.tx_byte),
            sub.pll.clk_in.eq(self.FPGA_CLK16M),
            self.FLASH_CS_N.eq(sub.spi_flash.cs_n),
            self.FLASH_MOSI.eq(sub.spi_flash.mosi),
            sub.spi_flash.miso.eq(self.FLASH_MISO),
            self.USER_LED_N.eq(c.user_led_n),
        ]
        for i in range(4):
            m.d.comb += [
                self.ETH_TXD[i].eq(io.txd_o[i]),
                io.rxd_i[i].eq(self.ETH_RXD[i]),
            ]
        for s in range(self.profile.slots):
            m.d.comb += [
                self.slot_cs[s].eq(sub.rx_bank.cs_n[s]),
                sub.rx_bank.drdy_n[s].eq(self.slot_drdy[s]),
                sub.sensor_hub.slot_sda_in[s].eq(self.slot_sda[s]),
            ]
            for d in range(8):
                m.d.comb += sub.rx_bank.dout_lanes[s][d].eq(self.slot_dout[s][d])
            if self.profile.has_per_slot_clk_gate:
                m.d.comb += self.slot_clk_en_n[s].eq(sub.clock_gate.clk_en_n[s])

        return m
