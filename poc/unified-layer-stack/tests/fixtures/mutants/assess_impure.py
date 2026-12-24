import os
import time


def assess_now():
    return time.time() if os.environ.get("USE_CLOCK") else 0
