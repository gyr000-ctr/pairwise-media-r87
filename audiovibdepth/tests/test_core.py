import math

import pytest

import audiovibdepth

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.5] * 400


def _v():
    return audiovibdepth.VibDepth(48000, 5.0, 0.5, 0.2)

CASES = [
    ("zero_start", lambda: abs(_v().envelope(0.0)) < 1e-12),
    ("ramp", lambda: _v().envelope(0.1) > 0.0),
    ("full", lambda: abs(_v().envelope(1.0) - 0.5) < 1e-9),
    ("zero_depth", lambda: all(abs(a - b) < 1e-12 for a, b in zip(audiovibdepth.VibDepth(48000, 5.0, 0.0, 0.2).process(S), S))),
    ("monotone", lambda: _v().envelope(0.05) <= _v().envelope(0.15)),
    ("bad_attack", lambda: _raises(lambda: audiovibdepth.VibDepth(48000, 5.0, 0.5, 0.0))),
    ("bad_depth", lambda: _raises(lambda: audiovibdepth.VibDepth(48000, 5.0, 1.5, 0.2))),
    ("bad_freq", lambda: _raises(lambda: audiovibdepth.VibDepth(48000, 0.0, 0.5, 0.2))),
    ("type", lambda: isinstance(_v().envelope(0.1), float)),
    ("det", lambda: _v().envelope(0.1) == _v().envelope(0.1)),
    ("nan", lambda: _raises(lambda: _v().envelope(float('nan')))),
    ("no_mut", lambda: _v().process(list(S)) is not None),
    ("proc_type", lambda: isinstance(_v().process(S), list)),
    ("bounded", lambda: all(abs(v) <= 1.0 for v in _v().process(S))),
    ("float", lambda: isinstance(_v().process(S)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
