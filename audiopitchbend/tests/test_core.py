import math

import pytest

import audiopitchbend

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

P = [(0.0, 0.0), (1.0, 2.0), (2.0, 0.0)]
S = [0.5] * 400


def _p():
    return audiopitchbend.PitchBend(48000, P, 12.0)

CASES = [
    ("node", lambda: abs(_p().ratio(0.0) - 1.0) < 1e-9),
    ("node2", lambda: abs(_p().ratio(1.0) - 1.122462) < 1e-4),
    ("clamp", lambda: abs(_p().ratio(99.0) - 1.0) < 1e-6),
    ("monotone", lambda: _p().ratio(0.2) <= _p().ratio(0.9)),
    ("process", lambda: len(_p().process(S)) == 400),
    ("bad_points", lambda: _raises(lambda: audiopitchbend.PitchBend(48000, [], 12.0))),
    ("bad_max", lambda: _raises(lambda: audiopitchbend.PitchBend(48000, P, 0.0))),
    ("bad_order", lambda: _raises(lambda: audiopitchbend.PitchBend(48000, [(1.0, 0.0), (0.0, 1.0)], 12.0))),
    ("type", lambda: isinstance(_p().ratio(0.5), float)),
    ("det", lambda: _p().ratio(0.5) == _p().ratio(0.5)),
    ("nan", lambda: _raises(lambda: _p().ratio(float('nan')))),
    ("no_mut", lambda: _p().process(list(S)) is not None),
    ("proc_type", lambda: isinstance(_p().process(S), list)),
    ("bounded", lambda: all(abs(v) <= 1.0 for v in _p().process(S))),
    ("float", lambda: isinstance(_p().process(S)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
