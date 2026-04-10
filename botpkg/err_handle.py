def debug_print(message):
    caller_frame = inspect.currentframe().f_back  # 获取调用者的帧
    line_number = caller_frame.f_lineno  # 获取调用者所在行号
    print(f"Debug at Line {line_number}: {message}")

