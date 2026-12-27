"""Order-ready mechanical verification for the pocket pod.

The legacy 32/128-ch stake-head mechanical order-ready checks (single M10 port, Cat6 strain relief,
desiccant, foil/clamp clearances, JLCCNC SUS304 STEP/DXF, M8 pole clamp, 5 m hydrostatic margins, and
the head mechanical BOM) were removed with the archived stake head (ADR-0041). This file now covers only
the surviving pocket pod enclosure.
"""

from pathlib import Path

from fls_mech import pocket_pod
from fls_mech.geom import box

ROOT = Path(__file__).resolve().parents[2]
MECH_OUT = ROOT / "build" / "mechanical"


def test_pocket_pod_single_enclosure_zero_3d_clashes_and_ports():
    """Verify ultra-slim 50mm plug-in 4S 706090 (74Wh) pocket pod has strictly <1e-3 mm^3 clash & >=4mm battery corner clr."""
    parts = pocket_pod.build_pocket_pod()
    shell, lid = parts["pocket-pod-shell"], parts["pocket-pod-lid"]
    cells = parts["cells-4s-606090"]
    tr, poe = parts["dummy-tr3000"], parts["dummy-pocket-poe"]
    a1, a2 = parts["dummy-fpc-ant1"], parts["dummy-fpc-ant2"]
    g1, usb, sw, vnt = parts["gland-ftp-m16"], parts["usbc-ip67-bulkhead"], parts["switch-m12-ip67"], parts["vent-m12-ip68"]

    for label, a, b in (
        ("cells vs shell", cells, shell),
        ("cells vs tr3000", cells, tr),
        ("tr3000 vs pocket-poe", tr, poe),
        ("tr3000 vs shell", tr, shell),
        ("tr3000 vs lid", tr, lid),
        ("pocket-poe vs shell", poe, shell),
        ("pocket-poe vs lid", poe, lid),
        ("shell vs lid", shell, lid),
        ("ant1 vs poe", a1, poe),
        ("ant2 vs poe", a2, poe),
        ("gland_ftp vs poe", g1, poe),
        ("usbc vs poe", usb, poe),
        ("switch vs poe", sw, poe),
        ("vent vs poe", vnt, poe),
        ("gland_ftp vs tr3000", g1, tr),
        ("usbc vs tr3000", usb, tr),
        ("switch vs tr3000", sw, tr),
        ("vent vs tr3000", vnt, tr),
    ):
        vol = a.val().intersect(b.val()).Volume()
        assert vol < 1e-3, f"Pocket pod 3D clash ({label}): {vol:.4f} mm^3"

    # Verify 4x 706090 pouches sit >= 4.0 mm inside all outer cavity walls & rounded corners (no corner overlap!)
    cbb = cells.val().BoundingBox()
    assert abs(cbb.xmin) <= pocket_pod.INNER_W / 2 - 4.0 and abs(cbb.xmax) <= pocket_pod.INNER_W / 2 - 4.0
    assert abs(cbb.ymin) <= pocket_pod.INNER_D / 2 - 4.0 and abs(cbb.ymax) <= pocket_pod.INNER_D / 2 - 4.0
    # Verify >= 25 mm clean open -X bay between TR3000 edge and -X inner wall for RJ45 plug & gland bends
    tbb = tr.val().BoundingBox()
    assert tbb.xmin - (-pocket_pod.INNER_W / 2) >= 25.0

    sh_shape = shell.val()
    for (py, pz), hr in ((pocket_pod.GLAND_FTP_PORT, 5.2), (pocket_pod.USBC_CHG_PORT, 5.2),
                         (pocket_pod.SW_ONOFF_PORT, 3.8), (pocket_pod.VENT_M12_PORT, 3.8)):
        assert sh_shape.intersect(box(-81.0, py - hr, pz - hr, -70.0, py + hr, pz + hr)).Volume() < 1e-3
    solid_probe = box(72.5, -40.0, 10.0, 77.5, 40.0, 36.0)
    assert sh_shape.intersect(solid_probe).Volume() > 0.99 * solid_probe.Volume()
    # Verify 2 blind 0.40 mm translucent ASA windows over B.Cu 5050 LED1 & LED2 (pocket open below, solid waterproof skin on top!)
    lid_shape = lid.val()
    for lx, ly in pocket_pod.LED_WIN_XY:
        assert lid_shape.intersect(box(lx - 1.5, ly - 1.5, 42.6, lx + 1.5, ly + 1.5, 45.4)).Volume() < 1e-3
        top_skin = box(lx - 1.5, ly - 1.5, 45.65, lx + 1.5, ly + 1.5, 45.95)
        assert lid_shape.intersect(top_skin).Volume() > 0.99 * top_skin.Volume()

    for fname in ("pocket-pod-shell.step", "pocket-pod-lid.step", "exploded-pocket-pod.step"):
        assert (MECH_OUT / "pocket-pod" / fname).exists()
