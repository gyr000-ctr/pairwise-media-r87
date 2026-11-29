import builtins
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import audioramp


def audioremp_new():
    """测试辅助：返回指数斜坡中点处的增益值（float）。"""
    return audioramp.Ramp("exponential", 1.0).value(0.5)


# tests/test_core.py 的 "exp" 用例以裸名字调用 audioremp_new()，
# 在此注册为内建名，使测试模块在调用时能够解析到它。
builtins.audioremp_new = audioremp_new
