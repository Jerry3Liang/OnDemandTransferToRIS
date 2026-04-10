import os
import datetime
from file_identify import write_log
import re
import pandas as pd


# def create_log_path(log_template):
#     current_date = datetime.datetime.now().strftime("%Y%m%d")
#     log_path = log_template.replace("@date", current_date)
#     return log_path


# def ensure_log_path(log_template):
#     log_path = create_log_path(log_template)

#     if not os.path.exists(log_path):
#         try:
#             os.makedirs(log_path)
#             print(f"成功創建路徑：{log_path}")
#             return log_path
#         except OSError as e:
#             print(f"創建路徑失敗：{log_path}，錯誤訊息：{e}")
#     else:
#         print(f"路徑已經存在：{log_path}")
#         return log_path

#     # current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     # script_name = os.path.basename(__file__)  # 获取当前脚本的文件名
#     # log_message = f"creat folder"
#     # full_log_message = f"[{script_name}] {current_time}: {log_message}"

#     # with open(log_path, 'a') as log_file:
#     #     log_file.write(full_log_message + '\n')
#     # return log_path


# def write_log(log_path, log_message):
#     current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     script_name = os.path.basename(__file__)  # 获取当前脚本的文件名
#     full_log_message = f"[{script_name}] {current_time}: {log_message}"

#     with open(log_path, 'a') as log_file:
#         log_file.write(full_log_message + '\n')


# main_參數
def check_report_name(file_path, params_df, log_path):
    # 從檔案名稱中提取報表名稱和日期字串
    file_name = os.path.basename(file_path)
    match = re.match(r"^(.*?)_(\d{8})\.(?:txt|TXT|dat|DAT)$", file_name)
    if not match:
        # 如果比對失敗，關閉檔案並移動到 temp 資料夾
        log_message = f"Report name and date validation failed for file: {file_name}"
        write_log(log_path, log_message)
        # close_and_move_file(file_path)  # 關閉檔案並移動到 temp 資料夾
        return None

    f_name = match.group(1).split('_')[0]  # 要字串處理CPM706_1
    f_date = match.group(2)

    # 在 params_df 中比對報表名稱
    for index, row in params_df.iterrows():
        #     if row['ReportName'] == f_name:
        with open(file_path, 'r') as f:
            file_content = f.read()
            # 開啟檔案並進一步比對報表名稱
            if row['ReportName'] in file_content:
                # 開啟檔案並進一步比對日期字串
                if row['Date'] in file_content:
                    log_message = f"Date(string from params) validation succeed for file: {file_name}"
                    # write_log(log_path, log_message)
                    write_log(log_path + '/test.txt', log_message)

                    lines = file_content.split('\n')
                    line_number = []
                    position = []

                    for idx, line in enumerate(lines, start=1):
                        start = 0
                        while True:
                            pos = line.find(row['Date'], start)
                            if pos == -1:
                                break
                            line_number.append(idx)
                            position.append(pos + 1)
                            start = pos + 1

                    if line_number and position:
                        report_info = {
                            'file_path': file_path,
                            'file_name': file_name,
                            'params_df_index': index,
                            # 增加報表名稱
                            'params_rp_name': row['ReportName'],
                            'params_op_name': row['f_op_name'],
                            'params_dateString': row['Date'],
                            'params_date_position': row['Position'],
                            'params_different': row['Different'],
                            'rp_date_row': line_number,
                            'rp_position': position,
                            'rp_name': f_name,
                            'rp_date': f_date
                        }
                        return report_info
                    else:
                        # 沒找到日期字串，關閉檔案並移動到 temp 資料夾
                        log_message = f"Date(string from params) not found in file: {file_name}"
                        write_log(log_path, log_message)
                        # close_and_move_file(file_path)  # 關閉檔案並移動到 temp 資料夾
                        return None
                else:
                    # 字串比對失敗，關閉檔案並移動到 temp 資料夾
                    log_message = f"Date(string from params) validation failed for file: {file_name}"
                    write_log(log_path, log_message)
                    # close_and_move_file(file_path)  # 關閉檔案並移動到 temp 資料夾
                    return None
            else:
                print('報表名稱不存在')
# 格式處理


