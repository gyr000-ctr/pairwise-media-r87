"""audioramp 核心：线性 / 指数 / 对数 / 平滑斜坡整形（仅标准库）。

曲线定义（t 为归一化位置，t ∈ [0, 1]，k = 3.0）：

- linear:      f(t) = t
- exponential: f(t) = (e^(k·t) − 1) / (e^k − 1)        （凸，慢起步）
- logarithmic: f(t) = ln(1 + (e^k − 1)·t) / k           （凹，快起步）
- smooth:      f(t) = 3t² − 2t³                          （smoothstep）

所有曲线均满足：
- 端点精确：f(0) = 0.0，f(1) = 1.0（实现中对 t == 0 / t == 1 直接返回字面量）；
- 严格单调递增；
- 一阶导有界（无阶跃）：linear 1.0，exponential ≈ 3.157，
  logarithmic ≈ 6.362，smooth 1.5；
- 与解析式完全一致（实现即解析式本身）。

交叉淡化采用等增益（equal-gain）配对：淡入增益 f(t)，淡出增益 1 − f(t)，
任意形态下总增益恒为 1（浮点误差 ≤ 1e-12）。``crossfade(t)`` 返回该配对的
总增益超出 1.0 的部分，正常应恒为 0（或 1e-17 量级的浮点噪声）。
"""

import math

__all__ = ["Ramp", "ShapeError", "LengthError", "SHAPES"]

# 指数 / 对数曲线的曲率常数及其 e^k − 1（用 expm1 保证精度）。
_K = 3.0
_EXPM1_K = math.expm1(_K)


class ShapeError(ValueError):
    """非法斜坡形态（ValueError 子类，可与其他参数错误区分）。"""


class LengthError(ValueError):
    """非法斜坡长度（ValueError 子类，可与其他参数错误区分）。"""


def _linear(t):
    return t


def _exponential(t):
    return math.expm1(_K * t) / _EXPM1_K


def _logarithmic(t):
    return math.log1p(_EXPM1_K * t) / _K


def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


_SHAPES = {
    "linear": _linear,
    "exponential": _exponential,
    "logarithmic": _logarithmic,
    "smooth": _smooth,
}

#: 支持的形态名元组（用于报错信息与文档）。
SHAPES = tuple(sorted(_SHAPES))


class Ramp:
    """一条归一化斜坡曲线。

    shape:  "linear" | "exponential" | "logarithmic" | "smooth"
    length: 斜坡时长（秒），必须为正的有限实数；曲线本身按归一化
            位置 t ∈ [0, 1] 求值，length 用于与采样率换算。
    """

    __slots__ = ("shape", "length", "_fn")

    def __init__(self, shape, length):
        try:
            fn = _SHAPES[shape]
        except (KeyError, TypeError):
            raise ShapeError(
                "未知斜坡形态: {!r}（可选: {}）".format(shape, ", ".join(SHAPES))
            ) from None
        if (
            isinstance(length, bool)
            or not isinstance(length, (int, float))
            or not math.isfinite(length)
            or length <= 0.0
        ):
            raise LengthError("斜坡长度必须为正的有限实数，得到: {!r}".format(length))
        self.shape = shape
        self.length = float(length)
        self._fn = fn

    def value(self, t):
        """返回归一化位置 t ∈ [0, 1] 处的斜坡增益（float，∈ [0, 1]）。

        t 为 NaN、无穷或越界时抛出 ValueError。
        """
        # 该比较对 NaN / ±inf / 越界一并生效（NaN 比较恒为 False）。
        if not 0.0 <= t <= 1.0:
            raise ValueError("t 必须在 [0, 1] 内，得到: {!r}".format(t))
        if t == 0.0:
            return 0.0
        if t == 1.0:
            return 1.0
        return self._fn(t)

    __call__ = value

    def crossfade(self, t):
        """等增益交叉淡化在位置 t 的总增益超出 1.0 的部分。

        淡入增益为 value(t)，淡出（配对）增益为 1 − value(t)，
        二者之和恒为 1，因此返回值 ≤ 1e-12（通常为 0.0）。
        """
        gain_in = self.value(t)
        gain_out = 1.0 - gain_in
        return gain_in + gain_out - 1.0

    def render(self, count):
        """采样 count 个等距点（含两端点），返回 float 列表。

        端点精确为 0.0 / 1.0；100 万样本远低于 500 ms。
        """
        if isinstance(count, bool) or not isinstance(count, int) or count < 2:
            raise ValueError("采样数必须为 ≥ 2 的整数，得到: {!r}".format(count))
        fn = self._fn
        last = count - 1
        return [0.0] + [fn(i / last) for i in range(1, last)] + [1.0]
