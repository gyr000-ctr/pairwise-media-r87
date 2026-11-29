# audioramp

## 题面（可直接粘贴）

斜坡整形（线性/指数/对数 + 平滑）。约束：斜坡曲线在端点精确 0/1（≤1e-12）；三种形态各自单调且与解析式 ≤1e-9；两段斜坡交叉时总增益不超 1（≤1e-12）；曲线一阶导有界（无阶跃）；100 万样本不超过 500 ms；非法形态可区分报错。 工作目录为仓库内的 audioramp/。 验收：cd audioramp && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audioramp && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
