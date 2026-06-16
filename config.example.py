# 把这个文件复制为 config.py，填入你自己的凭证
# cp config.example.py config.py

# 火山引擎 ASR（大模型录音文件识别）
VOLC_APP_ID = "your_app_id"
VOLC_ACCESS_TOKEN = "your_access_token"

# 火山引擎 TOS（对象存储，用于上传音频）
TOS_ACCESS_KEY = "your_tos_access_key"
TOS_SECRET_KEY = "your_tos_secret_key"
TOS_BUCKET = "your-bucket-name"
TOS_REGION = "cn-beijing"
TOS_ENDPOINT = "tos-cn-beijing.volces.com"

# 飞书（Lark）开放平台
FEISHU_APP_ID = "cli_your_app_id"
FEISHU_APP_SECRET = "your_app_secret"
FEISHU_BASE_APP_TOKEN = "your_base_app_token"   # 多维表格 appToken
FEISHU_TABLE_ID = "tbl_your_table_id"            # 多维表格 tableId
FEISHU_USER_OPEN_ID = "ou_your_open_id"          # 接收通知的用户 open_id

# Obsidian 仓库路径（本地绝对路径）
OBSIDIAN_VAULT = "/Users/yourname/obsidian/your-vault"
