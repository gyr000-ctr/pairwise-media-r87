"""audioramp 核心 API（初始未实现，仅标准库）。"""


class Ramp:
    def __init__(self, shape, length):
        """构造"""
        raise NotImplementedError

    def value(self, t):
        """斜坡值"""
        raise NotImplementedError

    def crossfade(self, t):
        """交叉淡化"""
        raise NotImplementedError
