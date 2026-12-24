"""变异样本：依赖 set 迭代顺序（随 PYTHONHASHSEED 漂移），违反确定性重放。"""
items = {f"h{i:03d}" for i in range(64)}
print(list(items))
