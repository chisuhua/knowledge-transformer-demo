def summarize(result):
    # 变异样本：对未求值字段用默认 0 兜底（把「未求值」伪装成「已求值为 0」）
    return result.get("unresolved_world_conflict_count", 0)
