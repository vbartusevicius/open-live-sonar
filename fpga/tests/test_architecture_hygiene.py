"""Architecture hygiene, SOLID/OCP extendability, file-length budget, and carrier.py pin parity tests."""

from __future__ import annotations

import sys
from pathlib import Path

from amaranth import Module, Signal
from amaranth.back import rtlil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from fls_fpga.core.builder import SonarGatewareBuilder
from fls_fpga.domain.interfaces import ISafetyInterlock, IWaveformStrategy
from fls_fpga.dsp.beamformer import RawIqPassthroughStrategy
from fls_fpga.platform.board_profile import BoardProfileFactory
from fls_fpga.platform.lpf_generator import LpfGenerator


def test_file_line_budgets_enforced():
    """Enforce AGENTS.md rule: <= 400 lines per production file, <= 600 lines per test file."""
    prod_roots = [
        ROOT / "fpga" / "fls_fpga", ROOT / "dsp" / "include", ROOT / "dsp" / "src",
        ROOT / "tools" / "protocol", ROOT / "sim" / "fls_sim",
    ]
    for base in prod_roots:
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".hpp", ".cpp") and "tests" not in path.parts:
                lines = len(path.read_text(encoding="utf-8").splitlines())
                assert lines <= 400, f"{path.relative_to(ROOT)} has {lines} lines (> 400)"

    test_roots = [ROOT / "fpga" / "tests", ROOT / "dsp" / "tests", ROOT / "tools" / "protocol" / "tests", ROOT / "sim" / "tests"]
    for base in test_roots:
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".cpp"):
                lines = len(path.read_text(encoding="utf-8").splitlines())
                assert lines <= 600, f"{path.relative_to(ROOT)} has {lines} lines (> 600)"


def test_carrier_32ch_and_128ch_pin_parity_and_lpf_generation():
    for channels in (32, 128):
        profile = BoardProfileFactory.create(channels)
        assert profile.channels == channels
        assert profile.slots == channels // 32
        assert profile.signal_to_ball["FPGA_CLK16M"] == "J20"
        assert profile.signal_to_ball["SUB_OSC"] == "J19"
        assert 41 not in profile.signal_to_sodimm.values()
        assert profile.has_per_slot_clk_gate is (channels == 128)

        top = SonarGatewareBuilder(channels=channels).build_ecp5_top()
        port_names = top.port_names()
        all_pins = profile.all_pins
        missing = port_names - set(all_pins.keys())
        assert not missing, f"{channels}ch top ports missing from BoardProfile: {missing}"
        il_text = rtlil.convert(top, name=f"check_{channels}ch", ports=top.ports())
        assert f"module \\check_{channels}ch" in il_text

        lpf = LpfGenerator(profile).render(active_ports=port_names)
        assert 'LOCATE COMP "FPGA_CLK16M" SITE "J20";' in lpf
        assert 'LOCATE COMP "SUB_OSC" SITE "J19";' in lpf
        if channels == 128:
            for s in range(1, 5):
                assert f'LOCATE COMP "S{s}_CLK_EN_N"' in lpf
        else:
            assert "S1_CLK_EN_N" not in lpf


def test_ocp_and_liskov_extendability_via_builder():
    """Verify custom ISafetyInterlock, IWaveformStrategy, and IBeamformerStrategy plug in cleanly (OCP/LSP)."""

    class CustomWatchdogInterlock(ISafetyInterlock):
        def __init__(self) -> None:
            self._tripped = Signal()
            self._rearm = Signal()

        @property
        def name(self) -> str:
            return "watchdog"

        @property
        def bit_index(self) -> int:
            return 5

        @property
        def tripped(self) -> Signal:
            return self._tripped

        @property
        def rearm(self) -> Signal:
            return self._rearm

        def elaborate(self, platform) -> Module:
            return Module()

    class CustomBarkerWaveform(IWaveformStrategy):
        def __init__(self) -> None:
            self._start = Signal()
            self._abort = Signal()
            self._burst_cycles = Signal(16)
            self._tx_a_req = Signal()
            self._tx_b_req = Signal()
            self._active = Signal()
            self._done = Signal()

        @property
        def start(self) -> Signal: return self._start
        @property
        def abort(self) -> Signal: return self._abort
        @property
        def burst_cycles(self) -> Signal: return self._burst_cycles
        @property
        def tx_a_req(self) -> Signal: return self._tx_a_req
        @property
        def tx_b_req(self) -> Signal: return self._tx_b_req
        @property
        def active(self) -> Signal: return self._active
        @property
        def done(self) -> Signal: return self._done

        def elaborate(self, platform) -> Module:
            return Module()

    top = (
        SonarGatewareBuilder(channels=128)
        .with_extra_interlock(CustomWatchdogInterlock())
        .with_extra_waveform(CustomBarkerWaveform())
        .with_beamformer(RawIqPassthroughStrategy())
        .build_ecp5_top()
    )
    assert len(top.core.sub.safety.interlocks) == 6
    assert len(top.core.sub.pulser.strategies) == 3
    assert isinstance(top.core.sub.beamformer, RawIqPassthroughStrategy)
    assert "module \\ocp_check" in rtlil.convert(top, name="ocp_check", ports=top.ports())
