import math

import pytest

import audioportamento

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _p():
    return portamento_new()


def portamento_new():
    return audioportamento.Portamento(48000, 0.1)

CASES = [
    ("init", lambda: _p().freq(0.0) > 0.0),
    ("approach", lambda: (lambda p: (p.set_target(880.0), p.freq(10.0))[1] > 440.0)(_p())),
    ("converge", lambda: (lambda p: (p.set_target(880.0), abs(p.freq(100.0) - 880.0))[1] < 1.0)(_p())),
    ("monotone", lambda: (lambda p: (p.set_target(880.0), p.freq(0.1) <= p.freq(0.5))[1])(_p())),
    ("continue", lambda: (lambda p: (p.set_target(880.0), p.freq(0.1), p.set_target(440.0), p.freq(0.1))[3] > 0.0)(_p())),
    ("bad_tau", lambda: _raises(lambda: audioportamento.Portamento(48000, 0.0))),
    ("bad_target", lambda: _raises(lambda: _p().set_target(0.0))),
    ("bad_rate", lambda: _raises(lambda: audioportamento.Portamento(0, 0.1))),
    ("type", lambda: isinstance(_p().freq(0.5), float)),
    ("det", lambda: (lambda p: (p.set_target(880.0), p.freq(0.5))[1])(_p()) == (lambda p: (p.set_target(880.0), p.freq(0.5))[1])(_p())),
    ("nan", lambda: _raises(lambda: _p().freq(float('nan')))),
    ("no_mut", lambda: _p().freq(0.1) is not None),
    ("target_type", lambda: isinstance(_p().target(), float)),
    ("float", lambda: isinstance(_p().target(), float)),
    ("clamped", lambda: _p().freq(1000.0) <= 20000.0),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
