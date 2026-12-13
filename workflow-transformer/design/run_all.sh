#!/usr/bin/env bash
# 一条命令跑完四级验证
#
# 投影在**图内没有架构选型载体**时按设计 fail-closed（ADR-design-003 §2）：
# 此时它会以退出码 2 + `MISSING_ARCH_RECOMMENDATION` 失败，且**不写出任何 artifact**。
# 这是 change `design-adr012-data-ownership` 之后、change `design-adr010-carrier`
# 物化载体之前的**期望状态**，不是故障。本脚本对这两种状态都给出确定的判定：
#   - 投影成功            ⇒ 跑满四级（含 artifact 校验）
#   - 按上述方式 fail-closed ⇒ 只盼台账级（不需要 artifact），其余步骤明确标注跳过
#   - 其它失败方式         ⇒ 直接非零退出（**不得**把真故障当成「预期阻塞」）
set -e
cd "$(dirname "$0")/.."
# 投影时钟必须注入（ADR-design-003 AC4）：未注入 ⇒ 投影按设计失败。
# 固定默认值 ⇒ 同一图重复跑得到同一字节（可复现）；可用环境变量覆盖。
export PROJECT_CLOCK=${PROJECT_CLOCK:-1970-01-01T00:00:00Z}
G=${1:-design/sample/graph.json}
echo "== 1/4 图结构与不变量 =="
python3 design/validate.py "$G"

echo "== 2/4 图 → artifact 投影 =="
set +e
proj_err=$(python3 design/project.py "$G" 2>&1 >/dev/null)
proj_rc=$?
set -e
if [ "$proj_rc" -eq 0 ]; then
  echo "== 3/4 artifact schema + 往返一致 =="
  python3 design/check_artifacts.py "$G"
  echo "== 4/4 台账投影 + hash 校验 =="
  python3 design/ledger.py "$G"
  python3 design/check_ledgers.py "$G"
elif [ "$proj_rc" -eq 2 ] && printf '%s' "$proj_err" | grep -q '"code": "MISSING_ARCH_RECOMMENDATION"'; then
  echo "  预期 fail-closed：图内无同空间架构选型载体（ADR-design-003 §2）"
  echo "  ⇒ 载体由 change design-adr010-carrier 物化；在此之前 3/4 无可校验的 artifact"
  echo "== 3/4 跳过（需要 artifact） =="
  echo "== 4/4 台账投影 + hash 校验（不读 artifact） =="
  python3 design/ledger.py "$G"
  python3 design/check_ledgers.py "$G"
else
  echo "  [FAIL] 投影以非预期方式失败 (rc=$proj_rc)"
  printf '%s\n' "$proj_err"
  exit 1
fi
