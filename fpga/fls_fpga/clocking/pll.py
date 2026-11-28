"""Lattice ECP5 EHXPLLL 16.384 MHz -> 98.304 MHz (x6) DSP clock multiplier (ADR-0036)."""

from __future__ import annotations

from amaranth import Const, Elaboratable, Instance, Module, Signal


class Ecp5Pll98M(Elaboratable):
    """Generates coherent 98.304 MHz DSP clock from 16.384 MHz TCXO (VCO = 589.824 MHz, in 400..800 MHz)."""

    def __init__(self, use_hard_pll: bool = False) -> None:
        self.use_hard_pll = use_hard_pll
        self.clk_in = Signal(name="pll_clk16m")
        self.clk_98m = Signal(name="pll_clk98m")
        self.locked = Signal(init=1, name="pll_locked")

    def elaborate(self, platform) -> Module:
        m = Module()
        if self.use_hard_pll:
            # ECP5 EHXPLLL: f_in=16.384 MHz, CLKI_DIV=1, CLKFB_DIV=6, CLKOP_DIV=6 -> f_vco=589.824, f_out=98.304 MHz
            clk_fb = Signal()
            m.submodules.ehxplll = Instance(
                "EHXPLLL",
                p_PLLRST_ENA="DISABLED",
                p_INTFB_WAKE="DISABLED",
                p_STDBY_ENABLE="DISABLED",
                p_DPHASE_SOURCE="DISABLED",
                p_CLKOP_FPHASE=0,
                p_CLKOP_CPHASE=2,
                p_OUTDIVIDER_MUXA="DIVA",
                p_CLKOP_ENABLE="ENABLED",
                p_CLKOP_DIV=6,
                p_CLKFB_DIV=6,
                p_CLKI_DIV=1,
                p_FEEDBK_PATH="INT_OP",
                i_CLKI=self.clk_in,
                i_CLKFB=clk_fb,
                i_RST=Const(0),
                i_STDBY=Const(0),
                i_PHASESEL0=Const(0),
                i_PHASESEL1=Const(0),
                i_PHASEDIR=Const(0),
                i_PHASESTEP=Const(0),
                i_PHASELOADREG=Const(0),
                i_PLLWAKESYNC=Const(0),
                i_ENCLKOP=Const(0),
                o_CLKOP=self.clk_98m,
                o_CLKINTFB=clk_fb,
                o_LOCK=self.locked,
            )
        else:
            m.d.comb += [self.clk_98m.eq(self.clk_in), self.locked.eq(1)]
        return m
