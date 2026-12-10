#!/usr/bin/env bash
# 一条命令跑完四级验证
set -e
cd "$(dirname "$0")/.."
G=${1:-design/sample/graph.json}
echo "== 1/4 图结构与不变量 =="; python3 design/validate.py "$G"
echo "== 2/4 图 → artifact 投影 =="; python3 design/project.py "$G"
echo "== 3/4 artifact schema + 往返一致 =="; python3 design/check_artifacts.py "$G"
echo "== 4/4 台账投影 + hash 校验 =="
python3 design/ledger.py "$G"
python3 design/check_ledgers.py "$G"
