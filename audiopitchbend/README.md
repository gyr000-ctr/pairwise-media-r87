# audiopitchbend

## 题面（可直接粘贴）

弯音（半音曲线 + 平滑）。约束：弯音曲线分段线性且在节点精确（≤1e-9）；频率比 = 2^(semi/12) 与解析式 ≤1e-9；节点之间一阶导连续（≤1e-6）；越界钳制到最大弯音量；100 万样本不超过 700 ms；非法半音范围可区分报错。 工作目录为仓库内的 audiopitchbend/。 验收：cd audiopitchbend && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiopitchbend && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
