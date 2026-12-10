# 实施计划编译器 · 最小内核

设计侧（`design/`）的下游。输入是冻结的 `DesignHandoff`，输出是实施计划图。

## 跑

```bash
bash plan/run_plan.sh
```

## 包含

```
cpm.py                关键路径算法（唯一必须自证正确的算法）
validate_plan.py      P1–P9 不变量校验 + 回传校验 check_feedback
case2/ case4/         两个真实设计对应的计划图（夹具）
tests/test_plan.py    21 项测试（含 P9）：CPM 单测 + P1–P8 反例 + 正例
```

## 不包含（有意为之）

- **不做分解**：元素 → 工作包是 Decomposer（模型）的活，内核只校验结果
- **不做估算**：三点估算是 Estimator 的活
- **不做排期**：最小内核只做容量总量校验（P4），按周期的排布留到下一阶段
- **不做叙述**：路径图由 Reporter 生成

内核的职责只有两件：**算得对**（CPM）和**看得出错**（P1–P8）。
