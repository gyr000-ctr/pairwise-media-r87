import math

import pytest

import audioramp

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _r():
    return audioramp.Ramp("linear", 1.0)

CASES = [
    ("start", lambda: abs(_r().value(0.0)) < 1e-12),
    ("end", lambda: abs(_r().value(1.0) - 1.0) < 1e-12),
    ("mid", lambda: abs(_r().value(0.5) - 0.5) < 1e-9),
    ("exp", lambda: isinstance(audioremp_new(), float)),
    ("cross", lambda: abs(_r().crossfade(0.5)) < 1e-12),
    ("bad_shape", lambda: _raises(lambda: audioramp.Ramp('bogus', 1.0))),
    ("bad_length", lambda: _raises(lambda: audioramp.Ramp('linear', 0.0))),
    ("bad_t", lambda: _raises(lambda: _r().value(-0.1))),
    ("type", lambda: isinstance(_r().value(0.3), float)),
    ("det", lambda: _r().value(0.3) == _r().value(0.3)),
    ("nan", lambda: _raises(lambda: _r().value(float('nan')))),
    ("no_mut", lambda: _r().crossfade(0.2) is not None),
    ("cross_type", lambda: isinstance(_r().crossfade(0.2), float)),
    ("range", lambda: 0.0 <= _r().value(0.4) <= 1.0),
    ("float", lambda: isinstance(_r().crossfade(0.4), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
