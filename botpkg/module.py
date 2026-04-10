
import re
import pandas as pd


def process_file(file_path, df):

    # 日期處理&主要變數
    pattern = r"_(.*?)\.(?:txt|TXT)"
    file_date = re.search(pattern, file_path).group(1)[:8]

    data_dict = {}
    date_list = []
    title_list = []
    report_name = file_path.split("_")[0]

    # 因為report_id對report_name是一對多，所以要用Series確定是哪一個，如果都沒有就用第一個index
    num_reports = len(df.loc[report_name, '報表名稱'])
    if num_reports == 1:
        report_address = 0
    else:
        for index, report_title in enumerate(df.loc[report_name, '報表名稱']):
            with open('file.txt', 'r') as file:
                for line in file:
                    if re.search(report_title, line):
                        report_address = index
                        break

    pattern_DATE = df.loc[report_name, '日期字串'].iloc[report_address]
    pattern_TITLE = df.loc[report_name, '報表名稱'].iloc[report_address]
    row_Address = df.loc[report_name, '差異列數'].iloc[report_address]
    # 用bytes輔助
    column_Address = df.loc[report_name, '日期位置'].iloc[report_address]
    # 考慮增加索引名稱

    # STEP_1 读取文件的每一行并存储到字典中
    with open(file_path, 'r', encoding='big5', errors='ignore') as file:
        lines = file.readlines()

    for index, line in enumerate(lines):
        data_dict[index] = line
        if re.search(pattern_DATE, line):
            #print(f"FIND成功 , 位置在{index}")
            date_list.append(index)
        if re.search(pattern_TITLE, line):
            #print(f"FIND成功 , 位置在{index}")
            title_list.append(index)
    total_lines = len(data_dict)  # 刪除頁尾空白

    # STEP_2 先看塞多少空格
    # data_dict[date_list[0]]  # 目標日期字串位置
    date_address = data_dict[date_list[0]].find(pattern_DATE)
    if date_address == column_Address:
        print("不用塞空格")
    else:
        print("需要空格處理")
        if date_address < column_Address:
            num_space = column_Address - date_address
            # 空格數量寫定
            spaces = '\u0020' * num_space
            title_spaces = '\u0020' * (num_space-1)
        else:
            print("格式錯誤")

    # STEP_3 列數調整
    for i in range(len(date_list)):
        if date_list[i]-title_list[i] == row_Address:  # 列數的變數
            continue
        elif date_list[i] - title_list[i] < row_Address:  # 補列
            num_row = row_Address - (date_list[i] - title_list[i])
            title_list[i] = title_list[i]-num_row
            # print(f"往前調整{num_row}列變成換頁符號")
        elif date_list[i] - title_list[i] > row_Address:  # 刪除空白列
            num_row = (date_list[i] - title_list[i]) - row_Address  # 刪除列個數
            for j in range(date_list[i], title_list[i], -1):
                if data_dict[j] == '\n':
                    del data_dict[j]
                    num_row -= num_row
                    if num_row == 0:
                        break
    # 刪除空ROW
    for i in range(len(title_list)):
        for j in range(title_list[i]-1, -1, -1):
            if j == title_list[i]-1:
                data_dict[j] = '\n'
            elif data_dict[j] == '\n' or '科' in data_dict[j]:
                del data_dict[j]
            else:
                break  # 有資料就留
    # 換頁符號間空ROW
    for i in reversed(range(total_lines-1)):
        if data_dict[i] == '\n':
            del data_dict[i]
        else:
            break

    # STEP_4 将字典的内容写入文件
    with open(f"{report_name}_{file_date}.dat", 'w') as file:
        for index, value in data_dict.items():
            if index in title_list:
                file.write('1' + title_spaces + value)
            else:
                file.write(spaces + value)


# 示例用法
if __name__ == '__main__':
    file_path = 'CPM706_20230531.TXT'  # 讀資料夾
    df = pd.read_excel('報表參數檔.xlsx')
    df.set_index('報表代號', inplace=True)
    #print(df.loc['CMPB286A', '索引名'])
    process_file(file_path, df)
