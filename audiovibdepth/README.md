# audiovibdepth

## 题面（可直接粘贴）

颤音深度包络（延迟起振 + 渐入渐出）。约束：深度包络按可配起振时间线性渐入且与解析式 ≤1e-9；深度 0 时恒等（≤1e-12）；包络在 [0,1] 且单调渐入；LFO 相位连续（相邻差有上界）；100 万样本不超过 600 ms；非法起振时间可区分报错。 工作目录为仓库内的 audiovibdepth/。 验收：cd audiovibdepth && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiovibdepth && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
