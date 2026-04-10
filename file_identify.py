import io
import os, shutil, pandas as pd,importlib, re, sys, datetime, inspect, time
# sys.path.append(r'D:\AA\聯邦網通\service_')
from botpkg.scripts import at_hm,at_mt,at_sg,hs_a_mt,hs_abl,hs_ac_mt,hs_accb,hs_acq,hs_ai,hs_c_mt,hs_cc,hs_cm_mt,hs_cmp,hs_cp,hs_sg,us__ts
from botpkg import utils
import unicodedata
from botpkg.ConvertUTF8 import Convert
from botpkg import timing_utils


# from charset_normalizer import from_path

def wait_for_new_file(f_input, log_path):
    files = [file_name for file_name in os.listdir(f_input) if os.path.isfile(os.path.join(f_input, file_name))]
    if files:
        file_name = files[0]  # Define file_name here
        timing_utils.log_time("Convert 開始")  # <<< 紀錄時間
        Convert(f_input, file_name, utils, log_path)
        timing_utils.log_time("Convert 結束")  # <<< 紀錄時間
        print("input file:", file_name)
        return file_name
    return None

# find rp_name_location & date_location
import os
import re

def check_report_name(file_path, params_df, temp, log_path):
    print("check report name start")
    # 從文件名中提取报表名称和日期字符串
    file_name = os.path.basename(file_path)
    match = re.match(r"^(.*?)_(\d{8})\.(?:txt|TXT|dat|DAT)$", file_name)
    if not match:
        log_message = f"Report name and date validation failed for file: {file_name}"
        utils.write_log(log_path, log_message)
        temp = temp + "找不到params ReportName/"
        close_and_move_file(file_path, temp, log_path)
        print("not match, move file from input to temp")
        return None
    
    f_name = match.group(1)
    f_date = match.group(2)
    print("f_name", f_name)
    print("f_date", f_date)


    reportId = f_name[0:f_name.index("_")]
    for index, row in params_df.iterrows():
        if row['ReportID'] in reportId:
            header_rules = {
                row['ReportID']: {
                    'header_start': str(row['Title module head']),
                    'header_end': str(row['Title module tail'])
                }
            }
            print("row['ReportID']:", row['ReportID'], "is ReportId of file : ", reportId)
            print("file_path : ", file_path)
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    file_content = f.read()
                    normalized_report_name = unicodedata.normalize("NFKC", row['ReportName'])
                    normalized_file_content = unicodedata.normalize("NFKC", file_content)
                    if row['Date'] in file_content:
                        log_message = f"Date(string from params) validation succeed for file: {file_name}"
                        utils.write_log(log_path, log_message)
                        print("Date(string from params) validation succeed for file:", file_name)
                        
                        lines = file_content.split('\n')
                        line_number = None
                        position = None
                        
                        for idx, line in enumerate(lines, start=1):
                            if row['Date'] in line:
                                line_number = idx
                                position = line.index(row['Date']) + 1
                                # print(position)
                                break
                        
                        if position is not None:
                            report_info = {
                                'file_path': file_path,
                                'file_name': file_name,
                                'params_df_index': index,
                                'params_rp_name': normalized_report_name,
                                'params_different': row['Different'],
                                'params_dateString': row['Date'],
                                'params_title_module_head': row['Title module head'],
                                'params_title_module_tail': row['Title module tail'],
                                'params_title_row_max': row['Title row max'],
                                'header_rules': header_rules,
                                'rp_date_row': line_number,
                                'rp_position': position,
                                'rp_name': f_name,
                                'rp_date': f_date,
                                'params_report_id': reportId,
                                'file_title': ''
                            }

                            log_message = f"Report's info: {report_info}"
                            utils.write_log(log_path, log_message)
                            print("Report's info:", report_info)
                            return report_info
                        else:
                            log_message = f"Date(string from params) not found in file: {file_name}"
                            utils.write_log(log_path, log_message)
                            print("Date(string from params) not found in file:", file_name)
                            f.close()
                            temp = temp + "找不到params Date/"
                            close_and_move_file(file_path, temp, log_path)
                            return None

            except Exception as e:
                log_message = f"Error processing file: {file_name} - {str(e)}"
                utils.write_log(log_path, log_message)
                print("Error processing file:", file_name)

        else:
            continue


