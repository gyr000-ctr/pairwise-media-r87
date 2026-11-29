"""audiopitchbend —— 弯音（半音曲线 + 平滑），仅使用 Python 标准库。

曲线模型
========
给定节点 ``(t_k, s_k)``（时间严格递增、半音值有限），半音曲线 ``semi(t)``：

* **分段线性**：相邻节点之间，曲线中间 60% 严格是连接两节点的直线
  ``s_k + m_k * (t - t_k)``，``m_k`` 为两节点的半音斜率。
* **节点精确**：``semi(t_k)`` 显式返回 ``s_k``；平台段按 ``y0 + d*(t-x0)``
  求值，在节点 ``t_k`` 处也精确回到 ``s_k``（线性求值，无舍入）。
* **平滑**：纯分段线性曲线在节点处必有折角，一阶导不连续。为此在每个内部
  节点 ``t_k`` 周围构造「平台 + 两侧过渡带」：

  - 平台 ``[t_k - p, t_k + p]``：斜率恒为节点导数 ``d_k``，值在 ``t_k``
    处恰为 ``s_k``；
  - 左过渡带 ``[t_k - 2p, t_k - p]``：五次 Hermite，斜率从 ``m_{k-1}``
    连续变到 ``d_k``；
  - 右过渡带 ``[t_k + p, t_k + 2p]``：斜率从 ``d_k`` 连续变到 ``m_k``。

  五次 Hermite 在两端二阶导为 0（与直线段一致），因此整条曲线 C² 连续；
  节点两侧的一阶导都等于 ``d_k``，于是任何步长不超过平台半宽 ``p`` 的
  有限差分在节点两侧取到的都是同一斜率，一阶导严格连续。
  ``p = 0.05 * min(相邻段长)``，每段两侧各 20% 为过渡、中间 60% 是精确
  直线，过渡带互不重叠。首末节点外侧是平段，用一段 Hermite 把斜率从 0
  过渡到 ``m_0``（或反之），使整条时间轴都 C¹ 连续。
* **无过冲**：节点导数 ``d_k`` 在同号斜率时取调和平均（必落在两斜率之间，
  过渡段单调，值不越过节点值），异号斜率（峰/谷）时取 0（平台为极值）。
  因此曲线始终落在相邻节点半音值之间，不会冲出 ``±max_semi``。
* **越界钳制**：构造时节点半音值钳制到 ``[-max_semi, +max_semi]``；求值
  结果再钳制一次（防御性）。时间超出 ``[t_0, t_n]`` 时保持端点值。
* **频率比**：``ratio(t) = 2 ** (semi(t) / 12)``。

错误
====
所有错误都是 :class:`ValueError` 的子类。与半音范围相关的非法输入
（``max_semi`` 非正/非有限，节点半音值或时间不是有限数）抛
:class:`InvalidSemitoneError`；其余参数错误抛 :class:`InvalidParameterError`。

处理
====
``process`` 用可变速率读取输入（相位累加 + 线性插值）实现变调：读取相位
从 0 开始，每输出一个样本前进 ``ratio(j / rate)``；相位超出输入范围时钳制
到端点。输入不被修改，输出与输入等长；输入在 [-1, 1] 内时输出（输入的
凸组合）也在 [-1, 1] 内。半音恒为 0 时 ``ratio`` 恒为 1，``process`` 逐位
恒等。

性能
====
100 万样本的处理是单层循环：每样本一次 ``bisect_right`` 定位分段、一次
``2 **`` 求频率比、一次线性插值。分段数 O(节点数)，构造期 O(节点数)。
"""

import math
from bisect import bisect_right

__all__ = [
    "PitchBend",
    "PitchBendError",
    "InvalidSemitoneError",
    "InvalidParameterError",
]

_INV12 = 1.0 / 12.0

