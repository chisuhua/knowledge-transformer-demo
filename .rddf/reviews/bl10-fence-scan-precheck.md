# BL-10 前置确认：覆盖代码围栏不会误红（2026-12-22，architect）

**BL-10 原文**（`.rddf/roadmap.md` backlog 表）：谓词守卫 `find_copies`（`compiler/tests/test_predicate_source.py`）**跳过代码围栏** ⇒ 定义式若被抄进 fenced block 即漏判；「若要覆盖围栏，需**先确认** `patch-protocol` 等文档的示例围栏不会误红」。owner = builder（下次改守卫时）。

**本记录做的是 architect 侧的前置确认**（不改代码——`compiler/tests/**` 不在 architect 写集）。

## 方法

1. 导入守卫真实数据：`GUARDED_FORMS`（G-a…G-h、G-l 的禁写形）+ `INDEX_STYLE_FORMS`（G-j 的 `options[chosen]` / `options[c.chosen]`）。
2. 对 `docs/**/*.md`（= `iter_doc_files()`，与 `find_copies` 同扫描面），**排除真源** `docs/architecture/design-e2e-predicates.md`（同 `find_copies`）。
3. 只取**围栏内**的行（``` 行 toggle），逐行匹配上述禁写形 —— 若 `find_copies` 去掉 `in_fence` 跳过，这些行就会成为命中（即「误红」）。

## 结果

```
hits inside fences: 0
```

⇒ **当前全仓文档的围栏内没有任何禁写形** ⇒ 覆盖围栏**不会**在现有文档上误红 ⇒ BL-10 的前置条件满足。

## 结论与下一步（builder）

- BL-10 可执行：把 `find_copies` 里的 `in_fence` 跳过去掉（同样可考虑 `find_index_style_lookups` 等同类扫描），并按本仓惯例补**正反例自检**（把 `E_disclose =` 抄进 fenced block 的合成文档 ⇒ 守卫必须命中）。
- ⚠️ 本记录是一次性脚本核对，**不构成实现证据**；persistent 断言由 builder 的 change 落。
- 注：`test_predicate_source.py` 另一处 `in_fence`（约 :293，表格列数对齐检查）与 BL-10 无关，不在本次范围。

## 复现命令

```
python3 - <<'EOF'
import sys; sys.path.insert(0,'compiler/tests')
import test_predicate_source as T
forms=[(k,f) for k,v in T.GUARDED_FORMS.items() for f in v]
hits=[]
for p in T.iter_doc_files():
    if T.rel(p)=="docs/architecture/design-e2e-predicates.md": continue
    fence=False
    for i,line in enumerate(p.read_text(encoding='utf-8').split('\n'),1):
        if line.strip().startswith('```'): fence = not fence; continue
        if not fence: continue
        for k,f in forms:
            if f in line: hits.append((T.rel(p),i,k,f))
        for f in T.INDEX_STYLE_FORMS:
            if f in line: hits.append((T.rel(p),i,'G-j',f))
print('hits inside fences:',len(hits)); print(hits[:20])
EOF
```
