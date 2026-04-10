import os
import re
from datetime import datetime

def process_report(report_path):
    # 讀取報表內容並儲存每一行至 lines 列表
    lines = []
    with open(report_path, "r") as file:
        for line in file:
            lines.append(line.strip())

    # 檢查報表內容的條件並執行相應的操作
    currency_found = False
    for i, line in enumerate(lines):
        if "CURRENCY - 901    SG CARDLINK" in line:
            # 擷取報表日期並與檔名中的日期進行比對
            file_date_match = re.search(r"FILE DATE-(\d{2}/\d{2}/\d{2})", line)
            if file_date_match:
                file_date = datetime.strptime(file_date_match.group(1), "%m/%d/%y")
                file_date_str = file_date.strftime("@%Y%m%d")
                if file_date_str in report_path:
                    # 將符合條件的列數記錄到 log 中
                    log_message = f"符合條件的列數: {i+1}"
                    write_to_log(log_message)

                    # 在該列最前面放置 1
                    lines[i] = f"1 {line}"
                    currency_found = True
                    break

    if currency_found:
        # 檢查該列是否為第一列以及前面的列是否皆為空
        if i > 0 and all(not lines[j].strip() for j in range(i)):
            # 刪除前面的空列，使該列成為第一列
            lines = lines[i:]
            log_message = f"第一列已調整為: {lines[0]}"
            write_to_log(log_message)
        else:
            # 複製原始檔案到 path/temp
            temp_path = "path/temp"
            os.makedirs(temp_path, exist_ok=True)
            temp_file_path = os.path.join(temp_path, os.path.basename(report_path))
            os.system(f"cp {report_path} {temp_file_path}")

            # 刪除前面的列，使該列成為第一列
            lines = lines[i:]
            log_message = f"第一列已調整為: {lines[0]}"
            write_to_log(log_message)

            # 呼叫預設動作或引發錯誤
            default_action()

    # 將調整後的報表內容寫回原始檔案
    with open(report_path, "w") as file:
        file.write("\n".join(lines))

def write_to_log(message):
    log_file_path = "path/log"
    with open(log_file_path, "a") as log_file:
        log_file.write(f"{message}\n")

def default_action():
    # 預設動作的程式碼
    print("執行預設動作")

# 讀取指定路徑下的報表
reports_directory = "path/input"
for file_name in os.listdir(reports_directory):
    file_path = os

