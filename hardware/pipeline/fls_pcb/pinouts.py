"""Machine-readable pin-truth tables (hardware/pipeline/pinouts/*.yaml).

Circuits must connect pins by FUNCTION NAME through these tables — never by a bare pad number.
Schema per part::

    part: <MPN>            # must equal PartSpec.mpn (or PartSpec key) for lookup
    footprint: <kind>      # footprints.PARTS key
    source: "<datasheet file + page + table quote>"
    pins: {<pad>: <func>}  # pad (str) -> function name; GENERIC_N expands to "1".."N"
    required: [<func>]     # functions that MUST be connected to a net
    supply: {<func>: [<allowed nets, "*" glob>]}  # enforced per pad net
    nc: [<func>]           # functions allowed to stay unconnected

`pinmap(part_or_kind)` returns {func: pad}. `load()` returns {part: table}.
"""

from __future__ import annotations

import fnmatch
import os

_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pinouts")

_PASSIVE_KINDS = {  # 2-pin passives/diodes/beads: truth is trivial (pads "1","2"), no table needed
    "r0402", "c0402", "r0603", "c0603", "r0805", "c0805", "r1206", "c1206", "c1812", "c2220", "r1210",
    "r2512", "ind_4x4", "ind_6x6_hv", "ind_12x12_hv", "sod123", "sod123_hv", "smb", "sma_hv", "ptc_1812",
    "led0805", "jst_xh_4", "jst_ph_2", "jst_ph_6", "wire_pads_4", "term_2p_508",
    "pvdf_el", "gnd_rail", "gnd_rail_v", "via_s", "jst_xh_2", "ptc_1812", "shld_pad", "sot23_3",
    "tap_pad",
}


def _parse_value(v: str):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip('"\'') for x in v[1:-1].split(",") if x.strip()]
    if v.startswith("{"):
        inner = v[1:v.rindex("}")].strip()
        out = {}
        for kv in inner.split("},"):
            pass  # nested inline dicts not used; handled by block form
        return inner
    if v.startswith('"') and v.endswith('"'):
        return v[1:-1]
    return v


def _load_file(path: str) -> dict:
    tables, cur, block_key = {}, None, None
    for raw in open(path):
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        key, _, val = line.strip().partition(":")
        key = key.strip().strip('"\'')
        val = val.strip()
        if indent == 0 and key == "parts":
            continue
        if cur is not None and key in ("pins", "required", "supply", "nc"):
            if val:
                cur[key] = _parse_inline(val, key)
                block_key = None
            else:
                block_key = key
            continue
        if indent <= 2 and key and not val:
            cur = {"pins": {}, "required": [], "supply": {}, "nc": []}
            tables[key] = cur
            block_key = None
            continue
        if indent <= 2:
            if cur is not None:
                cur[key] = _parse_value(val) if val else ""
            block_key = None
            continue
        # nested block items
        if block_key == "pins":
            cur["pins"][key] = _parse_value(val)
        elif block_key == "supply":
            cur["supply"][key] = _parse_value(val)
        elif cur is not None:
            cur[key] = _parse_value(val)
    return tables


def _parse_inline(val: str, key: str):
    if key in ("required", "nc"):
        return _parse_value(val)
    if val.startswith("{"):
        inner = val[1:val.rindex("}")]
        out, depth, buf = {}, 0, ""
        parts = []
        for ch in inner:
            if ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
            if ch == "," and depth == 0:
                parts.append(buf); buf = ""
            else:
                buf += ch
        parts.append(buf)
        for kv in parts:
            k, _, v = kv.partition(":")
            k, v = k.strip().strip('"\''), v.strip()
            if k:
                out[k] = _parse_value(v)
        return out
    return _parse_value(val)


_CACHE: dict | None = None


