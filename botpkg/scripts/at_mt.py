import os
import datetime
import re
import pandas as pd
from botpkg import utils, file_cat
import file_identify
import math
import unicodedata
# "@", "muti", Report name start with "CM301/CMM/PA/PR/PS/RI/RP/SA/UN/VS/XA/ML"
# "host", Report name start with "ML"(MLPAAA1)
part_of_rp = ['CM301','CMM','PA','PR','PS','RI','RP','SA','UN','VS','XA','ML']

def process_module(file_path, report_info, log_path, temp):
    error_flag = False
    # Use Log in function
    # log_message = f"Report name validation succeed for file: {file_name}"
    # write_log(log_path + '/test.txt', log_message)

    # 開始子流程處理
    data_dict = {}
    title_list = []
    date_list = []
    file_name = report_info['file_name']

    try:
        # STEP_1 讀取文件的每一行並儲存到字典中
        print(report_info)
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            lines = file.readlines()
        for index, line in enumerate(lines, start=1):
            # 科處理+資料位移，整個if
            if len(line) > 170:
                if "科\n" in line:
                    line = "\n"
                else:
                    pattern = r"[^\s\x0c].*"
                    line = re.search(pattern, line).group()+'\n'
            data_dict[index] = line
            normalized_line = unicodedata.normalize("NFKC", line)
            if report_info['params_rp_name'] in normalized_line:
                title_list.append(index)
            if report_info['params_dateString'] in line:
                date_list.append(index)
        total_lines = len(data_dict)  # 刪除頁尾空白使用
        # print("title_list", title_list)
        # print("date_list", date_list)
        print(total_lines)

        # STEP_2 先看塞多少空格
        # data_dict[date_list[0]]  # 目標日期字串位置
        rp_position = report_info['rp_position']
        print(rp_position)
        num_space = 0
        if rp_position == int(report_info['params_date_position']):  #强制轉換為整數
            log_message = f"Rp's date string position is correct, no need to adjest."
            utils.write_log(log_path, log_message)
            print("不用塞空格")
        else:
            log_message = f"Rp's date string position is wrong, need to adjest."
            utils.write_log(log_path, log_message)
            print("需要空格處理")
            if rp_position < int(report_info['params_date_position']):
                num_space = int(report_info['params_date_position']) - rp_position
                log_message = f"Process number space: {file_name}"
                utils.write_log(log_path, log_message)
                # 空格數量寫定
                # spaces = '\u0020' * num_space
                # title_spaces = '\u0020' * (num_space-1)
                print("空格數量寫定")
            else:
                print("格式錯誤")
                log_message = f"Date(string from params) not found in file: {file_name}"
                utils.write_log(log_path, log_message)
                temp = temp + "報表內容異常/"
                file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
                error_flag = True
                return error_flag

        # STEP_3 列數調整title_list變成換頁符號位置
        rp_date_row = report_info['rp_date_row']
        row_Address = int(report_info['params_different'])
        print("rp_date_row", rp_date_row)
        print("row_Address", row_Address)
        # # 0列邏輯
        # if row_Address == 0:
        # title_list = date_list  # 換頁的title
        # 其他非0
        for i in range(len(date_list)):
            check = date_list[i] - title_list[i]  # 6-3
            # 標題在日期上面(可能要刪中間空行)不讓標題消失
            if date_list[i] > title_list[i]:
                num_row = 0  # 計算刪除的列個數
                for j in range(date_list[i], title_list[i], -1):
                    if data_dict[j] == '\n':
                        num_row += 1
                        del data_dict[j]
                if num_row >= check - row_Address:
                    title_list[i] = date_list[i] - row_Address - num_row
                    log_message = f"Date position > title position: {file_name}"
                    utils.write_log(log_path, log_message)
                else:
                    print("格式錯誤")
                    log_message = f"Date(string from params) not found in file: {file_name}"
                    utils.write_log(log_path, log_message)
                    temp = temp + "報表內容異常/"
                    file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
                    error_flag = True
                    return error_flag
            elif row_Address == 0:
                title_list[i] = date_list[i] - row_Address
                log_message = f"different = 0: {file_name}"
                utils.write_log(log_path, log_message)
            else:
                #title_list[i] = date_list[i] - row_Address
                title_list[i] = (date_list[i] - row_Address + 0.5)
                data_dict[(date_list[i] - row_Address + 0.5)] = '\n'
                log_message = f"Date position < title position: {file_name}"
                utils.write_log(log_path, log_message)

        spaces = ' ' * num_space
        title_spaces = ' ' * (num_space - 1)

        # 換頁符號前空ROW刪除
        for i in range(len(title_list)):
            for j in range(math.floor(title_list[i]-1), 0, -1):
                if data_dict[j] == '\n' in data_dict[j]:
                    del data_dict[j]
                else:
                    break  #有資料就留

        # 刪除頁尾空ROW
        for i in reversed(range(total_lines)):
            if data_dict[i] == '\n':
                del data_dict[i]
            else:
                break

        # 最後將字典的内容寫入文件(索引值及資料夾位置)
        symbol_lst = []
        sorted_values = sorted(data_dict.keys())  # end字典
        with open(file_path, 'w', encoding='utf-8', errors='ignore') as file:
            for index in sorted_values:
                value = data_dict[index]
                if index in title_list:
                    file.write('@' + title_spaces + str(value))
                    symbol_lst.append(index)
                    # print(symbol_lst)
                else:
                    file.write(spaces + str(value))

        symbol = '@'
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            lines = file.readlines()
            error_occurred, processed_lines = file_cat.check_page_distance(file_path, lines, log_path, symbol, max_lines=66)
    
        # print(processed_lines[:10])
        if error_occurred:
            file.close()
            temp = temp + "報表內容刪除後仍超過66行/"
            target_folder = file_identify.exceed66_target_folder(report_info, temp, log_path)
            file_identify.move_and_rename_file(target_folder, report_info, log_path)
            # file_identify.close_and_move_file(file_path, temp, log_path)
            error_message = "Error: Page distance exceeds 66 lines. File moved from input to temp."
            print(error_message)
            utils.write_log(log_path, error_message)
            error_flag = True
        else:
            with open(file_path, 'w', encoding='utf-8', errors='ignore') as file:
                file.writelines(processed_lines)
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                lines = file.readlines() 

                for idx, line in enumerate(lines):
                    if report_info['params_dateString'] in line:
                        date_position = line.find(report_info['params_dateString'])
                        if int(report_info['params_date_position']) == int(date_position) + 1:
                            log_message = f"rp date row len line is match:', {len(line)}"
                            utils.write_log(log_path, log_message)
                            break
                        else:
                            log_message = f"rp date row len line does not match:', 'len date_position:', {date_position,'len params_date_position:', len(report_info['params_date_position'])}"
                            utils.write_log(log_path, log_message)
                            error_flag = True
                            
    except Exception as e:
        log_message = "An error occurred: " + str(e)
        utils.write_log(log_path, log_message)
        error_flag = True

    return error_flag