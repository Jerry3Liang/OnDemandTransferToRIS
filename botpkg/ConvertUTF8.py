import os
import subprocess
import traceback
import shutil

#刪除UTF8檔案 初始化資料夾
def check_remove_utf8(folder_path,utils,log_path):
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            # 检查文件名是否包含 "_UTF8"
            if "_UTF8" in file:
                try:
                    utils.write_log(log_path, {f'初始化資料夾，刪除UTF8檔案: {{}}'.format(os.path.join(root, file))})
                    os.remove(os.path.join(root, file))
                except Exception as e:
                    log_message = f"Error Delete file: {str(e)}"
                    utils.write_log(log_path, log_message)

def Convert(SourcePath,filename,utils,log_path):
    result = 'Success'
    utils.write_log(log_path, 'Convert start')
    SPath = os.path.join(SourcePath, filename)
    DPath = os.path.join(SourcePath, filename.replace('.TXT','_UTF8.TXT').replace('.txt','_UTF8.txt'))
    check_remove_utf8(SourcePath,utils,log_path)
    #if os.path.exists(DPath):
    #    os.remove(DPath)
    utils.write_log(log_path, {f'來源檔案: {{}}'.format(SPath)})
    cmd = r'''powershell -c "&{Get-Content '@SPath' -Raw | Out-File '@DPath' -Encoding 'UTF8'}"'''
    cmd = cmd.replace('@SPath',SPath).replace('@DPath',DPath)
    outs, errs = '', ''
    proc = subprocess.Popen(
        cmd,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='BIG5'
    )
    try:
        outs, errs = proc.communicate(timeout=600000)
        if len(errs) != 0:
            os.rename(DPath,DPath.replace('.TXT', '.ERR').replace('.txt', '.ERR'))
            utils.write_log(log_path, {f'{{}} ----------- 轉換UTF8 失敗(): {{}}'.format(SPath,errs)})
        else:
            shutil.move(DPath, DPath.replace('_UTF8.TXT','.TXT').replace('_UTF8.txt','.txt'))
            utils.write_log(log_path, {f'{{}} 轉換UTF8成功'.format(SPath)})
    except subprocess.TimeoutExpired:
        proc.kill()
        result = 'Powershell TimeOut !!!'
    except:
        result = {traceback.format_exc()}
    utils.write_log(log_path, {f'轉換結果: {{}}'.format(result)})
    utils.write_log(log_path, 'Convert end')
    return result

#Convert(r'D:\UTF8\input','ABLB013A_1_20220815.txt')