def load() -> dict:
    """Return {part_name: table} merged across all yaml files (single-part files keyed by `part:`)."""
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    tables = {}
    for fn in sorted(os.listdir(_DIR)):
        if not fn.endswith(".yaml"):
            continue
        path = os.path.join(_DIR, fn)
        head = [l for l in open(path).read().split("\n")
                if l.strip() and not l.lstrip().startswith("#")][:1]
        if head and head[0].lstrip().startswith("part:") and not head[0].startswith(" "):
            t = _load_single(path)          # single-part file keyed by `part:`
        else:
            t = _load_file(path)            # multi-part file under `parts:`
        for name, tab in t.items():
            pins = {}
            for pad, func in tab.get("pins", {}).items():
                if pad.startswith("GENERIC_"):
                    for i in range(1, int(pad.split("_")[1]) + 1):
                        pins.setdefault(str(i), func)
                elif pad.startswith("RANGE_"):
                    a, b = pad.split("_")[1:]
                    for i in range(int(a), int(b) + 1):
                        pins.setdefault(str(i), func)
                else:
                    pins[pad] = func
            tab["pins"] = pins
            tables[name] = tab
            mpns = tab.get("mpn", [])
            if isinstance(mpns, str):
                mpns = [mpns]
            for m in mpns:
                if m:
                    tables[m] = tab
    _CACHE = tables
    return tables


def _load_single(path: str) -> dict:
    tab, block_key = {"pins": {}, "required": [], "supply": {}, "nc": []}, None
    part = None
    for raw in open(path):
        if raw.lstrip().startswith("#") or not raw.strip():
            continue
        line = raw.rstrip()
        indent = len(line) - len(line.lstrip())
        key, _, val = line.strip().partition(":")
        key, val = key.strip().strip('"\''), val.strip()
        if indent == 0:
            block_key = None
            if key == "part":
                part = _parse_value(val)
            elif key in ("pins", "required", "supply", "nc"):
                if val:
                    tab[key] = _parse_inline(val, key)
                else:
                    block_key = key
            else:
                tab[key] = _parse_value(val)
        elif block_key == "pins":
            tab["pins"][key] = _parse_value(val)
        elif block_key == "supply":
            tab["supply"][key] = _parse_value(val)
    return {part: tab} if part else {}


def pinmap(part: str) -> dict:
    """{func: pad} for a part name (MPN or table key)."""
    tab = load()[part]
    return {func: pad for pad, func in tab["pins"].items()}


def footprint_kind(part: str) -> str:
    return load()[part]["footprint"]


def audit_circuit(c, resolve) -> list:
    """Return list of violations: every pad used must exist in the table; every required func
    must be connected; supply funcs may only land on allowed net classes; nc funcs may float."""
    from .footprints import PARTS
    tables, errs = load(), []
    used = {}
    for net, pins in c.nets.items():
        for ref, pad in pins:
            used.setdefault(ref, {}).setdefault(pad, []).append(net)
    for ref, pt in c.parts.items():
        kind = pt.kind
        if kind in _PASSIVE_KINDS:
            continue
        spec = resolve(c.name, ref, kind)
        part = spec.mpn
        tab = (tables.get(part) or tables.get(part.split(",")[0].split("(")[0])
               or tables.get(ref) or tables.get(kind))
        if tab is None:
            errs.append(f"{c.name}:{ref} ({part}, {kind}) has NO pinout table")
            continue
        pads = dict(tab["pins"])
        func_of_pad, pad_of_func = dict(pads), {f: p for p, f in pads.items()}
        for pad, nets in used.get(ref, {}).items():
            if pad not in pads and pad not in {p for p, *_ in PARTS[kind]["pads"]}:
                errs.append(f"{c.name}:{ref} pad {pad} not in footprint")
                continue
            func = func_of_pad.get(pad)
            if func is None:
                errs.append(f"{c.name}:{ref} pad {pad} ({part}) used but MISSING from pin table")
                continue
            rules = tab.get("supply", {}).get(func)
            if rules:
                for net in nets:
                    if not any(fnmatch.fnmatch(net, r) for r in rules):
                        errs.append(f"{c.name}:{ref}.{func} (pad {pad}) on forbidden net {net} (allowed {rules})")
        for func in tab.get("required", []):
            pad = pad_of_func.get(func)
            if pad and pad not in used.get(ref, {}):
                errs.append(f"{c.name}:{ref} required pin {func} (pad {pad}) UNCONNECTED")
    return errs
