"""audioportamento 核心 API（初始未实现，仅标准库）。"""


class Portamento:
    def __init__(self, rate, tau):
        """构造"""
        raise NotImplementedError

    def set_target(self, hz):
        """设目标"""
        raise NotImplementedError

    def freq(self, t):
        """当前频率"""
        raise NotImplementedError
