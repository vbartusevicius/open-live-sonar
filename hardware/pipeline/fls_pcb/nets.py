"""Shared net-class constants used by route.py and smooth_tracks.py.

Trimmed to only the nets that occur on the surviving 4x64 MIMO and pocket-poe boards
(ADR-0041 archived the legacy 32/128-ch carrier, whose full HV / power / quiet net
lists lived in the deleted `carrier.py`). These are filter lists: a net not present
on a board simply contributes nothing, so keeping only the surviving-board nets
preserves the routing and smoothing rules for those boards unchanged.
"""

# Legacy 32/128-ch carrier HV nets (TX pulser domain). None appear on 4x64 MIMO
# (which has its own MIMO_HV_* net classes) or pocket-poe, so this is empty.
HV_NETS: tuple[str, ...] = ()

# Power rails treated as a single routing class. Only the rails that appear on the
# 4x64 MIMO carrier or pocket-poe are retained.
CARRIER_PWR_NETS = ("+12V_POE", "+3V3", "+10V_DRV", "VREF_2V5")

# Quiet / sensitive analogue victims that get wider clearance from aggressor nets.
# Only VREF_2V5 (pocket-poe 2.5 V reference) appears on the surviving boards.
QUIET_NETS = ("VREF_2V5",)
