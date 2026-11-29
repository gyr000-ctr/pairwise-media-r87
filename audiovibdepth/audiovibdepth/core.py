"""audiovibdepth 核心 API（仅标准库）。

颤音深度包络：LFO 振幅按可配起振时间 ``attack`` 线性渐入（延迟起振），
起振结束后保持满深度。LFO 相位采用逐样本累加器，保证相邻样本相位差
有上界（相位连续）。
"""

import math

_TWO_PI = 2.0 * math.pi


class VibDepth:
    def __init__(self, rate, freq, depth, attack):
        """构造颤音深度处理器。

        :param rate: 采样率（Hz），必须为正的有限数
        :param freq: LFO 频率（Hz），必须为正的有限数
        :param depth: 颤音深度，取值 [0.0, 1.0]
        :param attack: 起振时间（秒），必须为正的有限数
        :raises ValueError: 参数非法时抛出，可按异常类型区分
        """
        if not math.isfinite(rate) or not rate > 0:
            raise ValueError("rate must be a positive finite number")
        if not math.isfinite(freq) or not freq > 0:
            raise ValueError("freq must be a positive finite number")
        if not math.isfinite(depth) or not (0.0 <= depth <= 1.0):
            raise ValueError("depth must be within [0.0, 1.0]")
        if not math.isfinite(attack) or not attack > 0:
            raise ValueError("attack must be a positive finite number")

        self.rate = float(rate)
        self.freq = float(freq)
        self.depth = float(depth)
        self.attack = float(attack)
        # 每个样本的相位增量（常数）；累加器相邻差围绕此值、仅有 1 ULP 级偏差，上界确定
        self._phase_inc = _TWO_PI * self.freq / self.rate
        # 起振段对应的样本数（浮点），envelope(t)=depth*t/attack 等价于
        # depth * i / (rate*attack)，避免逐样本做除法
        self._attack_samples = self.rate * self.attack

    def envelope(self, t):
        """深度包络（解析公式的直接实现）。

        ``e(t) = depth * clamp(t / attack, 0.0, 1.0)``，
        因此取值在 [0, depth] ⊆ [0, 1] 且关于 t 单调不减。
        """
        if not math.isfinite(t):
            raise ValueError("t must be a finite number")
        if t <= 0.0:
            return 0.0
        if t >= self.attack:
            return self.depth
        return self.depth * (t / self.attack)

    def process(self, samples):
        """对整段样本施加深度受包络控制的 LFO，返回新列表（不改输入）。"""
        # 深度 0 时包络恒为 0，输出与输入逐样本相等（加 0.0 在浮点下恒等）
        if self.depth == 0.0:
            return [float(x) for x in samples]

        inc = self._phase_inc
        depth = self.depth
        attack_samples = self._attack_samples
        sin = math.sin
        n = len(samples)
        # 起振段覆盖所有 i/attack_samples < 1 的样本，其余进入平稳段
        n_ramp = min(n, math.ceil(attack_samples))

        result = [0.0] * n
        # 相位累加器：样本 i 对应解析时刻 t_i = i/rate，相位 = inc*i，
        # 相邻样本相位差以 inc 为界（仅 1 ULP 舍入偏差），相位连续
        phase = 0.0

        # 起振段：包络线性渐入，env_i = depth * i / (rate*attack)
        for i in range(n_ramp):
            result[i] = float(samples[i]) + depth * (i / attack_samples) * sin(phase)
            phase += inc

        # 平稳段：包络恒为 depth
        for i in range(n_ramp, n):
            result[i] = float(samples[i]) + depth * sin(phase)
            phase += inc

        return result
