import io
import os, shutil
import datetime
from botpkg import utils, file_cat
import file_identify
import re
import pandas as pd
import math
import unicodedata
from collections import Counter
from timing_utils import log_time, reset_timer

# from charset_normalizer import from_path

#亂碼黑名單字元
blacklist = ['悢遉砭?', '?']
#英文報表名單字串
englishlist = ['INTERCHANGE FOR Union Bank of Taiwan', 'SG CARDLINK']

# "Host", Report name start with "ABL", year="0,125,4", "尚未收過此報表"
# "Host", Report name start with "ABL", year="0,150,4"
part_of_rp = ['ABL']

def process_module(file_path, report_info, log_path, temp, temp_file_path): 
    error_flag = False
    is_exceed_66_error = False
    # Use Log in function
    # log_message = f"Report name validation succeed for file: {file_name}"
    # write_log(log_path + '/test.txt', log_message)

    # 開始子流程處理
    data_dict = {}
    title_list = []
    date_list = []
    file_name = report_info['file_name']
    title_module_list = []
    situation = 1 # 1 代表第一個 XXX科上面 ; 2 代表標題下的正常行 ; 3 代表 situation 2 的空白區域 ; 4 代表第二個 XXX科下面。預設先給 1
    count_situation2_whitespace = 0 # 計算 situation 2 的空白行
    count_situation2_title_start_to_end = 0 # 計算 situation 2 的表頭開始到結束
    count_situation3_whitespace = 0 # 計算 situation 3 的空白行
    count_situation4_whitespace = 0 # 計算 situation 4 的空白行
    meet_unknow_department = False
    meet_title_module_head_or_tail_line = False
    is_english_report = False # 這裡指的是表頭是 INTERCHANGE FOR Union Bank of Taiwan 開始的
    temp_data_list = [] # 暫存第 1個 XXX科上面的行數及第 2個 XXX科下面的行數 Index
    temp_date_reportName_line = 0 # 計算加了多少行 
    final_data_list = [] # 最後所有報表行數的 Index

    normalized_report_info_params_dateString = unicodedata.normalize("NFKC", report_info['params_dateString'])
    normalized_report_info_params_title_module_headString = unicodedata.normalize("NFKC", report_info['params_title_module_head'])
    normalized_report_info_params_title_module_tailString = unicodedata.normalize("NFKC", report_info['params_title_module_tail'])

    use_regex_end = is_regex_pattern(normalized_report_info_params_title_module_tailString)
    print("參數檔表頭尾有用正則 : ", use_regex_end)


    backup_file(file_path, temp_file_path, log_path)
    try:
        # STEP_1 讀取文件的每一行並儲存到字典中
        # print(report_info)

        # # 偵測文件的編碼
        # result = from_path(file_path)
        # detected_encoding = result.best().encoding

        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            # 計算一個 file 有幾行
            line_count = sum(1 for line in file)
            # print(line_count)
            file.seek(0)  # 因計算整個 file 的行數指標已移到最後，所以須重置指標回到開頭
            lines = file.readlines()
            # header = extract_header(lines, report_info['params_report_id'], report_info['header_rules'])
            # print("header : ", "".join(header))
            reset_timer()  # <<< 新報表開始前重設
        for index, line in enumerate(lines, start=1):
          
            if index >= line_count:
                break
            # 科處理+資料位移，整個if
            # 特殊的 line 會超過 170
            # if len(line) > 170:
            
            # 計算一整個 row 的空白字元及換行符號
            counter = Counter(line)
            whitespace = counter.get(' ', 0)
            changeLineChar = counter.get('\n', 0)
            # print('line : ', line)
            # print('whitespace : ', whitespace)
            # print('changeLineChar : ', changeLineChar)
            if situation == 1:
               
                contains_blacklist_char(line, blacklist)

                # r 代表 raw string literal，讓 \ 不會被 Python 解釋為跳脫字元
                pattern = r"[^\s\x0c].*"    
                if "科\n" in line:
                    if len(line.strip()) > 8 and whitespace < 550:
                        # line = re.sub(r"[^\s]*科\s*$", "", line).strip()
                        line = re.sub(r"[^\S\r\n\u3000]*[\w\u4e00-\u9fff\u3000]+科[^\S\r\n\u3000]*$", "", line).strip()
                        line = line.lstrip() + '\n'
                        temp_data_list.append(index + temp_date_reportName_line)
                        data_dict[index + temp_date_reportName_line] = line
                        # Python unicodedata 模組提供的 Unicode 正規化函式
                        # NFKC 的作用: 1. 將字元分解成最基本的 Unicode 組成部分，再進行重新組合。2. 進行「相容性轉換」，將具有相同語意的字元合併成標準字元
                        # NFKC 的優點: 1. 統一字元表示方式，避免同樣的內容因為不同的字元編碼形式而無法匹配。2. 提高搜尋與比較的準確性，例如 "①" 和 "1" 會被轉換為相同的 "1"。3. 減少不必要的字元變體，例如全形和半形轉換
                        normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 2
                        # print("temp_data_list 1", temp_data_list)
                        # print('遇到第 1個 XXXXX科 : ', line)
                        continue           
                    else:    
                        # line = '\n'
                        # final_data_list.append(index + temp_date_reportName_line)
                        # data_dict[index + temp_date_reportName_line] = line
                        # normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 2
                        # print('遇到第 1個 XXXXX科，但只有 XXXXX科 : ', line)
                        continue
                elif contains_blacklist_char(line, blacklist):
                    if len(line.strip()) > 8 and whitespace < 550:
                        line = replace_blacklist_custom(line, blacklist, replacement='0', max_replace=1)
                        line = line.lstrip()
                        data_dict[index + temp_date_reportName_line] = line
                        final_data_list.append(index + temp_date_reportName_line)
                        situation = 2
                        normalized_line = unicodedata.normalize("NFKC", line)

                        if normalized_report_info_params_title_module_headString in normalized_line:
                            meet_title_module_head_or_tail_line = True
                            title_module_list.append(line)
                            count_situation2_title_start_to_end += 1    

                        if  match_field(normalized_line, normalized_report_info_params_dateString) and report_info['params_rp_name'] in normalized_line:
                            date_list.append(index + temp_date_reportName_line)
                            title_list.append(index + temp_date_reportName_line)
                            # print('situation 2 的 date 行及 title 行為同一行 (有亂碼) : ', line)
                            continue
                        if match_field(normalized_line, normalized_report_info_params_dateString):
                            date_list.append(index + temp_date_reportName_line)
                            # print('situation 2 的 date 行 1 (有亂碼) : ', line)
                            continue
                        if report_info['params_rp_name'] in normalized_line:
                            title_list.append(index + temp_date_reportName_line)
                            if contains_english_reportlist_char(line, englishlist):
                                if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line: 
                                    is_english_report = True
                            # print('situation 2 的 title 行 1 (有亂碼) : ', line)
                            continue
                        # print('遇到第 1個字元為亂碼字元 : ', line)
                        continue           
                    else:
                        situation = 2
                        # print('遇到第 1個字元為亂碼字元，但只有亂碼那一行 : ', line)
                        continue    
                else:
                    if len(line.strip()) > 8:
                        line = re.search(pattern, line).group().replace("\ufeff", "").lstrip() + '\n'
                        temp_data_list.append(index + temp_date_reportName_line)
                        data_dict[index + temp_date_reportName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        if match_field(normalized_line, normalized_report_info_params_dateString):
                            date_list.append(index + temp_date_reportName_line)
                            if not len(temp_data_list) == 0:
                                if not len(title_module_list) == 0:
                                    for i in range(len(title_module_list)):
                                        data_dict[index + temp_date_reportName_line + i] = title_module_list[i]
                                        normalized_line = unicodedata.normalize("NFKC", title_module_list[i])
                                        if report_info['params_rp_name'] in normalized_line:
                                            title_list.append(index + temp_date_reportName_line + i)
                                        if match_field(normalized_line, normalized_report_info_params_dateString):
                                            date_list.append(index + temp_date_reportName_line + i)
                                        # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                        #     title_list.append(index + temp_date_reportName_line + i)
                                    for i in range(len(title_module_list), 0, -1):
                                        temp_data_list.insert(0, (index + temp_date_reportName_line + i - 1))
                                # print('2. final_data_list : ', final_data_list)
                                # print('1. temp_data_list : ', temp_data_list)
                                # print('temp_data_list 的長度 1 : ', len(temp_data_list))
                                final_data_list.extend(temp_data_list)
                                temp_date_reportName_line += (len(title_module_list))
                                # print('2. final_data_list : ', final_data_list)
                                # print(data_dict)
                                temp_data_list.clear() # 清空暫存的 temp_data_list
                                title_module_list.clear() # 清空暫存的 title_module_list
                            situation = 2
                            # print('沒遇到 XXXXX科，直接遇到 situation 2 的 的 date 行 : ', line)
                            continue
                        if report_info['params_rp_name'] in normalized_line:
                            title_list.append(index + temp_date_reportName_line)
                            situation = 2
                            # print('沒遇到 XXXXX科，直接遇到 situation 2 的 title 行 : ', line)
                            continue
                        # print('第 1個 XXXXX科上面的 line : ', line)
                        continue
                    else:
                        # line = '\n'
                        # final_data_list.append(index + temp_date_reportName_line)
                        # data_dict[index + temp_date_reportName_line] = line
                        # normalized_line = unicodedata.normalize("NFKC", line)
                        # print('第 1個 XXXXX科上面的空白 : ', line)
                        continue       
            if situation == 2:
                counter = Counter(line)
                # 只顯示空白字元的統計
                whitespace = counter.get(' ', 0)
                # 只顯示換行符號的統計
                changeLineChar = counter.get('\n', 0)
                has_other_chars = any(c not in (' ', '\n') for c in line)
                if changeLineChar == 1 and whitespace == 0 and '-' not in line and not has_other_chars:
                    #多數報表的 situation2 的連續空白最多為 2
                    count_situation2_whitespace_max_limit = 2
                    if 'CPDR' in file_name:
                        count_situation2_whitespace_max_limit = 4

                    if count_situation2_whitespace > count_situation2_whitespace_max_limit:
                        situation = 3
                        # data_dict[index + temp_date_reportName_line] = line
                        # final_data_list.append(index + temp_date_reportName_line)
                        # normalized_line = unicodedata.normalize("NFKC", line)
                        # print("count_situation2_whitespace 1 :", count_situation2_whitespace)
                        count_situation2_whitespace = 0
                        # print('situation 2 的連續空白行的第 ', count_situation2_whitespace_max_limit + 2,  '行 : ', line)
                        continue
                    else:
                        if meet_title_module_head_or_tail_line:
                            data_dict[index + temp_date_reportName_line] = line
                            normalized_line = unicodedata.normalize("NFKC", line)
                            title_module_list.append(line)
                            final_data_list.append(index + temp_date_reportName_line)
                            count_situation2_title_start_to_end += 1
                            # print('situation 2 title head 到 title tail 之間的空白行 : ', line)
                            continue
                        # data_dict[index + temp_date_reportName_line] = line
                        # final_data_list.append(index + temp_date_reportName_line)
                        # normalized_line = unicodedata.normalize("NFKC", line)
                        count_situation2_whitespace += 1
                        # print("count_situation2_whitespace 2 :", count_situation2_whitespace)
                        # print('situation 2 的空白行 : ', line)
                        continue
                else:
                    if meet_title_module_head_or_tail_line:
                        data_dict[index + temp_date_reportName_line] = line
                        final_data_list.append(index + temp_date_reportName_line)    
                        normalized_line = unicodedata.normalize("NFKC", line)
                        title_module_list.append(line)
                        count_situation2_title_start_to_end += 1

                        normalized_report_info_params_title_module_tailString = normalized_report_info_params_title_module_tailString.strip()
                        normalized_line = normalized_line.strip()
                        # print(f"Expected Unicode: {[ord(c) for c in normalized_report_info_params_title_module_tailString]}")
                        # print(f"Actual Unicode: {[ord(c) for c in normalized_line]}")
                        # print(f"Expected: {repr(normalized_report_info_params_title_module_tailString)}")
                        # print(f"Actual  : {repr(normalized_line)}")
                        # print(normalized_report_info_params_title_module_tailString in normalized_line)

                        
                        
                        regex_end_line = re.search(normalized_report_info_params_title_module_tailString, line)
                        # print(regex_end_line)
                        if regex_end_line or normalized_report_info_params_title_module_tailString in normalized_line:
                            meet_title_module_head_or_tail_line = False
                        else:
                            # print("count_situation2_title_start_to_end : ", count_situation2_title_start_to_end)
                            # print("report_info['params_title_row_max'] : ", report_info['params_title_row_max'])
                            # print(count_situation2_title_start_to_end > report_info['params_title_row_max'])
                            if count_situation2_title_start_to_end > report_info['params_title_row_max'] and meet_title_module_head_or_tail_line:
                                count_situation2_title_start_to_end = 0
                                log_message = (
                                        f"Expected Unicode: {[ord(c) for c in normalized_report_info_params_title_module_tailString]}\n"
                                        f"Actual Unicode: {[ord(c) for c in normalized_line]}\n"
                                        f"Expected : {repr(normalized_report_info_params_title_module_tailString)}\n"
                                        f"Actual : {repr(normalized_line)}\n"
                                        f"參數檔的 Title module tail 欄位與實際讀取到的句子不同\n"
                                    )
                                utils.write_log(log_path, log_message)    
                                temp = temp + "找不到 title 表頭結尾/"
                                file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
                                error_flag = True
                                return error_flag, is_exceed_66_error
                        # print('meet_title_module_head_or_tail_line : ', meet_title_module_head_or_tail_line)
                        # print('到底有沒有清空 temp_data_list : ', temp_data_list)
                        # print("到底有沒有多存 title_list 1 : ", title_list)
                        if match_field(normalized_line, normalized_report_info_params_dateString):
                            date_list.append(index + temp_date_reportName_line)
                            # print('situation 2 的 date 行 2 : ', line)
                            continue
                        if report_info['params_rp_name'] in normalized_line:
                            title_list.append(index + temp_date_reportName_line)
                            # print('situation 2 的 title 行 2 : ', line)
                            continue
                        # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                        #     title_list.append(index + temp_date_reportName_line)
                        #     is_english_report = True
                        #     print('situation 2 的 title 行 1 (英文報表) : ', line)
                        #     continue
                        # print('situation 2 title head 到 title tail 之間的正常行 : ', line)
                        # print("到底有沒有多存 title_list 2 : ", title_list)
                        continue    
                    count_situation2_whitespace = 0
                    count_situation2_title_start_to_end = 0   
                    data_dict[index + temp_date_reportName_line] = line
                    final_data_list.append(index + temp_date_reportName_line)
                    normalized_line = unicodedata.normalize("NFKC", line)
                    
                    # print(f"Expected Unicode: {[ord(c) for c in report_info['params_title_module_head']]}")
                    # print(f"Actual Unicode: {[ord(c) for c in normalized_line]}")

                    if normalized_report_info_params_title_module_headString in normalized_line:
                        meet_title_module_head_or_tail_line = True
                        title_module_list.append(line)

                    if normalized_report_info_params_title_module_tailString in normalized_line:
                        meet_title_module_head_or_tail_line = False

                    if match_field(normalized_line, normalized_report_info_params_dateString) and report_info['params_rp_name'] in normalized_line:
                        date_list.append(index + temp_date_reportName_line)
                        title_list.append(index + temp_date_reportName_line)
                        # print('situation 2 的 date 行及 title 行為同一行 : ', line)
                        continue    

                    if match_field(normalized_line, normalized_report_info_params_dateString):
                        date_list.append(index + temp_date_reportName_line)
                        # print('situation 2 的 date 行 3 : ', line)
                        continue    
                    # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                    #     title_module_list.append(line)
                    #     title_list.append(index + temp_date_reportName_line)
                    #     is_english_report = True
                    #     print('situation 2 的 title 行 2 (英文報表) : ', line)
                    #     continue
                    # report_info['params_dateString'] 為 Config 資料夾裡 rp_params.xlsx 的 Date 欄位資料     
                    if report_info['params_rp_name'] in normalized_line:
                        title_list.append(index + temp_date_reportName_line)
                        count_situation2_title_start_to_end += 1
                        if contains_english_reportlist_char(line, englishlist):
                            if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                is_english_report = True
                        # print('situation 2 的 title 行 3 : ', line)    
                        continue
                    # print("count_situation2_whitespace 3 :", count_situation2_whitespace)
                    # print('situation 2 的正常行 : ', line)  
                    continue           
            if situation == 3:
                # print('title_module_list1 :', title_module_list)
                counter = Counter(line)
                # 檢查 line 是否為非空白字元及換行符號 (簡單來說就是有資料)
                has_other_chars = any(c not in (' ', '\n') for c in line)
                if has_other_chars:
                    if "科\n" in line:
                        line = '\n'
                        final_data_list.append(index + temp_date_reportName_line)
                        data_dict[index + temp_date_reportName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        meet_unknow_department = True
                        # print("temp_data_list 2", temp_data_list)
                        # print('遇到 XXXXX科，但不知道是第 1個 or 第 2個 : ', line)
                        continue
                    elif meet_unknow_department:
                        normalized_line = unicodedata.normalize("NFKC", line)
                        # print('到底是甚麼東西 : ', normalized_line)
                        # print('有 INTERCHANGE FOR Union Bank of Taiwan : ' ,'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line)
                        # print('有報表名稱 :  ' , report_info['params_rp_name'] in normalized_line)
                        # print('有日期 :  ' , match_field(normalized_line, normalized_report_info_params_dateString))
                        # print(f"Expected Unicode: {[ord(c) for c in normalized_report_info_params_dateString]}")
                        # print(f"Actual Unicode: {[ord(c) for c in normalized_line]}")
                        # 遇到的是第 1個 XXXXX科，需先將之前存於 temp_data_list 的資料插入 final_data_list，並在插入前新增日期及報表名稱之間的所有行數
                        if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line or report_info['params_rp_name'] in normalized_line or match_field(normalized_line, normalized_report_info_params_dateString):
                            situation = 2
                            # print("到底有沒有多存 title_list 3 : ", title_list)
                            # print('temp_data_list', temp_data_list)
                            if not len(temp_data_list) == 0:
                                if not len(title_module_list) == 0:
                                    for i in range(len(title_module_list)):
                                        data_dict[index + temp_date_reportName_line + i] = title_module_list[i]
                                        normalized_line = unicodedata.normalize("NFKC", title_module_list[i])
                                        if report_info['params_rp_name'] in normalized_line:
                                            title_list.append(index + temp_date_reportName_line + i)
                                        if match_field(normalized_line, normalized_report_info_params_dateString):
                                            date_list.append(index + temp_date_reportName_line + i)
                                        # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                        #     title_list.append(index + temp_date_reportName_line + i)
                                    for i in range(len(title_module_list), 0, -1):
                                        temp_data_list.insert(0, (index + temp_date_reportName_line + i - 1))
                                # print('4. final_data_list : ', final_data_list)
                                # print('3. temp_data_list : ', temp_data_list)
                                # print('temp_data_list 的長度 1 : ', len(temp_data_list))
                                final_data_list.extend(temp_data_list)
                                temp_date_reportName_line += (len(title_module_list))
                                # print('4. final_data_list : ', final_data_list)
                                # print(data_dict)
                                temp_data_list.clear() # 清空暫存的 temp_data_list
                                title_module_list.clear() # 清空暫存的 title_module_list
                            data_dict[index + temp_date_reportName_line] = line
                            final_data_list.append(index + temp_date_reportName_line)
                            # 將 normalized_line 重新以當前的 line 賦值
                            normalized_line = unicodedata.normalize("NFKC", line)
                            if normalized_report_info_params_title_module_headString in normalized_line:
                                meet_title_module_head_or_tail_line = True
                                title_module_list.append(line)
                                count_situation2_title_start_to_end += 1
                            if report_info['params_rp_name'] in normalized_line:
                                title_list.append(index + temp_date_reportName_line)
                            if match_field(normalized_line, normalized_report_info_params_dateString):
                                date_list.append(index + temp_date_reportName_line)
                            # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                            #     title_list.append(index + temp_date_reportName_line)
                            #     is_english_report = True
                            meet_unknow_department = False
                            count_situation2_whitespace = 0
                            temp_data_list.clear() # 清空暫存的 temp_data_list
                            title_module_list.clear() # 清空暫存的 title_module_list
                            # print('不知名 XXXXX科是第 1個且 XXXXX科上面沒有 line : ', line)
                            # print("到底有沒有多存 title_list 4 : ", title_list)
                            continue
                        else:
                            # 遇到的是第 2個 XXXXX科，繼續存入 temp_data_list 的資料
                            situation = 4
                            data_dict[index + temp_date_reportName_line] = line
                            temp_data_list.append(index + temp_date_reportName_line)
                            meet_unknow_department = False
                            # print('不知名 XXXXX科是第 2個，且下一行 : ', line)
                            continue    
                    else:
                        # temp_data_list 的長度如為 0，代表是遇到完美頁次，只有 XXXXX科
                        if not len(temp_data_list) == 0:
                            if not len(title_module_list) == 0:
                                    for i in range(len(title_module_list)):
                                        data_dict[index + temp_date_reportName_line + i] = title_module_list[i]
                                        normalized_line = unicodedata.normalize("NFKC", title_module_list[i])
                                        if report_info['params_rp_name'] in normalized_line:
                                            title_list.append(index + temp_date_reportName_line + i)
                                        if match_field(normalized_line, normalized_report_info_params_dateString):
                                            date_list.append(index + temp_date_reportName_line + i)
                                        # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                        #     title_list.append(index + temp_date_reportName_line + i)
                                    for i in range(len(title_module_list), 0, -1):
                                        temp_data_list.insert(0, (index + temp_date_reportName_line + i - 1))
                            # print('6. final_data_list : ', final_data_list)
                            # print('5. temp_data_list : ', temp_data_list)
                            # print('temp_data_list 的長度 2 : ', len(temp_data_list))
                            final_data_list.extend(temp_data_list)
                            # print('6. final_data_list : ', final_data_list)
                            # print(data_dict)
                            temp_date_reportName_line += (len(title_module_list))
                            temp_data_list.clear() # 清空暫存的 temp_data_list
                            title_module_list.clear() # 清空暫存的 title_module_list
                        match = re.search(pattern, line)
                        if match:
                            line = match.group().replace("\ufeff", "").lstrip() + '\n'
                        else:
                            line = ''
                        if contains_blacklist_char(line, blacklist):
                            line = replace_blacklist_custom(line, blacklist, replacement='0', max_replace=1)
                            line = line.lstrip()
                            data_dict[index + temp_date_reportName_line] = line
                            final_data_list.append(index + temp_date_reportName_line)
                            situation = 2
                            normalized_line = unicodedata.normalize("NFKC", line)

                            if normalized_report_info_params_title_module_headString in normalized_line:
                                meet_title_module_head_or_tail_line = True
                                count_situation2_title_start_to_end += 1
                                title_module_list.append(line)    

                            if match_field(normalized_line, normalized_report_info_params_dateString) and report_info['params_rp_name'] in normalized_line:
                                date_list.append(index + temp_date_reportName_line)
                                title_list.append(index + temp_date_reportName_line)
                                # print('situation 2 的 date 行及 title 行為同一行 (有亂碼) : ', line)
                                continue
                            if match_field(normalized_line, normalized_report_info_params_dateString):
                                date_list.append(index + temp_date_reportName_line)
                                # print('situation 2 的 date 行 4 (有亂碼) : ', line)
                                continue
                            if report_info['params_rp_name'] in normalized_line:
                                title_list.append(index + temp_date_reportName_line)
                                if contains_english_reportlist_char(line, englishlist):
                                    if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                        is_english_report = True
                                # print('situation 2 的 title 行 4 (有亂碼) : ', line)
                                continue

                        temp_data_list.append(index + temp_date_reportName_line)
                        data_dict[index + temp_date_reportName_line] = line
                        normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 1
                        title_module_list.clear() # 清空暫存的 title_module_list
                        # print('沒遇到第 2個 XXXXX科，直接遇到第 1個 XXXXX科上面的 line : ', line)
                        continue
                elif count_situation3_whitespace > 10:
                        count_situation3_whitespace = 0
                        # temp_data_list 的長度如為 0，代表是遇到完美頁次
                        if not len(temp_data_list) == 0:
                            if not len(title_module_list) == 0:
                                    for i in range(len(title_module_list)):
                                        data_dict[index + temp_date_reportName_line + i] = title_module_list[i]
                                        normalized_line = unicodedata.normalize("NFKC", title_module_list[i])
                                        if report_info['params_rp_name'] in normalized_line:
                                            title_list.append(index + temp_date_reportName_line + i)
                                        if match_field(normalized_line, normalized_report_info_params_dateString):
                                            date_list.append(index + temp_date_reportName_line + i)
                                        # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                        #     title_list.append(index + temp_date_reportName_line + i)
                                    for i in range(len(title_module_list), 0, -1):
                                        temp_data_list.insert(0, (index + temp_date_reportName_line + i - 1))
                            # print('8. final_data_list : ', final_data_list)
                            # print('7. temp_data_list : ', temp_data_list)
                            # print('temp_data_list 的長度 4 : ', len(temp_data_list))
                            final_data_list.extend(temp_data_list)
                            # print('8. final_data_list : ', final_data_list)
                            # print(data_dict)
                            temp_date_reportName_line += (len(title_module_list))
                            temp_data_list.clear() # 清空暫存的 temp_data_list
                            title_module_list.clear() # 清空暫存的 title_module_list        
                        # line = re.search(pattern, line).group().replace("\ufeff", "").lstrip() + '\n'
                        # temp_data_list.append(index + temp_date_reportName_line)
                        # data_dict[index + temp_date_reportName_line] = line
                        # normalized_line = unicodedata.normalize("NFKC", line)
                        situation = 1
                        title_module_list.clear() # 清空暫存的 title_module_list
                        meet_unknow_department = False
                        # print('沒遇到第 2個 XXXXX科但下面都是空白，直接遇到第 1個 XXXXX科上面的 line : ', line)
                        continue
                else:    
                    # data_dict[index + temp_date_reportName_line] = line
                    # final_data_list.append(index + temp_date_reportName_line)
                    # normalized_line = unicodedata.normalize("NFKC", line)
                    count_situation3_whitespace += 1   
                    # print('situation 3 的空白行 : ', line)
                    continue  
            if situation == 4:
                # print('title_module_list2 :', title_module_list)
                if count_situation4_whitespace > 3:
                    if not len(temp_data_list) == 0:
                        if not len(title_module_list) == 0:
                            for i in range(len(title_module_list)):
                                data_dict[index + temp_date_reportName_line + i] = title_module_list[i]
                                normalized_line = unicodedata.normalize("NFKC", title_module_list[i])
                                if report_info['params_rp_name'] in normalized_line:
                                    title_list.append(index + temp_date_reportName_line + i)
                                if match_field(normalized_line, normalized_report_info_params_dateString):
                                    date_list.append(index + temp_date_reportName_line + i)
                                # if 'INTERCHANGE FOR Union Bank of Taiwan' in normalized_line:
                                #     title_list.append(index + temp_date_reportName_line + i)
                            for i in range(len(title_module_list), 0, -1):
                                temp_data_list.insert(0, (index + temp_date_reportName_line + i - 1))
                        # print('10. final_data_list : ', final_data_list)
                        # print('9. temp_data_list : ', temp_data_list)
                        # print('temp_data_list 的長度 3 : ', len(temp_data_list))
                        final_data_list.extend(temp_data_list)
                        # print('10. final_data_list : ', final_data_list)
                        temp_date_reportName_line += (len(title_module_list))
                        temp_data_list.clear() # 清空暫存的 temp_data_list
                        title_module_list.clear() # 清空暫存的 title_module_list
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
                    # data_dict[index + temp_date_reportName_line] = line
                    # temp_data_list.append(index + temp_date_reportName_line)
                    # normalized_line = unicodedata.normalize("NFKC", line)
                    # print('situation 4 的空白行 : ', line)
                    continue
                else:
                    count_situation4_whitespace = 0
                    data_dict[index + temp_date_reportName_line] = line
                    # print([ord(char) for char in line[:10]])  # 檢查前 10 個字元
                    normalized_line = unicodedata.normalize("NFKC", line)
                    temp_data_list.append(index + temp_date_reportName_line)
                    print('第 2個 XXXXX科下面的 line : ', line)       
        total_lines = len(data_dict)  # 刪除頁尾空白使用
        # print('total_lines : ', total_lines)
        # print('final_data_list : ', final_data_list)
        # print(data_dict)
        print("是表頭為 INTERCHANGE FOR Union Bank of Taiwan 開始的英文報表 : ", is_english_report)
        log_time("situation 全部結束")  # <<< 紀錄時間
        if is_english_report:
            matcheTitle = re.search(r'\*{3}\s*(.*?)\s*\*{3}', data_dict[final_data_list[1]].strip()).group(1)
            report_info['file_title'] = matcheTitle
            print("matcheTitle : ", matcheTitle)
            print("報表 title : ", matcheTitle)
        else:    
            matcheTitle = re.findall(r'\s{4,}(.+?)\s{4,}', data_dict[final_data_list[1]])
            report_info['file_title'] = matcheTitle[0]
            print("matcheTitle : ", matcheTitle)
            print("報表 title : ", matcheTitle[0])    

        if len(final_data_list) == 0:
            print("格式錯誤")
            log_message = f"Not correct character in file: {file_name}"
            utils.write_log(log_path, log_message)
            temp = temp + "報表可能有亂碼/"
            file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
            error_flag = True
            return error_flag, is_exceed_66_error
        # STEP_3 列數調整title_list變成換頁符號位置
        rp_date_row = report_info['rp_date_row']
        row_Address = int(report_info['params_different'])
        # print("rp_date_row", rp_date_row)
        # print("row_Address", row_Address)
        # print('date_list : ', date_list)
        # print('title_list', title_list)
        # print('date_list : ', len(date_list))
        # print('title_list : ', len(title_list))
        if len(date_list) - len(title_list) != 0:
            log_message = (
                f"Lengths of date_list : {len(date_list)}\n"
                f"Lengths of title_list : {len(title_list)}\n"
                f"date_list 與 title_list 長度不一致!\n"
            )
            utils.write_log(log_path, log_message)
            temp = temp + "date_list 與 title_list 長度不一致/"
            file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
            error_flag = True
            return error_flag, is_exceed_66_error
        # print('date_list[534] : ', date_list[535])
        # print('title_list[534] : ', title_list[535])
        # print('data_dict[43373] : ', data_dict[43373])
        # print('data_dict[43372] : ', data_dict[43372])

        # for i in range(len(title_list)):
        #     if date_list[i] - title_list[i] != 1:
        #         print('date_list[i] - title_list[i] 不為 1 : ', i)
        
        # # 0列邏輯
        # if row_Address == 0:
        # title_list = date_list  # 換頁的title
        # row_Address 非 0
        for i in range(len(date_list)):
            check = date_list[i] - title_list[i]  # 6-3
            # print("i1 : ", i)
            # print(date_list[i])
            # print(title_list[i])
            # 標題在日期上面(可能要刪中間空行)不讓標題消失
            if date_list[i] > title_list[i]:
                num_row = -1  # 計算刪除的列個數
                for j in range(date_list[i], title_list[i], -1):
                    # print("i1 : ", i)
                    if data_dict[j]:
                        if data_dict[j] == '\n':
                            num_row += 1
                            # del data_dict[j]
                    else:
                        log_message = f"data_dict 沒有 key 為 {j} 的 value"
                        utils.write_log(log_path, log_message)
                        temp = temp + "表頭中有 data_dict 無法對應的行數/"
                        file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
                        error_flag = True
                        return error_flag, is_exceed_66_error  
                # 2
                # print("i2 : ", i)    
                if num_row >= check - row_Address:
                    title_list[i] = date_list[i] - row_Address - num_row
                    log_message = f"Date position > title position: {file_name}"
                    utils.write_log(log_path, log_message)
                else:
                    print("格式錯誤")
                    log_message = f"檔案名稱 : {file_name} 的第 {i}組的 date_list/title_list，num_row : {num_row}，check : {check}，row_Address : {row_Address}，不符合 num_row >= check - row_Address"
                    utils.write_log(log_path, log_message)
                    temp = temp + "報表內容異常/"
                    file_identify.close_and_move_file(file_path, temp, log_path)  # 關閉檔案並移動到temp資料夾
                    error_flag = True
                    return error_flag, is_exceed_66_error
            else:
                # row_Address 為 0
                title_list[i] = date_list[i] - row_Address
                log_message = f"Date position < title position: {file_name}"
                utils.write_log(log_path, log_message)
        log_time("調整位置結束")  # <<< 紀錄時間        
        num_space = 0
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
        # 將 title_list 轉成 set，速度比較快
        title_set = set(title_list)
        # data_dict.popitem()
        # print(len(final_data_list))     

        # # 偵測文件的編碼
        # detected_encoding = result.best().encoding
        # print("編碼 4 :", detected_encoding)
        # print('data_dict : ', data_dict)
        try:
            with open(file_path, 'w', encoding='utf-8', errors='ignore') as file:
                for index, value in enumerate(final_data_list):
                    finalValue = data_dict[value]
                    # print("value : ", value)
                    # print("title_list : ", title_list)
                    if value in title_set:
                        file.write('1' + title_spaces + str(finalValue))
                        symbol_lst.append(index)
                        # print(symbol_lst)
                    else:
                        file.write(' ' + str(finalValue))
        except Exception as e:
            print(f"An error occurred: {e}")
        symbol = '1'
        log_time("表頭加 1 結束")  # <<< 紀錄時間
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            lines = file.readlines()
            error_occurred, processed_lines = file_cat.check_page_distance(file_path, lines, log_path, symbol, max_lines=66)
        log_time("檢查 66行結束") 

        # print(processed_lines[:10])
        if error_occurred:
            file.close()
            error_message = "Error: Page distance exceeds 66 lines. File moved from input to temp."
            print(error_message)
            utils.write_log(log_path, error_message)
            error_flag = True
            is_exceed_66_error = True
            return error_flag, is_exceed_66_error
        else:
            with open(file_path, 'w', encoding='utf-8', errors='ignore') as file:
                file.writelines(processed_lines)
                print('write line')
            log_time("寫入檔案結束")

    except Exception as e:
        log_message = "An error occurred: " + str(e)
        utils.write_log(log_path, log_message)
        error_flag = True
    return error_flag, is_exceed_66_error


def replace_blacklist_custom(text, blacklist, replacement='0', max_replace=1):
    pattern = '[' + re.escape(''.join(blacklist)) + ']+'
    return re.sub(pattern, replacement, text, count = max_replace)

def contains_blacklist_char(text, blacklist):
    return any(item in text for item in blacklist)

def contains_english_reportlist_char(text, englishlist):
    return any(item in text for item in englishlist)

def is_regex_pattern(s):
    # 判斷字串中是否含有正則常見符號
    regex_chars = set(".^$*+?{}[]|()\\")
    return any(ch in regex_chars for ch in s)

def match_field(line, key):
    # pattern: 前面如果是中文或英文就不匹配，前導空白允許
    pattern = rf'(?<![\u4e00-\u9fffA-Za-z])\s*{re.escape(key)}'

    return re.search(pattern, line) is not None

def backup_file(file_path, temp_path, log_path):
    try:
        # 檢查檔案是否存在
        if os.path.exists(file_path):
            file_name = os.path.basename(file_path)
            new_file_path = os.path.join(temp_path, file_name)

            # 如果檔案已經被開啟，則關閉檔案
            if file_path in locals() and isinstance(locals()[file_path], io.TextIOWrapper) and not locals()[file_path].closed:
                locals()[file_path].close()  # 關閉文件
                print("close file")

            # 進行覆蓋移動
            shutil.copy2(file_path, new_file_path)

            log_message = f"Close & move file: {file_name}"
            utils.write_log(log_path, log_message)
        else:
            log_message = f"File does not exist: {file_path}"
            utils.write_log(log_path, log_message)
    except Exception as e:
        log_message = f"Failed to close/move file: {file_name} - {str(e)}"
        utils.write_log(log_path, log_message)
