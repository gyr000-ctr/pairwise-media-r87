"""audioglide 核心实现：分数延迟 + 延迟斜坡的滑音效果（仅标准库）。

延迟模型
--------
延迟以采样为单位，按音高比（pitch ratio）作对数换算：

    D(r) = 1 + log2(r)

- 音高每升高一个八度（r 翻倍），延迟增加 1 个采样；
- r = 1（原调）时延迟恰为 1 个采样，即延迟线允许的最小正延迟；
- r < 1 时钳制在 1 个采样，保证延迟始终为正且 >= 1 采样。

处理模型
--------
每个输出采样的读取位置为「写入位置 - 当前延迟」，分数部分用一阶
线性插值；延迟在每个处理块内从当前值线性斜坡到目标延迟，块间保持
状态，因此滑音期间输出连续、无跳变。
"""

import math

__all__ = [
    "Glide",
    "GlideError",
    "InvalidPitchRatio",
    "PitchRatioOutOfRange",
]


class GlideError(ValueError):
    """audioglide 所有异常的基类（本身仍是 ValueError）。"""


class InvalidPitchRatio(GlideError):
    """音高比非法：NaN、无穷大或非正数。"""


class PitchRatioOutOfRange(GlideError):
    """音高比超出构造时给定的 max_ratio 上限。"""


def _is_positive_finite(value):
    return (
        isinstance(value, (int, float))
        and math.isfinite(value)
        and value > 0
    )


class Glide:
    def __init__(self, rate, max_ratio):
        """采样率 rate（Hz）与允许的最大音高比 max_ratio（> 0）。"""
        if not (isinstance(rate, (int, float)) and math.isfinite(rate) and rate > 0):
            raise ValueError("rate 必须为正的有限数，收到 %r" % (rate,))
        if not (
            isinstance(max_ratio, (int, float))
            and math.isfinite(max_ratio)
            and max_ratio > 0
        ):
            raise ValueError("max_ratio 必须为正的有限数，收到 %r" % (max_ratio,))

        self.rate = float(rate)
        self.max_ratio = float(max_ratio)

        # 最大延迟（采样）与延迟线需要保留的历史长度
        max_delay = 1.0 + math.log2(self.max_ratio)
        self._max_delay = max(1.0, max_delay)
        self._lookback = math.ceil(self._max_delay) + 1

        # 延迟线历史（零预填）；r = 1 时当前延迟恰为 1 采样
        self._hist = [0.0] * self._lookback
        self._delay = 1.0

    def delay(self, ratio):
        """按音高比换算延迟（采样）；合法输入下返回值始终 >= 1.0。"""
        if not isinstance(ratio, (int, float)) or not math.isfinite(ratio):
            raise InvalidPitchRatio(
                "音高比必须为有限实数，收到 %r" % (ratio,))
        if ratio <= 0.0:
            raise InvalidPitchRatio(
                "音高比必须为正数，收到 %r" % (ratio,))
        if ratio > self.max_ratio:
            raise PitchRatioOutOfRange(
                "音高比 %r 超过上限 %r" % (ratio, self.max_ratio))

        d = 1.0 + math.log2(float(ratio))
        if d < 1.0:
            d = 1.0
        return float(d)

    def process(self, samples, ratio):
        """对一个采样块施加滑音，返回与输入等长的 float 列表。"""
        target = self.delay(ratio)  # 先完成参数校验，再改动内部状态
        n = len(samples)
        if n == 0:
            return []

        hist = self._hist
        h = len(hist)
        # 拼接历史后，采样 i 的全局读取下标为 h + i - delay
        padded = hist + list(samples)

        d = self._delay
        step = (target - d) / n
        out = [0.0] * n
        for i in range(n):
            pos = h + i - d
            k = int(pos)          # pos 恒正，int() 即 floor
            f = pos - k
            a = padded[k]
            b = padded[k + 1]
            out[i] = a + (b - a) * f  # 一阶线性分数延迟插值
            d += step

        self._hist = padded[-self._lookback:]
        # 显式收敛到目标值，避免长序列下 step 累加的浮点漂移
        self._delay = target
        return out
