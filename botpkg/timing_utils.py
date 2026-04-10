import time

class GlobalTimer:
    def __init__(self):
        self.start = time.perf_counter()
        self.last = self.start

    def reset(self):
        """重設計時器"""
        self.start = time.perf_counter()
        self.last = self.start
        print("[耗時檢查] 計時器已重設")

    def log(self, label=""):
        """紀錄當下的耗時狀態"""
        now = time.perf_counter()
        interval = now - self.last
        total = now - self.start
        print(f"[耗時檢查] {label} | 區間: {interval:.6f} 秒 | 累積: {total:.6f} 秒")
        self.last = now


# 建立一個全域的 Timer
_global_timer = GlobalTimer()

def log_time(label=""):
    """在任何地方呼叫 log_time('描述') 即可記錄時間"""
    _global_timer.log(label)

def reset_timer():
    """重設全域計時器"""
    _global_timer.reset()