def close_and_move_file(file_path, temp, log_path):
    try:
        # 檢查檔案是否存在
        if os.path.exists(file_path):
            file_name = os.path.basename(file_path)
            new_file_path = os.path.join(temp, file_name)
            print("1. ", file_path)
            print("2. ", file_name)
            print("3. ", new_file_path)

            # 如果檔案已經被開啟，則關閉檔案
            if file_path in locals() and isinstance(locals()[file_path], io.TextIOWrapper) and not locals()[file_path].closed:
                locals()[file_path].close()  # 關閉文件
                print("close file")

            # 進行覆蓋移動
            shutil.copy2(file_path, new_file_path)
            os.remove(file_path)  # 刪除原始檔案

            log_message = f"Close & move file: {file_name}"
            utils.write_log(log_path, log_message)
        else:
            log_message = f"File does not exist: {file_path}"
            utils.write_log(log_path, log_message)
    except Exception as e:
        log_message = f"Failed to close/move file: {file_name} - {str(e)}"
        utils.write_log(log_path, log_message)

def exceed66_target_folder(report_info, temp):
    f_date = datetime.datetime.strptime(report_info['rp_date'], "%Y%m%d")
    target_folder = os.path.join(
        temp,
        f_date.strftime("%Y/%m/%m%d")
    )
    
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)
    
    return target_folder

def create_target_folder(report_info, output, log_path):
    f_date = datetime.datetime.strptime(report_info['rp_date'], "%Y%m%d")
    target_folder = os.path.join(
        output,
        f_date.strftime("%Y/%m/%m%d")
    )
    
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)
    
    return target_folder

def move_and_rename_file(target_folder, report_info, log_path, temp_path):
    f_op_name = report_info['rp_name'] + '_' + report_info['file_title'] + '.dat'
     # 清除非法字元
    f_op_name = re.sub(r'[\\/:\*\?"<>|]', '', f_op_name)
    target_path_temp = os.path.join(temp_path, f_op_name)
    target_path_final = os.path.join(target_folder, f_op_name)
    
    # 檢查目標路徑是否已存在文件，如果存在，則遞增編號
    file_count = 1
    while os.path.exists(target_path_final):
        f_op_name = report_info['rp_name'] + '_' + report_info['file_title'] + f'_{file_count}.dat'
         # 清除非法字元
        f_op_name = re.sub(r'[\\/:\*\?"<>|]', '', f_op_name)
        target_path_temp = os.path.join(temp_path, f_op_name)
        target_path_final = os.path.join(target_folder, f_op_name)
        file_count += 1

    print("target_path_temp : ", target_path_temp)
    shutil.move(report_info['file_path'], target_path_temp)
    log_message = f"File moved to Temp: {target_path_temp}"
    utils.write_log(log_path, log_message)
    
    print("target_path_final : ", target_path_final) 
    # 移動並重新命名檔案
    shutil.move(target_path_temp, target_path_final)
    log_message = f"File moved to target: {target_path_final}"
    utils.write_log(log_path, log_message)
    

def process_file_path(file_path, report_info, module_name, log_path, output, temp, temp_path, temp_file_path):
    # file_name = report_info['params_rp_name']
    # prefix = process_prefix(file_path, prefix_rules)

    # if module_name is None:
    #     log_message = f"module name not found: {prefix}"

    if module_name:
        # 在此處調用相應模塊的處理函式
        log_message = f"using module: {module_name}"
        utils.write_log(log_path, log_message)

        log_message = f"Start with dealing data..."
        utils.write_log(log_path, log_message)
        print("Start with dealing data...")

        print("module_name : ", module_name)
        module = importlib.import_module(module_name)
        print("module 名稱 : ", module)
        error_occurred, is_exceed_66_error = module.process_module(file_path, report_info, log_path, temp, temp_file_path)
        print('是否發生 error : ' , error_occurred)
        print('是否發生超過 66行 error : ' , is_exceed_66_error)

        if error_occurred and not is_exceed_66_error:
            temp = temp + "報表內容異常/"
            close_and_move_file(file_path, temp, log_path)
        elif is_exceed_66_error:
            temp = temp + "報表內容刪除後仍超過66行/"
            file_name = os.path.basename(file_path)
            temp_file_path = os.path.join(temp_file_path, file_name)
            print("3. ", temp_file_path)
            print("4. ", temp)
            close_and_move_file(temp_file_path, temp, log_path)   
        else:
            target_folder = create_target_folder(report_info, output, log_path)
            print("target_folder", target_folder)
            move_and_rename_file(target_folder, report_info, log_path, temp_path)

        # process_module_function = getattr(matched_module_name, 'process_module')
        # process_module_function(file_path, report_info)

        log_message = f"End with dealing data..."
        utils.write_log(log_path, log_message)
        print("End with dealing data...")
    # else:
    #     log_message = f"No matching module found for file: {file_name}"
    #     utils.write_log(log_path, log_message)

    os.remove(file_path)  # 刪除原始檔案 
    

