#!/usr/bin/env bash
# 一条命令跑完四级验证
set -e
cd "$(dirname "$0")/.."
# 投影时钟必须注入（ADR-design-003 AC4）：未注入 ⇒ 投影按设计失败。
# 固定默认值 ⇒ 同一图重复跑得到同一字节（可复现）；可用环境变量覆盖。
export PROJECT_CLOCK=${PROJECT_CLOCK:-1970-01-01T00:00:00Z}
G=${1:-design/sample/graph.json}
echo "== 1/4 图结构与不变量 =="; python3 design/validate.py "$G"
echo "== 2/4 图 → artifact 投影 =="; python3 design/project.py "$G"
echo "== 3/4 artifact schema + 往返一致 =="; python3 design/check_artifacts.py "$G"
echo "== 4/4 台账投影 + hash 校验 =="
python3 design/ledger.py "$G"
python3 design/check_ledgers.py "$G"
