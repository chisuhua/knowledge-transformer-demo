#!/usr/bin/env bash
# 全系统回归：设计 → 计划 → 执行，三层内核 + 全部测试
set -euo pipefail
cd "$(dirname "$0")"
echo "################ 1/3 设计编译器 ################"
bash design/run_regression.sh
echo
echo "################ 2/3 实施计划编译器 ################"
for c in case2 case4; do
  echo "---------- 计划校验: $c ----------"
  python3 plan/validate_plan.py "plan/$c/plan.json"
done
python3 -m unittest discover -s plan/tests
echo
echo "################ 3/3 执行域（实施者 / 验证者） ################"
python3 -m unittest discover -s exec/tests
echo
echo "################ 全系统通过 ################"