def process_module(file_path, report_info):

    # Use Log in function
    # log_message = f"Report name validation succeed for file: {file_name}"
    # write_log(log_path + '/test.txt', log_message)

    # 開始子流程處理
    data_dict = {}
    title_list = []
    file_name = report_info['file_name']

    # STEP_1 读取文件的每一行并存储到字典中
    with open(file_path, 'r', encoding='big5', errors='ignore') as file:
        lines = file.readlines()

    for index, line in enumerate(lines, start=1):
        data_dict[index] = line
        if report_info['params_rp_name'] in line:
            title_list.append(index)
    total_lines = len(data_dict)  # 刪除頁尾空白使用

    # STEP_2 先看塞多少空格
    # data_dict[date_list[0]]  # 目標日期字串位置
    rp_position = report_info['rp_position'][0]
    if rp_position == report_info['params_date_position']:
        print("不用塞空格")
    else:
        print("需要空格處理")
        if rp_position < report_info['params_date_position']:
            num_space = int(report_info['params_date_position'] - rp_position)
            # 空格數量寫定
            spaces = '\u0020' * num_space
            title_spaces = '\u0020' * (num_space-1)
        else:
            print("格式錯誤")
            log_message = f"Date(string from params) not found in file: {file_name}"
            write_log(log_path + '/test.txt', log_message)
            # close_and_move_file(file_path)  # 關閉檔案並移動到 temp 資料夾
            return None

    # STEP_3 列數調整title_list變成換頁符號位置
    date_list = report_info['rp_date_row']
    row_Address = report_info['params_different']
    # # 0列邏輯
    # if row_Address == 0:
    #     title_list = date_list  # 換頁的title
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
            if num_row > check - row_Address:
                title_list[i] = date_list[i] - row_Address - num_row
            else:
                print("格式錯誤")
                log_message = f"Date(string from params) not found in file: {file_name}"
                write_log(log_path + '/test.txt', log_message)
                # close_and_move_file(file_path)  # 關閉檔案並移動到 temp 資料夾
                return None
        else:
            title_list[i] = date_list[i]-row_Address

    # STEP_4 刪除頁尾空ROW 及 換頁符號前空列
    for i in range(len(title_list)):
        if data_dict[title_list[i]] == '\n':  # 換頁行是空行，往上刪除資料
            for j in range(title_list[i]-1, -1, -1):
                if data_dict[j] == '\n' or '科' in data_dict[j]:
                    del data_dict[j]
                else:
                    break  # 有資料就留
        else:  # 換頁行非空行
            data_dict[title_list[i]] = data_dict[title_list[i]].replace(' ', '')  # 處理空格
            for j in range(title_list[i]-1, -1, -1):
                if j == 0:
                    break
                if j == title_list[i]-1 and (data_dict[j] == '\n' or '科' in data_dict[j]):
                    data_dict[j] = '\n'
                elif data_dict[j] == '\n' or '科' in data_dict[j]:
                    del data_dict[j]
                else:
                    break  # 有資料就留

    for i in reversed(range(total_lines-1)):
        if data_dict[i] == '\n':
            del data_dict[i]
        else:
            break

    # 最後将字典的内容写入文件(索引值及資料夾位置)
    with open(f"{log_path}/{report_info['params_op_name']}.dat", 'w') as file:
        for index, value in data_dict.items():
            if index in title_list:
                file.write('1' + title_spaces + value)
            else:
                file.write(spaces + value)



# 示例用法
if __name__ == '__main__':
    # 測試資料
    # file_path = 'C:/Users/audrey_chang/Desktop/聯邦/開發腳本/RIS轉換/Bot/CPM706_1_20180531.TXT'  # 讀資料夾
    file_path = 'C:/Users/audrey_chang/Desktop/聯邦/開發腳本/RIS轉換/Bot/CXRU061_1_20210531.TXT'
    # Call
    # log_template = "D:/AA/聯邦網通/AA/Input/Ondemanded_RIS_@date.log"
    log_template = "C:/Users/audrey_chang/Desktop/聯邦/開發腳本/RIS轉換/Bot/Ondemanded_RIS_@date"
    log_path = ensure_log_path(log_template)
    # 參數檔
    params_df = pd.read_excel('報表參數檔.xlsx', header=0)  # 吃header
    # 設定DF中的COLUMN_NAME
    params_df.columns = ['ReportID', 'ReportName',
                         'f_op_name', 'Date', 'Position', 'Different']
    report_info = check_report_name(file_path, params_df, log_path)
    # 非0模組
    process_module(file_path, report_info)
