#!/usr/bin/env bash
# 计划侧最小内核：两个真实设计 → 计划图，逐项校验 + 回归测试
set -euo pipefail
cd "$(dirname "$0")/.."
for c in case2 case4; do
  echo "---------- 计划校验: $c ----------"
  python3 plan/validate_plan.py "plan/$c/plan.json"
done
echo
echo "---------- 回归测试（CPM + P1–P8） ----------"
python3 -m unittest discover -s plan/tests -v
echo
echo "计划侧全部通过。"
