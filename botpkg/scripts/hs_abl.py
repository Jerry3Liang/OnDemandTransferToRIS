import os
import datetime
from botpkg import utils, file_cat
import file_identify
import re
import pandas as pd
import math
import unicodedata
from collections import Counter

# from charset_normalizer import from_path


# "Host", Report name start with "ABL", year="0,125,4", "尚未收過此報表"
# "Host", Report name start with "ABL", year="0,150,4"
part_of_rp = ['ABL']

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
    situation = 1 # 1 代表第一個 XXX科上面 ; 2 代表正常 ; 3 代表 situation 2 的空白區域 ; 4 代表第二個 XXX科下面
    count_situation2_whitespace = 0 # 計算 situation 2 的空白行
    count_situation4_whitespace = 0 # 計算 situation 4 的空白行
    meet_unknow_department = False
    temp_data_list = [] # 暫存第 1個 XXX科上面的行數及第 2個 XXX科下面的行數 Index
    temp_date_reprotName_dict = {} # 暫存 "日期 : " 及 "報表名稱 : " 的 dictionary，key : 'a' / value : "日期 : " 那一行 ; key : 'b' / value : "報表名稱 : " 那一行
    temp_date_reprotName_line = 0 # 計算加了多少行 
    final_data_list = [] # 最後所有報表行數的 Index

    try:
        # STEP_1 讀取文件的每一行並儲存到字典中
        print(report_info)

        # # 偵測文件的編碼
        # result = from_path(file_path)
        # detected_encoding = result.best().encoding
        # print("編碼 3 :", detected_encoding)

        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            # 計算一個 file 有幾行
            line_count = sum(1 for line in file)
            # print(line_count)
            file.seek(0)  # 因計算整個 file 的行數指標已移到最後，所以須重置指標回到開頭
            lines = file.readlines()
        for index, line in enumerate(lines, start=1):
            # 科處理+資料位移，整個if
            # 特殊的 line 會超過 170
            if index >= line_count:
                break
            # if len(line) > 170:
            counter = Counter(line)
            whitespace = counter.get(' ', 0)
            changeLineChar = counter.get('\n', 0)
            # print('line : ', line)
            # print('whitespace', whitespace)
            # print('changeLineChar', changeLineChar)
            if situation == 1:    
                pattern = r"[^\s\x0c].*"    
                if "科\n" in line:
                    if len(line.strip()) > 8 and whitespace < 550:
                        line = re.sub(r"[^\s]*科\s*$", "", line).strip()
                        line = line.lstrip() + '\n'
                        temp_data_list.append(index + temp_date_reprotName_line)
                        data_dict[index + temp_date_reprotName_line] = line
                        # Python unicodedata 模組提供的 Unicode 正規化函式
                        # NFKC 的作用: 1. 將字元分解成最基本的 Unicode 組成部分，再進行重新組合。2. 進行「相容性轉換」，將具有相同語意的字元合併成標準字元
                        # NFKC 的優點: 1. 統一字元表示方式，避免同樣的內容因為不同的字元編碼形式而無法匹配。2. 提高搜尋與比較的準確性，例如 "①" 和 "1" 會被轉換為相同的 "1"。3. 減少不必要的字元變體，例如全形和半形轉換
                        normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 2
                        print('遇到第 1個 XXXXX科 : ', line)
                        continue           
                    else:    
                        line = '\n'
                        final_data_list.append(index + temp_date_reprotName_line)
                        data_dict[index + temp_date_reprotName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 2
                        print('遇到第 1個 XXXXX科，但只有 XXXXX科 : ', line)
                        continue
                else:
                    if len(line.strip()) > 8:
                        # line = re.search(pattern, line).group().lstrip() + '\n'
                        line = re.search(pattern, line).group().replace("\ufeff", "").lstrip() + '\n'
                        temp_data_list.append(index + temp_date_reprotName_line)
                        data_dict[index + temp_date_reprotName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        print('第 1個 XXXXX科上面的 line : ', line)
                        continue
                    else:
                        line = '\n'
                        final_data_list.append(index + temp_date_reprotName_line)
                        data_dict[index + temp_date_reprotName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        # print('第 2個 XXXXX科下面的空白 : ', line)
                        continue
            if situation == 2:
                counter = Counter(line)
                # 只顯示空白字元的統計
                whitespace = counter.get(' ', 0)
                # 只顯示換行符號的統計
                changeLineChar = counter.get('\n', 0)
                if changeLineChar == 1 and whitespace == 0 and '-' not in line:
                    if count_situation2_whitespace > 2:
                        situation = 3
                        data_dict[index + temp_date_reprotName_line] = line
                        final_data_list.append(index + temp_date_reprotName_line)
                        normalized_line = unicodedata.normalize("NFKC", line)
                        print('situation 2 的連續空白行的第 3行 : ', line)
                        continue
                    else:
                        count_situation2_whitespace += 1
                        # data_dict[index + temp_date_reprotName_line] = line
                        # final_data_list.append(index + temp_date_reprotName_line)
                        # normalized_line = unicodedata.normalize("NFKC", line)
                        print('situation 2 的空白行 : ', line)
                        continue
                else:
                    count_situation2_whitespace = 0    
                    data_dict[index + temp_date_reprotName_line] = line
                    final_data_list.append(index + temp_date_reprotName_line)
                    normalized_line = unicodedata.normalize("NFKC", line)
                    # report_info['params_rp_name'] 為 Config 資料夾裡 rp_params.xlsx 的 ReportName 欄位資料
                    if report_info['params_rp_name'] in normalized_line:
                        title_list.append(index + temp_date_reprotName_line)
                        temp_date_reprotName_dict['b'] = line
                    # report_info['params_dateString'] 為 Config 資料夾裡 rp_params.xlsx 的 Date 欄位資料     
                    if report_info['params_dateString'] in line:
                        date_list.append(index + temp_date_reprotName_line)
                        temp_date_reprotName_dict['a'] = line    
                    print('正常行 : ', line)
                    continue        
            if situation == 3:
                counter = Counter(line)
                # 檢查 line 是否為非空白字元及換行符號 (簡單來說就是有資料)
                has_other_chars = any(c not in (' ', '\n') for c in line)
                if has_other_chars:
                    if "科\n" in line:
                        line = '\n'
                        final_data_list.append(index + temp_date_reprotName_line)
                        data_dict[index + temp_date_reprotName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        meet_unknow_department = True
                        print('遇到 XXXXX科，但不知道是第 1個 or 第 2個 : ', line)
                        continue
                    elif meet_unknow_department:
                        if report_info['params_dateString'] in line:
                            # 遇到的是第 1個 XXXXX科，需先將之前存於 temp_data_list 的資料插入 final_data_list，並在插入前新增日期及報表名稱那兩行
                            situation = 2
                            # print('temp_data_list', temp_data_list)
                            if not len(temp_data_list) == 0:
                                if 'a' in temp_date_reprotName_dict and 'b' in temp_date_reprotName_dict:
                                    data_dict[index + temp_date_reprotName_line] = temp_date_reprotName_dict['a']
                                    data_dict[index + temp_date_reprotName_line + 1] = temp_date_reprotName_dict['b']
                                    normalized_line = unicodedata.normalize("NFKC", temp_date_reprotName_dict['a'])
                                    normalized_line = unicodedata.normalize("NFKC", temp_date_reprotName_dict['b'])  
                        
                                temp_data_list.insert(0, index + temp_date_reprotName_line + 1)
                                temp_data_list.insert(0, index + temp_date_reprotName_line)
                                title_list.append(index + temp_date_reprotName_line + 1)
                                date_list.append(index + temp_date_reprotName_line)
                                final_data_list.extend(temp_data_list)
                                temp_date_reprotName_line += 2
                                temp_data_list.clear() # 清空暫存的 temp_data_list
                                temp_date_reprotName_dict.clear() # 清空暫存的 temp_date_reprotName_dict

                            data_dict[index + temp_date_reprotName_line] = line
                            final_data_list.append(index + temp_date_reprotName_line)
                            normalized_line = unicodedata.normalize("NFKC", line)
                            date_list.append(index + temp_date_reprotName_line)
                            temp_date_reprotName_dict['a'] = line
                            meet_unknow_department = False
                            print('不知名 XXXXX科是第 1個且 XXXXX科上面沒有 line : ', line)
                            continue
                        else:
                            # 遇到的是第 2個 XXXXX科，繼續存入 temp_data_list 的資料
                            situation = 4
                            data_dict[index + temp_date_reprotName_line] = line
                            normalized_line = unicodedata.normalize("NFKC", line)
                            temp_data_list.append(index + temp_date_reprotName_line)
                            meet_unknow_department = False
                            print('不知名 XXXXX科是第 2個的下一行 : ', line)
                            continue    
                    else:
                        # temp_data_list 的長度如為 0，代表是遇到完美頁次
                        if not len(temp_data_list) == 0:
                            if 'a' in temp_date_reprotName_dict and 'b' in temp_date_reprotName_dict:
                                data_dict[index + temp_date_reprotName_line] = temp_date_reprotName_dict['a']
                                data_dict[index + temp_date_reprotName_line + 1] = temp_date_reprotName_dict['b']
                                normalized_line = unicodedata.normalize("NFKC", temp_date_reprotName_dict['a'])
                                normalized_line = unicodedata.normalize("NFKC", temp_date_reprotName_dict['b'])  
                        
                            temp_data_list.insert(0, index + temp_date_reprotName_line + 1)
                            temp_data_list.insert(0, index + temp_date_reprotName_line)
                            title_list.append(index + temp_date_reprotName_line + 1)
                            date_list.append(index + temp_date_reprotName_line)
                            final_data_list.extend(temp_data_list)
                            temp_date_reprotName_line += 2
                            temp_data_list.clear() # 清空暫存的 temp_data_list
                            temp_date_reprotName_dict.clear() # 清空暫存的 temp_date_reprotName_dict
                        line = re.search(pattern, line).group().replace("\ufeff", "").lstrip() + '\n'
                        temp_data_list.append(index + temp_date_reprotName_line)
                        data_dict[index + temp_date_reprotName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 1
                        print('沒遇到第 2個 XXXXX科，直接遇到第 1個 XXXXX科上面的 line : ', line)
                        continue
                else:    
                    # data_dict[index + temp_date_reprotName_line] = line
                    # final_data_list.append(index + temp_date_reprotName_line)
                    # normalized_line = unicodedata.normalize("NFKC", line)   
                    print('situation 3 的空白行 : ', line)
                    continue
            if situation == 4:
                if count_situation4_whitespace > 3:
                    if 'a' in temp_date_reprotName_dict and 'b' in temp_date_reprotName_dict:
                        data_dict[index + temp_date_reprotName_line] = temp_date_reprotName_dict['a']
                        data_dict[index + temp_date_reprotName_line + 1] = temp_date_reprotName_dict['b']
                        normalized_line = unicodedata.normalize("NFKC", temp_date_reprotName_dict['a'])
                        normalized_line = unicodedata.normalize("NFKC", temp_date_reprotName_dict['b'])  
                    
                    temp_data_list.insert(0, index + temp_date_reprotName_line + 1)
                    temp_data_list.insert(0, index + temp_date_reprotName_line)
                    title_list.append(index + temp_date_reprotName_line + 1)
                    date_list.append(index + temp_date_reprotName_line)
                    final_data_list.extend(temp_data_list)
                    temp_date_reprotName_line += 2
                    temp_data_list.clear() # 清空暫存的 temp_data_list
                    temp_date_reprotName_dict.clear() # 清空暫存的 temp_date_reprotName_dict
                    situation = 1
                    count_situation4_whitespace = 0
                    continue    
                counter = Counter(line)
                # 只顯示空白字元的統計
                whitespace = counter.get(' ', 0)
                # 只顯示換行符號的統計
                changeLineChar = counter.get('\n', 0)
                if changeLineChar == 1 and whitespace == 0 and '-' not in line:
                    count_situation4_whitespace += 1
                    data_dict[index + temp_date_reprotName_line] = line
                    temp_data_list.append(index + temp_date_reprotName_line)
                    normalized_line = unicodedata.normalize("NFKC", line)
                    # print('situation 4 的空白行 : ', line)
                    continue
                else:
                    count_situation4_whitespace = 0
                    data_dict[index + temp_date_reprotName_line] = line
                    # print([ord(char) for char in line[:10]])  # 檢查前 10 個字元
                    normalized_line = unicodedata.normalize("NFKC", line)
                    temp_data_list.append(index + temp_date_reprotName_line)
                    print('第 2個 XXXXX科下面的 line : ', line)
        total_lines = len(data_dict)  # 刪除頁尾空白使用
        print(total_lines)
        print(title_list)
        print(date_list)

        # STEP_2 先看塞多少空格
        # data_dict[date_list[0]]  # 目標日期字串位置
        # report_info['rp_position'] 為 Config 資料夾裡 rp_params.xlsx 的 Date 欄位資料再加 1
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
            # report_info['params_date_position'] 為 Config 資料夾裡 rp_params.xlsx 的 Position 欄位資料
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
        # print("rp_date_row", rp_date_row)
        # print("row_Address", row_Address)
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
            else:
                title_list[i] = date_list[i] - row_Address
                log_message = f"Date position < title position: {file_name}"
                utils.write_log(log_path, log_message)

        spaces = ' ' * num_space
        title_spaces = ' ' * (num_space - 1)

        # # 換頁符號前空ROW刪除
        # for i in range(len(title_list)):
        #     for j in range(math.floor(title_list[i]-1), 0, -1):
        #         if data_dict[j] == '\n' in data_dict[j]:
        #             del data_dict[j]
        #         else:
        #             break  #有資料就留

        # # 刪除頁尾空ROW
        # for i in reversed(range(total_lines)):
        #     if data_dict[i] == '\n':
        #         del data_dict[i]
        #     else:
        #         break

        # 最後將字典的内容寫入文件(索引值及資料夾位置)
        symbol_lst = []
        # data_dict.popitem()
        sorted_values = sorted(data_dict.keys())  # end字典
        # print(len(final_data_list))
        # print(len(sorted_values))     

        # # 偵測文件的編碼
        # detected_encoding = result.best().encoding
        # print("編碼 4 :", detected_encoding)
        try:
            with open(file_path, 'w', encoding='utf-8', errors='ignore') as file:
                for index, value in enumerate(final_data_list):
                    finalValue = data_dict[value] 
                    if value in title_list:
                        file.write('1' + title_spaces + str(finalValue))
                        symbol_lst.append(index)
                        # print(symbol_lst)
                    else:
                        file.write(spaces + str(finalValue))
        except Exception as e:
            print(f"An error occurred: {e}")
        symbol = '1'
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
            return error_flag
        else:
            with open(file_path, 'w', encoding='utf-8', errors='ignore') as file:
                file.writelines(processed_lines)
                print('write line')
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                lines = file.readlines() 
                print('read line')

                for idx, line in enumerate(lines):
                    if report_info['params_dateString'] in line:
                        print('using date position to check line len')
                        date_position = line.find(report_info['params_dateString'])
                        if int(report_info['params_date_position']) == int(date_position) + 1:
                            log_message = f"rp date row len line is match:', {len(line)}"
                            utils.write_log(log_path, log_message)
                            break
                        else:
                            log_message = f"rp date row len line does not match:', 'len date_position:', {date_position,'len params_date_position:', len(report_info['params_date_position'])}"
                            utils.write_log(log_path, log_message)
                            error_flag = True
                            return error_flag

    except Exception as e:
        log_message = "An error occurred: " + str(e)
        utils.write_log(log_path, log_message)
        error_flag = True
    return error_flag