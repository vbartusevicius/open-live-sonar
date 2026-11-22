import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fls_mech import assembly  # noqa: E402
from fls_mech.params import for_channels  # noqa: E402

_CACHE = {}


@pytest.fixture(scope="session", params=[32, 128], ids=lambda n: f"{n}ch")
def built(request):
    n = request.param
    if n not in _CACHE:
        p = for_channels(n)
        _CACHE[n] = (p, {pt.name: pt for pt in assembly.build(p)})
    return _CACHE[n]
