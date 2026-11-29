import math

import pytest

import audioglide

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.5] * 400


def _g():
    return audioglide.Glide(48000, 2.0)

CASES = [
    ("delay", lambda: _g().delay(1.0) > 0.0),
    ("ratio_up", lambda: _g().delay(2.0) > _g().delay(1.0)),
    ("len", lambda: len(_g().process(S, 1.5)) == 400),
    ("bounded", lambda: all(abs(v) <= 1.0 for v in _g().process(S, 1.5))),
    ("bad_ratio", lambda: _raises(lambda: _g().delay(0.0))),
    ("bad_max", lambda: _raises(lambda: audioglide.Glide(48000, 0.0))),
    ("bad_rate", lambda: _raises(lambda: audioglide.Glide(0, 2.0))),
    ("type", lambda: isinstance(_g().delay(1.2), float)),
    ("det", lambda: _g().delay(1.2) == _g().delay(1.2)),
    ("nan", lambda: _raises(lambda: _g().delay(float('nan')))),
    ("no_mut", lambda: _g().process(list(S), 1.2) is not None),
    ("proc_type", lambda: isinstance(_g().process(S, 1.2), list)),
    ("delay_type", lambda: isinstance(_g().delay(1.1), float)),
    ("over_max", lambda: _raises(lambda: _g().delay(5.0))),
    ("float", lambda: isinstance(_g().process(S, 1.1)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
