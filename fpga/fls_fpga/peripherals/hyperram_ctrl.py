"""Dual-CS 64 MB (2 x 32 MB IS66WVH32M8DBLL) HyperRAM controller for Slow-Time Doppler frames."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal


class HyperRamController(Elaboratable):
    """Drives HR_CS0_N/HR_CS1_N, HR_CK, HR_RWDS, and 8-bit bidirectional HR_DQ bus (ADR-0036)."""

    def __init__(self, latency_cycles: int = 6) -> None:
        if latency_cycles < 2:
            raise ValueError("latency_cycles must be >= 2")
        self.latency_cycles = latency_cycles

        # User memory command interface (26-bit byte-pair address: bit 25 selects U20 CS0 vs U21 CS1)
        self.req_valid = Signal(name="hr_req_valid")
        self.req_write = Signal(name="hr_req_write")
        self.req_addr = Signal(26, name="hr_req_addr")
        self.req_wdata = Signal(16, name="hr_req_wdata")
        self.req_ready = Signal(name="hr_req_ready")
        self.resp_valid = Signal(name="hr_resp_valid")
        self.resp_rdata = Signal(16, name="hr_resp_rdata")

        # External HyperBus pins
        self.cs0_n = Signal(init=1, name="hr_cs0_n")
        self.cs1_n = Signal(init=1, name="hr_cs1_n")
        self.ck = Signal(init=0, name="hr_ck")
        self.rwds_o = Signal(init=0, name="hr_rwds_o")
        self.rwds_oe = Signal(init=0, name="hr_rwds_oe")
        self.rwds_i = Signal(init=0, name="hr_rwds_i")
        self.dq_o = Signal(8, name="hr_dq_o")
        self.dq_oe = Signal(init=0, name="hr_dq_oe")
        self.dq_i = Signal(8, name="hr_dq_i")

    def elaborate(self, platform) -> Module:
        m = Module()
        ca = Signal(48)
        ca_idx = Signal(3)
        lat_cnt = Signal(range(self.latency_cycles * 2 + 2))
        is_write = Signal()
        chip_sel = Signal()
        wdata_reg = Signal(16)
        rdata_hi = Signal(8)
        byte_phase = Signal()

        m.d.sync += self.resp_valid.eq(0)

        with m.FSM(name="hyperram_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.req_ready.eq(1)
                m.d.sync += [
                    self.cs0_n.eq(1),
                    self.cs1_n.eq(1),
                    self.ck.eq(0),
                    self.dq_oe.eq(0),
                    self.rwds_oe.eq(0),
                ]
                with m.If(self.req_valid):
                    # HyperBus 48-bit CA: [47]=R(1)/W(0), [46]=Mem(0), [45]=Linear(1), [44:16]=row/upper, [2:0]=lower
                    rw_bit = ~self.req_write
                    ca_word = (rw_bit << 47) | (1 << 45) | ((self.req_addr[3:25] & 0x3FFFFF) << 16) | self.req_addr[:3]
                    m.d.sync += [
                        ca.eq(ca_word),
                        ca_idx.eq(5),
                        is_write.eq(self.req_write),
                        chip_sel.eq(self.req_addr[25]),
                        wdata_reg.eq(self.req_wdata),
                        self.cs0_n.eq(self.req_addr[25]),
                        self.cs1_n.eq(~self.req_addr[25]),
                        self.dq_oe.eq(1),
                    ]
                    m.next = "CA_PHASE"

            with m.State("CA_PHASE"):
                # Transmit 6 Command-Address bytes MSB-first toggling CK
                byte_val = (ca >> (ca_idx * 8))[:8]
                m.d.sync += [self.dq_o.eq(byte_val), self.ck.eq(~self.ck)]
                with m.If(ca_idx == 0):
                    m.d.sync += [
                        lat_cnt.eq(self.latency_cycles),
                        self.dq_oe.eq(is_write),
                        self.rwds_oe.eq(is_write),
                        self.rwds_o.eq(0),
                    ]
                    m.next = "LATENCY"
                with m.Else():
                    m.d.sync += ca_idx.eq(ca_idx - 1)

            with m.State("LATENCY"):
                m.d.sync += self.ck.eq(~self.ck)
                with m.If(lat_cnt == 0):
                    m.d.sync += byte_phase.eq(0)
                    m.next = "DATA_XFER"
                with m.Else():
                    m.d.sync += lat_cnt.eq(lat_cnt - 1)

            with m.State("DATA_XFER"):
                m.d.sync += self.ck.eq(~self.ck)
                with m.If(is_write):
                    with m.If(~byte_phase):
                        m.d.sync += [self.dq_o.eq(wdata_reg[8:16]), byte_phase.eq(1)]
                    with m.Else():
                        m.d.sync += [self.dq_o.eq(wdata_reg[:8]), self.resp_valid.eq(1)]
                        m.next = "DONE"
                with m.Else():
                    with m.If(~byte_phase):
                        m.d.sync += [rdata_hi.eq(self.dq_i), byte_phase.eq(1)]
                    with m.Else():
                        m.d.sync += [
                            self.resp_rdata.eq((rdata_hi << 8) | self.dq_i),
                            self.resp_valid.eq(1),
                        ]
                        m.next = "DONE"

            with m.State("DONE"):
                m.d.sync += [
                    self.cs0_n.eq(1),
                    self.cs1_n.eq(1),
                    self.ck.eq(0),
                    self.dq_oe.eq(0),
                    self.rwds_oe.eq(0),
                ]
                m.next = "IDLE"

        return m
