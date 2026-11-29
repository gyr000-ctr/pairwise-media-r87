"""audioglide 核心 API（初始未实现，仅标准库）。"""


class Glide:
    def __init__(self, rate, max_ratio):
        """构造"""
        raise NotImplementedError

    def delay(self, ratio):
        """延迟采样"""
        raise NotImplementedError

    def process(self, samples, ratio):
        """处理"""
        raise NotImplementedError