def main():
    timing_utils.reset_timer()
    try:
        file_path = r"C:/Users/RPA/Desktop/service_4/config/parameter_Test.xlsx"
        # file_path = r"C:/Users/RPA/Desktop/service_4/config/parameter.xlsx"

        df = pd.read_excel(file_path)

        total_value = []
        target_keys = ["RootPath", "Botpkg", "Scripts", "LogPath", "FileInput", "FileOutput", "FileTempOutput", "AfterReadFilePath"]

        for target_key in target_keys:
            row = df[df["para_name"] == target_key]

            if not row.empty:
                target_value = row.iloc[0]["value"]
                total_value.append(target_value)
                
            else:
                print(f"Key: {target_key} not found.")
                time.sleep(5)

        # 添加模块路径到 sys.path
        module_paths = {
            'module_name': total_value[2],
            'err_handle': total_value[1],
        }
        for path in module_paths.values():
            sys.path.append(path)
        
        # 根目錄路徑
        base_dir = total_value[0]

        # Log 存放路徑
        log_dir = total_value[3]

        # Python 吃檔案路徑
        f_input = total_value[4]

        # Python 最後檔案路徑
        f_output = total_value[5]
        print("收檔位置 : ", f_input)
        temp_path = total_value[6]
        print("轉檔完成檔案暫存位置 : ", temp_path)

        # 檔案暫存，成功轉檔需要刪除
        temp_file_path = total_value[7]

        temp = os.path.join(base_dir, "Temp/")
        output = os.path.join(f_output)
        params_df = pd.read_excel(os.path.join(base_dir, "Config/rp_params.xlsx"))
        # params_df = pd.read_excel(os.path.join(base_dir, "Config/rp_params4.xlsx"))
        log_template = os.path.join(log_dir, "Ondemanded_RIS_@date.log")
        log_path = utils.create_log_path(log_template)
        log_message = f"Log path already exists: {log_template}"
        utils.write_log(log_path, log_message)
        timing_utils.log_time("參數檔讀取結束")  # <<< 紀錄時間
        while True:
            try:
                new_file = wait_for_new_file(f_input, log_path)
                if new_file:
                    file_path = os.path.join(f_input, new_file)
                    log_message = f"file exists: {f_input}"
                    utils.write_log(log_path, log_message)

                    # 檢核報表名稱與日期字串
                    log_message = f"start with params's check"
                    utils.write_log(log_path, log_message)
                    report_info = check_report_name(file_path, params_df, temp, log_path)
                    log_message = f"end with params's check"
                    utils.write_log(log_path, log_message)
                    if report_info:
                        process_file_path(file_path, report_info, 'hs_perfectVersion', log_path, output, temp, temp_path, temp_file_path)
                        timing_utils.log_time("hs_perfectVersion module 結束")  # <<< 紀錄時間 
                    else:
                        # 如果報表名稱和日期字串不符合要求，則跳過後續處理，繼續等待新檔案
                        continue  # 略過後續處理，繼續下一個循環
                   
                time.sleep(5)  # 這裡使用較小的等待時間，例如5秒
            
            except Exception as e:
                log_message = "An error occurred while processing: " + str(e)
                utils.write_log(log_path, log_message)

    except Exception as e:
        log_message = "An error occurred: " + str(e)
        utils.write_log(log_path, log_message)

if __name__ == "__main__":
    main()
