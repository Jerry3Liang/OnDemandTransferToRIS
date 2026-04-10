import os
from botpkg import utils

# def remove_empty_lines(new_lines, start_line, end_line):
#     for j in range(start_line -1 , end_line -1, -1):
#         if new_lines[j].strip() == "":
#         # if lines[j] == '\n':
#             del new_lines[j]
#     return new_lines

# def check_page_distance(file_path, lines, temp, log_path, symbol, max_lines=66):
#     pg_lines = []  # 換頁符號line_index
#     error_flag = False
#     new_lines = lines[:] 

#     # print(len(lines), 1 )
#     for idx, line in enumerate(lines):
#         if line.startswith(str(symbol)):
#             pg_lines.append(idx)
#     pg_lines.append(len(lines)-1) #最後一行

#     for i in reversed(range(1, len(pg_lines))):
#         line_distance = pg_lines[i] - pg_lines[i - 1]
#         # print(f"line distance: {line_distance}", type(max_lines), max_lines, type(line_distance))
#         # log_message = f"line distance: {line_distance}"
#         # utils.write_log(log_path, log_message)
#         if line_distance > max_lines:
#             print(f"Page distance exceeds 66 lines. Starting to remove empty lines in report.")
#             log_message = "Page distance exceeds 66 lines. Starting to remove empty lines in report."
#             utils.write_log(log_path, log_message)

#             start_line = pg_lines[i]  # 開始移除的行
#             end_line = pg_lines[i - 1]  # 結束移除的行

#             # new_lines = lines[:]
#             new_lines = remove_empty_lines(new_lines, start_line, end_line)
#             # lines = remove_empty_lines(lines, start_line, end_line)

#             with open(file_path, 'w', encoding='big5', errors='ignore') as file:
#                 file.writelines(new_lines)  

#             for i in reversed(range(1, len(pg_lines))):
#                 line_distance = pg_lines[i] - pg_lines[i - 1]
#                 # print(f"line distance: {line_distance}", type(max_lines), max_lines, type(line_distance))
#                 # log_message = f"line distance: {line_distance}"
#                 # utils.write_log(log_path, log_message)
#                 if line_distance > max_lines:
#                     print(f"After removing empty lines, page distance still exceeds 66 lines.")
#                     log_message = "After removing empty lines, page distance still exceeds 66 lines."
#                     utils.write_log(log_path, log_message)
#                     error_flag = True

#         # break
#     return error_flag, new_lines

# with open(file_path, 'r', encoding='big5', errors='ignore') as file:
#     lines = file.readlines()
#     error_occurred, processed_lines = check_page_distance(lines, temp, log_path, max_lines=66)

# if error_occurred:
#     close_and_move_file(file_path, temp, log_path)
#     error_message = "Error: Page distance exceeds 66 lines. File moved from input to temp."
#     print(error_message)
#     utils.write_log(log_path, error_message)
# else:
#     with open(file_path, 'w', encoding='big5', errors='ignore') as file:
#         file.writelines(processed_lines) 

import os
from botpkg import utils

def remove_empty_lines(new_lines, start_line, end_line):
    return [line for i, line in enumerate(new_lines) if i > start_line or i < end_line or line.strip()]
    # return [line for i, line in enumerate(new_lines) if line.strip()]

def check_page_distance(file_path, lines, log_path, symbol, max_lines=66):
    pg_lines = []  # 換頁符號line_index
    error_flag = False
    new_lines = lines[:]  # 保留原始行的副本

    for idx, line in enumerate(lines):
        if line.startswith(str(symbol)):
            pg_lines.append(idx + 1) 
    pg_lines.append(len(lines))  # 最後一行idx
    # print(pg_lines)

    for i in range(len(pg_lines) - 1, 0, -1): #最後一個idx到第一個idx
        start_line = pg_lines[i]
        end_line = pg_lines[i-1]
        line_distance = pg_lines[i] - pg_lines[i - 1]

        if line_distance > max_lines:
            print(f"Page distance: {pg_lines[i - 1]}~{pg_lines[i]} exceeds {max_lines} lines. Starting to remove empty lines in the report.")
            log_message = f"Page distance: {pg_lines[i - 1]}~{pg_lines[i]} exceeds {max_lines} lines. Starting to remove empty lines in the report."
            utils.write_log(log_path, log_message)

            new_lines = remove_empty_lines(new_lines, start_line, end_line)

    with open(file_path, 'w', encoding='big5', errors='ignore') as file:
        file.writelines(new_lines)

    # 檢查新的 line_distance 是否仍然大於 max_lines 
    pg_lines=[]        
    for idx, line in enumerate(new_lines):
        if line.startswith(str(symbol)):
            pg_lines.append(idx + 1) 
    pg_lines.append(len(new_lines))  # 最後一行idx

    for i in range(len(pg_lines) - 1, 0, -1): #最後一個idx到第一個idx
        start_line = pg_lines[i]
        end_line = pg_lines[i-1]
        line_distance = pg_lines[i] - pg_lines[i - 1]

        if line_distance > max_lines:
            print(f"After removing empty lines,{pg_lines[i - 1]} ~{pg_lines[i]} still exceeds {max_lines} lines.")
            log_message = f"After removing empty lines,{pg_lines[i - 1]} ~{pg_lines[i]} still exceeds {max_lines} lines."
            utils.write_log(log_path, log_message)
            error_flag = True
            if error_flag:
                return error_flag, new_lines

    return error_flag, new_lines

# file_path = "file.txt"
# log_path = "log.txt"
# symbol = "@"
# max_lines = 66

# with open(file_path, 'r', encoding='big5', errors='ignore') as file:
#     lines = file.readlines()

# error_flag, new_lines = check_page_distance(file_path, lines, log_path, symbol, max_lines)
# if not error_flag:
#     print("Page distances within the threshold.")

