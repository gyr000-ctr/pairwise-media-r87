# audioglide

## 题面（可直接粘贴）

滑音（分数延迟 + 斜坡）。约束：延迟按音高比换算且与解析式 ≤1e-9；分数延迟插值与精确延迟对照 ≤1e-6；延迟始终为正（≥1 采样）；滑音期间输出连续（相邻差有上界）；100 万样本不超过 700 ms；非法音高比可区分报错。 工作目录为仓库内的 audioglide/。 验收：cd audioglide && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audioglide && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
