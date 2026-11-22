"""Who makes each part: one palette for the CAD previews and tools/drawings/stake_head.py (no CAD imports)."""

MAKERS = {
    "vendor": ("#7b3fa0", "piezo vendor (array plate, TX strip)"),
    "jlcpcb": ("#2e8b57", "JLC: PCBA (JLCPCB), CNC SUS304 bezels + laser-cut SUS304 ribs/bars (JLCCNC)"),
    "bought": ("#e08a1e", "bought: JLCMC (O-rings, shims, screws, brass inserts), Colorlight i9, WetLink, geared head"),
    "owner": ("#d0342c", "owner (3D-printed FDM ASA shell/lid, Hard-PU bezel potting, RTV bond line, assembly)"),
}

# STEP colours by material (the SVG previews keep the maker colours above).
MATERIALS = {
    "pzt": ("#7b3fa0", "PZT array / TX strip (vendor)"),
    "pc": ("#a8d8f0", "machined PC shell / lid (optional)"),
    "asa": ("#c9cdd2", "3D-printed FDM ASA shell / lid"),
    "fr4": ("#1e7d32", "PCB (FR4)"),
    "steel": ("#3d4a57", "stainless steel 304 (cartridge bezels, ribs, bars, shims)"),
    "epoxy": ("#5c6bc0", "rigid Shore-D 80 Hard PU potting resin (bezel perimeter fill)"),
    "aluminium": ("#b0bec5", "aluminium 5052 bars (option)"),
    "elastomer": ("#f2c200", "O-rings / gaskets"),
    "silicone": ("#e0457b", "RTV silicone bond line"),
    "cork": ("#a0703c", "cork-rubber pads"),
    "gold": ("#d4af37", "spring pins (gold plated)"),
    "connector": ("#202020", "board stacker"),
    "brass": ("#b5873a", "SMT standoffs (brass, JLCPCB-placed)"),
    "copper": ("#c87533", "3M 1181 copper EMI submersion foil (J8)"),
    "desiccant": ("#e8e4d8", "Tyvek silica-gel desiccant packet"),
    "module": ("#0d3b66", "Colorlight i9 (ECP5-45F) module"),
}


import re


def material_of(name: str, p) -> str:
    """Material of an assembly part, from its name and the chosen variant."""
    base = re.sub(r"-m[1-4]$", "", name)
    table = {
        "shell": "pc" if p.frame_process == "cnc-pc" else "asa", "lid": "pc" if p.frame_process == "cnc-pc" else "asa",
        "array-plate": "pzt", "tx-strip": "pzt", "rx-bezel": "steel", "tx-bezel": "steel",
        "rx-epoxy-fill": "epoxy", "tx-epoxy-fill": "epoxy", "edge-orings": "elastomer", "oring-lid": "elastomer",
        "wetlink-m10": "aluminium", "wetlink-oring": "elastomer",
        "submersion-foil": "copper", "desiccant-pack": "desiccant",
        "clamp-base-plate": "steel", "clamp-tilt-swivel": "steel",
        "clamp-jaw-fixed": "steel", "clamp-jaw-cap": "steel",
        "empty-slot-spacer": "steel", "empty-slot-shims": "steel",
        "tx-board": "fr4", "module": "fr4", "adc-board": "fr4", "b2b": "connector", "carrier": "fr4",
        "colorlight-i9": "module", "colorlight-i5": "module",
        "tx-pins": "gold", "pins": "gold", "shims": "steel", "tx-shims": "steel",
        "stacker": "connector", "standoffs": "brass", "carrier-standoffs": "brass", "tx-standoffs": "brass", "tx-connector": "connector",
        "ribs": "steel" if p.rib_material == "steel" else "asa",
        "tx-ribs": "steel" if p.rib_material == "steel" else "asa",
        "stiffeners": {"al": "aluminium", "steel": "steel"}.get(p.stiff_material, "asa"),
        "tx-stiffener": {"al": "aluminium", "steel": "steel"}.get(p.stiff_material, "asa"),
        "pads": "silicone" if p.pad_tol == 0 else "cork", "tx-rtv": "silicone" if p.pad_tol == 0 else "cork",
    }
    return table[base]
