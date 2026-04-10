import os, shutil, pandas as pd,importlib, re, sys, datetime, inspect, time

def create_log_path(log_template):
    current_date = datetime.datetime.now().strftime("%Y%m%d")
    log_path = log_template.replace("@date", current_date)
    print("Log path:", log_path)  
    return log_path

#write log
def write_log(log_path, log_message):
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    script_name = os.path.basename(__file__) 
    full_log_message = f"[{script_name}] {current_time}: {log_message}"
    
    with open(log_path, 'a') as log_file:
        log_file.write(full_log_message + '\n')

def debug_print(message):
    caller_frame = inspect.currentframe().f_back  
    line_number = caller_frame.f_lineno  
    print(f"Debug at Line {line_number}: {message}")


