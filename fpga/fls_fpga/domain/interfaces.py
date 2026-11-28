"""Segregated SOLID hardware interfaces (ABCs) for Colorlight i9 sonar gateware."""

from __future__ import annotations

from abc import ABC, abstractmethod
from amaranth import Elaboratable, Signal


class IClockGatePolicy(Elaboratable, ABC):
    """Strategy for controlling per-slot star-clock output enables (32ch static vs 128ch dynamic)."""

    @property
    @abstractmethod
    def slot_enable_mask(self) -> Signal:
        ...

    @property
    @abstractmethod
    def clk_en_n(self) -> Signal:
        ...


class ISafetyInterlock(Elaboratable, ABC):
    """Contract for an independent safety interlock rule (OCP / Composite pattern)."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    @abstractmethod
    def bit_index(self) -> int:
        ...

    @property
    @abstractmethod
    def tripped(self) -> Signal:
        ...

    @property
    @abstractmethod
    def rearm(self) -> Signal:
        ...


class IWaveformStrategy(Elaboratable, ABC):
    """Strategy interface for transmit burst waveform synthesis (CW, LFM CHIRP, coded)."""

    @property
    @abstractmethod
    def start(self) -> Signal:
        ...

    @property
    @abstractmethod
    def abort(self) -> Signal:
        ...

    @property
    @abstractmethod
    def burst_cycles(self) -> Signal:
        ...

    @property
    @abstractmethod
    def tx_a_req(self) -> Signal:
        ...

    @property
    @abstractmethod
    def tx_b_req(self) -> Signal:
        ...

    @property
    @abstractmethod
    def active(self) -> Signal:
        ...

    @property
    @abstractmethod
    def done(self) -> Signal:
        ...


class IBeamformerStrategy(Elaboratable, ABC):
    """Strategy interface for receive spatial processing (Bistatic DAS vs Raw I/Q bypass)."""

    @property
    @abstractmethod
    def start_pixel(self) -> Signal:
        ...

    @property
    @abstractmethod
    def in_valid(self) -> Signal:
        ...

    @property
    @abstractmethod
    def in_last(self) -> Signal:
        ...

    @property
    @abstractmethod
    def in_i(self) -> Signal:
        ...

    @property
    @abstractmethod
    def in_q(self) -> Signal:
        ...

    @property
    @abstractmethod
    def weight_i(self) -> Signal:
        ...

    @property
    @abstractmethod
    def weight_q(self) -> Signal:
        ...

    @property
    @abstractmethod
    def out_valid(self) -> Signal:
        ...

    @property
    @abstractmethod
    def out_sum_i(self) -> Signal:
        ...

    @property
    @abstractmethod
    def out_sum_q(self) -> Signal:
        ...

    @property
    @abstractmethod
    def out_incoh_pwr(self) -> Signal:
        ...
