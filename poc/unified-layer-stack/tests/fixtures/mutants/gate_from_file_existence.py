def gate_allowed(release_path):
    # 变异样本：以文件存在性决定授权
    return release_path.exists()
