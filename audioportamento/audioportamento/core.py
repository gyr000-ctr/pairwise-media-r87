"""audioportamento -- exponential portamento (pitch glide) with a configurable
time constant.  Standard library only.

A portamento moves the perceived pitch towards a target frequency along an
exponential curve.  With time constant ``tau`` (seconds), the frequency at
time ``t`` after the glide started at ``t0`` from ``f0`` towards ``ft`` is::

    f(t) = ft + (f0 - ft) * exp(-(t - t0) / tau)

``tau`` is the time needed to close ``1 - 1/e`` (about 63.2%) of the remaining
distance.  The curve is analytic, so ``freq(t)`` costs O(1) and does not
depend on how many samples were previously requested.  Changing the target
re-anchors the curve at the current position (``t0`` = last sampled time,
``f0`` = current frequency), so the output is continuous.

The class is deliberately sample-rate aware: ``rate`` is validated and stored
so callers can advance time in sample steps (``t = n / rate``).
"""

import math

__all__ = ["Portamento", "MIN_HZ", "MAX_HZ", "DEFAULT_START_HZ"]

#: Lowest frequency the glide may produce (Hz).
MIN_HZ = 1e-3

#: Highest frequency the glide may produce (Hz); targets are clamped here.
MAX_HZ = 20000.0

#: Frequency at which a freshly constructed glide starts (A4, Hz).
DEFAULT_START_HZ = 440.0


def _finite_real(value, name):
    """Return *value* as a finite float.

    Every non-real or non-finite input is reported as ``ValueError`` with a
    message that names the offending parameter; different failure modes are
    therefore distinguishable both by message and by the parameter name.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            "%s must be a real number, got %s" % (name, type(value).__name__)
        )
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("%s must be finite, got %r" % (name, value))
    return value


def _positive_real(value, name):
    """Return *value* as a finite float strictly greater than zero."""
    value = _finite_real(value, name)
    if value <= 0.0:
        raise ValueError("%s must be > 0, got %r" % (name, value))
    return value


class Portamento:
    """Exponential glide towards a target frequency.

    Parameters
    ----------
    rate : int | float
        Sample rate in Hz; must be finite and > 0.
    tau : int | float
        Portamento time constant in seconds; must be finite and > 0.
        ``tau = 0`` (instant jump), negative, infinite and NaN values are
        rejected with ``ValueError`` whose message identifies the parameter.
    start_hz : int | float, optional
        Initial frequency in Hz (default :data:`DEFAULT_START_HZ`).  It is
        clamped to ``[MIN_HZ, MAX_HZ]``.
    """

    __slots__ = ("_rate", "_tau", "_start_hz", "_target_hz", "_t0", "_t")

    def __init__(self, rate, tau, start_hz=DEFAULT_START_HZ):
        self._rate = _positive_real(rate, "rate")
        self._tau = _positive_real(tau, "tau")
        start = _positive_real(start_hz, "start_hz")
        self._start_hz = min(max(start, MIN_HZ), MAX_HZ)
        # A freshly built glide is already at its target: no motion until
        # set_target() is called.
        self._target_hz = self._start_hz
        self._t0 = 0.0
        self._t = 0.0

    # -- introspection -------------------------------------------------

    @property
    def rate(self):
        """Sample rate in Hz."""
        return self._rate

    @property
    def tau(self):
        """Portamento time constant in seconds."""
        return self._tau

    def target(self):
        """Effective target frequency in Hz (``float``)."""
        return self._target_hz

    # -- control -------------------------------------------------------

    def set_target(self, hz):
        """Aim the glide at *hz* starting from the current position.

        The curve is re-anchored at the most recently sampled time, so the
        frequency is continuous across the change -- ``freq(t)`` immediately
        before and after this call is bit-for-bit identical.  The target is
        clamped to ``[MIN_HZ, MAX_HZ]``.
        """
        hz = _positive_real(hz, "target")
        hz = min(max(hz, MIN_HZ), MAX_HZ)
        # Current position (evaluated with dt == 0 gives _start_hz exactly).
        self._start_hz = self.freq(self._t)
        self._t0 = self._t
        self._target_hz = hz

    # -- rendering -----------------------------------------------------

    def freq(self, t):
        """Frequency in Hz at absolute time *t* (seconds).

        Time is expected to advance non-decreasingly; queries move the
        internal "current time" forward, and a later :meth:`set_target`
        resumes from there.  Non-finite times raise ``ValueError``.
        """
        t = _finite_real(t, "t")
        if t > self._t:
            self._t = t
        dt = t - self._t0
        if dt == 0.0:
            return self._start_hz
        # Analytic solution of df/dt = (target - f) / tau.  Queries are
        # normally at t >= t0; a backwards query still yields the analytic
        # value, but the exponent must be guarded against overflow.
        exponent = -dt / self._tau
        if exponent > 700.0:  # exp overflows; the result is already clamped.
            value = MAX_HZ if self._start_hz > self._target_hz else MIN_HZ
        elif exponent < -745.0:  # exp underflows to 0; we are at the target.
            value = self._target_hz
        else:
            value = self._target_hz + (
                self._start_hz - self._target_hz
            ) * math.exp(exponent)
        if value < MIN_HZ:
            return MIN_HZ
        if value > MAX_HZ:
            return MAX_HZ
        return value
