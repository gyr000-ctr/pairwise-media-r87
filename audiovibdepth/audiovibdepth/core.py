"""audiovibdepth 核心 API（初始未实现，仅标准库）。"""


class VibDepth:
    def __init__(self, rate, freq, depth, attack):
        """构造"""
        raise NotImplementedError

    def envelope(self, t):
        """深度包络"""
        raise NotImplementedError

    def process(self, samples):
        """处理"""
        raise NotImplementedError
