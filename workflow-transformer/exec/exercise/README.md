# WP-004 端到端演练产物

本次演练发现实现存在真实缺陷（进程重启可绕过终止），因此这里的
submission / verdict 是 **REJECTED** 版本，与回归夹具（VERIFIED 正例）刻意分开存放，
避免相互覆盖。

- `case2/WP-004/submission.json`  实施者提交（含可复现命令与真实输出）
- `case2/WP-004/verdict.json`     验证者判定（追加了契约外的重启场景）
- `case2/WP-004/src/test_persistence.py`  追加场景，复现"重启即绕过"

结论与修订清单见根目录 `执行域演练报告.md`。
