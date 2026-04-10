def create_log_path(log_template):
    current_date = datetime.datetime.now().strftime("%Y%m%d")
    log_path = log_template.replace("@date", current_date)
    return log_path

def ensure_log_path(log_template):
    log_path = create_log_path(log_template)
    
    if not os.path.exists(log_path):
        try:
            os.makedirs(log_path)
            log_message = f"Build log path succeed：{log_path}"
            write_log(log_path, log_message)
            # print(f"Build log path succeed：{log_path}")
        except OSError as e:
            log_message = f"Builg log path failed：{log_path}，error message：{e}"
            write_log(log_path, log_message)
            # print(f"Builg log path failed：{log_path}，error message：{e}")
    else:
        log_message = f"Log path already exist：{log_path}"
        write_log(log_path, log_message)
        # print(f"Log path already exist：{log_path}")

#write log
def write_log(log_path, log_message):
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    script_name = os.path.basename(__file__)  # 获取当前脚本的文件名
    full_log_message = f"[{script_name}] {current_time}: {log_message}"
    
    with open(log_path, 'a') as log_file:
        log_file.write(full_log_message + '\n')

log_template ="D:\AA\聯邦網通\AA\Ondemanded_RIS_@date.log"
base_dir = r"D:\\AA\\聯邦網通\\AA\\"
sys.path.append(base_dir)
input = base_dir + r"Input\\3000\\"
log = base_dir + r"Log\\"
temp = base_dir + r"Temp\\"
output = base_dir + r"Output\\"
template = base_dir + r"Template\\"
sys.path.append(r"D:\\AA\\聯邦網通\\service_\\botpkg")
sys.path.append(r"D:\\AA\\聯邦網通\\service_\\botpkg\scripts")
params_df = pd.read_excel(r"D:\\AA\\聯邦網通\\AA\\Config\\rp_params.xlsx")
log_template = log + "Ondemanded_RIS_@date.log"
ensure_log_path(log_template)