# 节点平台半宽 p 占相邻段长较短者的比例。平台 ±p、过渡带各 p，因此节点
# 两侧各 2p 的范围内是平滑过渡；取 0.05 时每段两侧各 20% 用于过渡、中间
# 60% 是严格直线，且节点两侧 ±0.05 段长内导数恒为节点导数。
_WINDOW_FRACTION = 0.05

_LINEAR = 0
_QUINTIC = 1


class PitchBendError(ValueError):
    """audiopitchbend 的错误基类（同时是 :class:`ValueError`）。"""


class InvalidSemitoneError(PitchBendError):
    """非法半音范围：``max_semi`` 非正/非有限，或半音相关输入非有限。"""


class InvalidParameterError(PitchBendError):
    """其它非法参数：采样率、节点列表、时间点等。"""


def _is_number(x):
    """只接受实数（显式排除 ``bool``）。"""
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _hermite5(x0, x1, y0, y1, m0, m1, t):
    """五次 Hermite：端点值 y0/y1、端点一阶导 m0/m1、端点二阶导均为 0。"""
    d = x1 - x0
    u = (t - x0) / d
    u2 = u * u
    u3 = u2 * u
    u4 = u3 * u
    u5 = u4 * u
    return ((1.0 - 10.0 * u3 + 15.0 * u4 - 6.0 * u5) * y0
            + (u - 6.0 * u3 + 8.0 * u4 - 3.0 * u5) * d * m0
            + (10.0 * u3 - 15.0 * u4 + 6.0 * u5) * y1
            + (-4.0 * u3 + 7.0 * u4 - 3.0 * u5) * d * m1)


def _node_slope(m_prev, m_next):
    """节点处导数：异号取 0（峰/谷），同号取调和平均（落在两斜率之间）。"""
    if m_prev * m_next <= 0.0:
        return 0.0
    return 2.0 * m_prev * m_next / (m_prev + m_next)


