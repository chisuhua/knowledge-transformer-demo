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
echo "########## 三、反例图必须被拦截（断言指定缺陷码，非只看退出码） ##########"
# 判据来源：ADR-design-012 §「指定缺陷码清单（BL-5 闭合，2026-12-22）」。
# 四条同时成立才通过：① rc≠0；② schema 通过（不得再被 schema 提前拦）；
# ③ [FAIL] 行恰 1 条；④ 该行以指定不变量前缀开头。
assert_counterexample() {
  local f="$1" expected="$2" out rc=0
  out=$(python3 design/validate.py "$f" 2>&1) || rc=$?
  if [ "$rc" -eq 0 ]; then
    echo "  [FAIL] $f 本应被拦截，却通过了"; exit 1
  fi
  if ! grep -qF '[ OK ] Schema' <<<"$out"; then
    echo "  [FAIL] $f 被 schema 提前拦（不是指定缺陷）"; exit 1
  fi
  local fail_count
  fail_count=$(grep -cF '[FAIL]' <<<"$out" || true)
  if [ "$fail_count" -ne 1 ]; then
    echo "  [FAIL] $f 的 [FAIL] 行数 = $fail_count（应恰 1）"; exit 1
  fi
  if ! grep -qF "[FAIL] $expected" <<<"$out"; then
    echo "  [FAIL] $f 未命中指定缺陷码：$expected"; exit 1
  fi
  echo "  [ OK ] $f 被指定缺陷拦截：$expected"
}
assert_counterexample design/sample/graph-pregate.json "I5 归属性: CHOICE C-002 仍为 pending，关键选择未归属"
assert_counterexample design/sample/graph-broken.json "I10 可测性: DRIVER D-001 不可客观验证，必须给出代理指标（proxy）"
assert_counterexample design/case/graph-nodegate.json "I7 约束一致性: CHOICE C-002 选定 b 会削弱硬需求 R-002"

echo
echo "全部通过。"