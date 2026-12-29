## Tasks

- [ ] ### Task 1: `e2e/` 包骨架 + `config/protocol.json`（协议数值唯一真源）
- [ ] ### Task 2: `prompts/` 制品包（manifest + lockfile + 模板块）
- [ ] ### Task 3: `e2e/provider.py` — D5 prompt 渲染链（含渲染域 call_meta 派生）
- [ ] ### Task 4: `e2e/provider.py` — HTTP 客户端 + 9 类失败分类 + 脱敏 + 预算硬闸 + 存证
- [ ] ### Task 5: `e2e/cases.py` — fixture 装载 + 三臂输入构造（共享种子 + 匿名化）
- [ ] ### Task 6: `e2e/classify.py` — 确定性 gold 比较器 + 失败分类映射
- [ ] ### Task 7: `e2e/arms.py` — 三臂 + hypothesis_draft 编排（调 change-A `run_one_arm`）
- [ ] ### Task 8: `e2e/report.py` — 封闭 schema 报告构造器 + `evaluate_live_acceptance`
- [ ] ### Task 9: `unified_layer_poc/exit_codes.py` — `LIVE_*` 四值（纯增）
- [ ] ### Task 10: `run_poc.py` — `--live` 委派 `e2e/` + `live-arms` 场景 + rc 优先级
- [ ] ### Task 11: 退役 `live_report.py` + 改写 `tests/test_live_report.py` + 同步 `tests/test_cli_contract.py`
- [ ] ### Task 12: `tests/test_e2e_guards.py` — EG1–EG10 + M1–M10 mutant
- [ ] ### Task 13: `compiler/tests/test_single_impl.py` — 纯增量扩展（单文件路径输入）
- [ ] ### Task 14: 离线 stub 真跑（loopback + **不 mock** 的 `provider.py` + 真实三臂编排）
- [ ] ### Task 15: 两层隔离三组断言 + 第一层产物禁键
- [ ] ### Task 16: 产物边界 + `receipt.json` 回执
- [ ] ### Task 17: T1–T16 判据自测样例（逐项挂到对应 AC）
- [ ] ### Task 18: 边界断言（AC-B1）+ 守卫兼容 + 收口回归
