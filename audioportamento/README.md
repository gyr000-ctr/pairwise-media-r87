# audioportamento

## 题面（可直接粘贴）

滑音（目标音高 + 时间常数）。约束：音高按指数逼近且与解析式 ≤1e-9；到达目标的时间常数可配；滑音期间频率连续（相邻差有上界）；目标变化时从当前位置继续（不跳变，≤1e-12）；100 万样本不超过 700 ms；非法时间常数可区分报错。 工作目录为仓库内的 audioportamento/。 验收：cd audioportamento && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audioportamento && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
