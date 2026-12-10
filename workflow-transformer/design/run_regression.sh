#!/usr/bin/env bash
# 全量回归：五案例四级验证 + 26 项测试。任一环节失败即非零退出。
set -euo pipefail
cd "$(dirname "$0")/.."

CASES=(sample case case2 case3 case4)

echo "########## 一、五案例四级验证 ##########"
for c in "${CASES[@]}"; do
  echo
  echo "---------- $c ----------"
  bash design/run_all.sh "design/$c/graph.json"
done

echo
echo "########## 一·五、接口契约（设计 → 实施计划） ##########"
for c in "${CASES[@]}"; do
  echo "---------- handoff: $c ----------"
  python3 design/handoff.py "design/$c/graph.json"
  python3 design/check_handoff.py "design/$c/graph.json" | tail -2
done

echo
echo "########## 二、回归测试集（Positive / Negative / LedgerGuards） ##########"
python3 -m unittest discover -s design/tests -v

echo
echo "########## 三、反例图必须被拦截 ##########"
for f in design/sample/graph-broken.json design/sample/graph-pregate.json design/case/graph-nodegate.json; do
  if python3 design/validate.py "$f" >/dev/null 2>&1; then
    echo "  [FAIL] $f 本应被拦截，却通过了"; exit 1
  else
    echo "  [ OK ] $f 已被拦截"
  fi
done

echo
echo "全部通过。"