class PitchBend:
    """分段线性的弯音半音曲线（节点处 C¹ 平滑），附频率比与变调重采样。"""

    def __init__(self, rate, points, max_semi):
        # ------------------------------------------------ 采样率 -------------
        if not _is_number(rate):
            raise InvalidParameterError("rate 必须是实数")
        rate = float(rate)
        if not math.isfinite(rate) or rate <= 0.0:
            raise InvalidParameterError("rate 必须是有限正数")
        self._rate = rate

        # ------------------------------------------- 最大弯音量 --------------
        if not _is_number(max_semi):
            raise InvalidSemitoneError("max_semi 必须是实数")
        max_semi = float(max_semi)
        if not math.isfinite(max_semi) or max_semi <= 0.0:
            raise InvalidSemitoneError("max_semi 必须是有限正数")
        self._max_semi = max_semi

        # --------------------------------------------- 节点列表 --------------
        try:
            items = list(points)
        except TypeError:
            raise InvalidParameterError("points 必须是 (t, semi) 二元组序列") from None
        if not items:
            raise InvalidParameterError("points 不能为空")

        times = []
        semis = []
        for i, item in enumerate(items):
            try:
                t, s = item
            except (TypeError, ValueError):
                raise InvalidParameterError(
                    "points[%d] 必须是 (t, semi) 二元组" % i
                ) from None
            if not _is_number(t) or not _is_number(s):
                raise InvalidParameterError(
                    "points[%d] 的 t 与 semi 必须是实数" % i
                )
            t = float(t)
            s = float(s)
            if not (math.isfinite(t) and math.isfinite(s)):
                raise InvalidSemitoneError(
                    "points[%d] 必须是有限值（半音范围非法）" % i
                )
            if times and t <= times[-1]:
                raise InvalidParameterError(
                    "points 的 t 必须严格递增"
                    "（points[%d].t=%r 不大于前一个 %r）" % (i, t, times[-1])
                )
            # 越界钳制到最大弯音量。
            if s > max_semi:
                s = max_semi
            elif s < -max_semi:
                s = -max_semi
            times.append(t)
            semis.append(s)

        self._times = tuple(times)
        self._semis = tuple(semis)
        self._build()

    # ------------------------------------------------------------------
    # 曲线构造
    # ------------------------------------------------------------------
    def _build(self):
        times = self._times
        semis = self._semis
        n = len(times)

        if n == 1:
            # 单一节点：整条曲线为常数。
            self._pieces = ((times[0], times[0], semis[0], semis[0], 0.0, 0.0, _LINEAR),)
            self._starts = (times[0],)
            return

        slopes = [
            (semis[k + 1] - semis[k]) / (times[k + 1] - times[k])
            for k in range(n - 1)
        ]

        # 平台半宽 p 与过渡带半宽 2p。内部节点取相邻段长较短者的比例。
        p = [0.0] * n
        for k in range(n):
            if k == 0:
                if slopes[0] != 0.0:
                    p[k] = _WINDOW_FRACTION * (times[1] - times[0])
            elif k == n - 1:
                if slopes[-1] != 0.0:
                    p[k] = _WINDOW_FRACTION * (times[-1] - times[-2])
            elif slopes[k - 1] != slopes[k]:
                p[k] = _WINDOW_FRACTION * min(times[k] - times[k - 1],
                                              times[k + 1] - times[k])
        self._p = tuple(p)

        pieces = []

        def add(x0, x1, y0, y1, m0, m1, kind):
            # 长度为 0 的片段没有意义，直接跳过。
            if x1 > x0:
                pieces.append((x0, x1, y0, y1, m0, m1, kind))

        # ---- 首节点的向外过渡：斜率 0 -> m_0。----
        p0 = p[0]
        if p0 > 0.0:
            add(times[0], times[0] + 2.0 * p0, semis[0],
                semis[0] + 2.0 * p0 * slopes[0], 0.0, slopes[0], _QUINTIC)
            cursor_x = times[0] + 2.0 * p0
        else:
            cursor_x = times[0]

        # ---- 内部节点。----
        for k in range(1, n - 1):
            m_prev = slopes[k - 1]
            m_next = slopes[k]
            pk = p[k]
            d_k = _node_slope(m_prev, m_next)
            x_left = times[k] - 2.0 * pk  # 过渡带外缘
            x_plat_l = times[k] - pk      # 平台左缘
            x_plat_r = times[k] + pk      # 平台右缘
            x_right = times[k] + 2.0 * pk  # 过渡带外缘

            if x_left > cursor_x:
                add(cursor_x, x_left, semis[k] + m_prev * (cursor_x - times[k]),
                    semis[k] + m_prev * (x_left - times[k]),
                    m_prev, m_prev, _LINEAR)
            if pk > 0.0:
                # 左过渡带：斜率 m_prev -> d_k。
                add(x_left, x_plat_l, semis[k] - 2.0 * pk * m_prev,
                    semis[k] - pk * d_k, m_prev, d_k, _QUINTIC)
                # 平台：斜率 d_k，节点处精确为 s_k。
                add(x_plat_l, x_plat_r, semis[k] - pk * d_k,
                    semis[k] + pk * d_k, d_k, d_k, _LINEAR)
                # 右过渡带：斜率 d_k -> m_next。
                add(x_plat_r, x_right, semis[k] + pk * d_k,
                    semis[k] + 2.0 * pk * m_next, d_k, m_next, _QUINTIC)
            cursor_x = x_right

        # ---- 末节点的向外过渡：斜率 m_{n-2} -> 0。----
        last = n - 1
        pl = p[last]
        x_end = times[last] - 2.0 * pl
        m_prev = slopes[-1]
        if x_end > cursor_x:
            add(cursor_x, x_end, semis[last] + m_prev * (cursor_x - times[last]),
                semis[last] - 2.0 * pl * m_prev, m_prev, m_prev, _LINEAR)
        if pl > 0.0:
            add(times[last] - 2.0 * pl, times[last],
                semis[last] - 2.0 * pl * m_prev, semis[last], m_prev, 0.0,
                _QUINTIC)

        if not pieces:
            # 理论上不会出现（至少两个不同节点），兜底为常数曲线。
            pieces.append((times[0], times[-1], semis[0], semis[-1], 0.0, 0.0,
                           _LINEAR))
        self._pieces = tuple(pieces)
        self._starts = tuple(q[0] for q in pieces)

    # ------------------------------------------------------------------
    # 求值
    # ------------------------------------------------------------------
    def semi(self, t):
        """半音曲线值（节点处精确；时间超范围取端点值；钳制到 ±max_semi）。"""
        if not _is_number(t):
            raise InvalidParameterError("t 必须是实数")
        t = float(t)
        if math.isnan(t):
            raise InvalidParameterError("t 不能是 nan")

        times = self._times
        semis = self._semis
        if t <= times[0]:
            return semis[0]
        if t >= times[-1]:
            return semis[-1]

        # 节点处显式返回节点值，保证逐位精确。
        k = bisect_right(times, t) - 1
        if t == times[k]:
            return semis[k]

        x0, x1, y0, y1, m0, m1, kind = self._pieces[bisect_right(self._starts, t) - 1]
        if kind == _QUINTIC:
            s = _hermite5(x0, x1, y0, y1, m0, m1, t)
        else:
            s = y0 + m0 * (t - x0)

        limit = self._max_semi
        if s > limit:
            return limit
        if s < -limit:
            return -limit
        return s

    def ratio(self, t):
        """频率比 ``2 ** (semi(t) / 12)``。"""
        return 2.0 ** (self.semi(t) / 12.0)

    # ------------------------------------------------------------------
    # 处理
    # ------------------------------------------------------------------
    def process(self, samples):
        """变调重采样（相位累加 + 线性插值），返回与输入等长的新列表。

        读取相位从 0 开始；每输出一个样本，相位前进 ``ratio(j / rate)``。
        相位超出输入范围时钳制到端点。输入列表不被修改。
        """
        try:
            buf = list(samples)
        except TypeError:
            raise InvalidParameterError("samples 必须是可迭代的实数序列") from None
        n = len(buf)
        if n == 0:
            return []

        times = self._times
        semis = self._semis
        t_first = times[0]
        t_last = times[-1]
        pieces = self._pieces
        starts = self._starts
        limit = self._max_semi
        inv_rate = 1.0 / self._rate
        br = bisect_right

        last = n - 1
        out = [0.0] * n
        pos = 0.0

        for j in range(n):
            # ---- 半音曲线求值（与 semi() 相同，内联以提速）----
            t = j * inv_rate
            if t <= t_first:
                s = semis[0]
            elif t >= t_last:
                s = semis[-1]
            else:
                x0, x1, y0, y1, m0, m1, kind = pieces[br(starts, t) - 1]
                if kind == _QUINTIC:
                    d = x1 - x0
                    u = (t - x0) / d
                    u2 = u * u
                    u3 = u2 * u
                    u4 = u3 * u
                    u5 = u4 * u
                    s = ((1.0 - 10.0 * u3 + 15.0 * u4 - 6.0 * u5) * y0
                         + (u - 6.0 * u3 + 8.0 * u4 - 3.0 * u5) * d * m0
                         + (10.0 * u3 - 15.0 * u4 + 6.0 * u5) * y1
                         + (-4.0 * u3 + 7.0 * u4 - 3.0 * u5) * d * m1)
                else:
                    s = y0 + m0 * (t - x0)
                if s > limit:
                    s = limit
                elif s < -limit:
                    s = -limit

            # ---- 读取输入（线性插值）----
            if pos >= last:
                out[j] = float(buf[last])
            elif pos <= 0.0:
                out[j] = float(buf[0])
            else:
                i = int(pos)
                f = pos - i
                a = buf[i]
                out[j] = a + f * (buf[i + 1] - a)

            pos += 2.0 ** (s * _INV12)

        return out
