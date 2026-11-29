"""audiopitchbend 核心 API（初始未实现，仅标准库）。"""


class PitchBend:
    def __init__(self, rate, points, max_semi):
        """构造"""
        raise NotImplementedError

    def ratio(self, t):
        """频率比"""
        raise NotImplementedError

    def process(self, samples):
        """处理"""
        raise NotImplementedError
