# -*- coding: utf-8 -*-
"""
全局变量和常量管理文件
用于集中管理项目中的所有常量、配置和版本信息
"""

# ==================== 版本信息 ====================
# 软件版本号
SOFTWARE_VERSION = "v1.2.0"

# 软件名称
SOFTWARE_NAME = "典狱长数据查询系统"

# 软件描述
SOFTWARE_DESCRIPTION = "查询怪物爆率、地图信息、物品掉落"

# ==================== 网络配置 ====================
# 默认Web服务器端口
DEFAULT_WEB_PORT = 8080

# 默认主机地址
DEFAULT_HOST = "localhost"

# 默认Web服务器URL
DEFAULT_WEB_URL = f"http://{DEFAULT_HOST}:{DEFAULT_WEB_PORT}"

# ==================== 数据库配置 ====================
# 数据库文件名
DATABASE_NAME = "dyzSearch.DB"

# 数据库表名
TABLE_NAMES = {
    "DROP_RATE_STATS": "drop_rate_stats",      # 爆率统计表
    "MONSTER_DROP_RATES": "monster_drop_rates", # 原始爆率数据
    "ITEMS": "items",                          # 物品信息表
    "MAP_TABLE": "map_table"                   # 地图信息表
}

# 数据库路径配置
DB_PATHS = {
    "M2DATA_DIR": "Mir200/M2Data",            # M2Data目录
    "MON_ITEMS_DIR": "Mir200/Envir/MonItems", # 怪物爆率文件目录
    "MON_GEN_FILE": "Mir200/Envir/MonGen.txt", # 怪物生成配置文件
    "MAP_INFO_FILE": "Mir200/Envir/MapInfo.txt" # 地图信息文件
}

# 配置文件
CONFIG_FILES = {
    "SERVER_CONFIG": "Config.ini"              # 服务器配置文件
}

# ==================== 文件编码配置 ====================
# 支持的文件编码列表（按优先级排序）
SUPPORTED_ENCODINGS = [
    'utf-8',
    'gbk', 
    'gb2312',
    'big5',
    'utf-16',
    'utf-32'
]

# ==================== 爆率解析配置 ====================
# 爆率格式类型
DROP_RATE_FORMATS = {
    "NORMAL": "normal",    # 普通格式: 1/100 物品名
    "CHILD": "child",      # Child格式: #Child 1/100 [参数] (物品列表)
    "CHILD_RANDOM": "child_random", # Child Random格式: #Child 1/100 Random [参数] (物品列表)
    "CALL": "call"         # CALL格式: #CALL [文件路径] @标签名
}

# 爆率颜色等级配置
DROP_RATE_COLORS = {
    "WHITE": {"max_denominator": 10, "description": "最常见"},
    "GREEN": {"max_denominator": 50, "description": "较常见"},
    "BLUE": {"max_denominator": 200, "description": "普通"},
    "PURPLE": {"max_denominator": 1000, "description": "稀有"},
    "ORANGE": {"max_denominator": 5000, "description": "很稀有"},
    "RED": {"max_denominator": float('inf'), "description": "最稀有"}
}

# ==================== GUI界面配置 ====================
# GUI窗口配置
GUI_CONFIG = {
    "DEFAULT_WIDTH": 800,
    "DEFAULT_HEIGHT": 600,
    "TITLE": "典狱长数据查询系统",
    "ICON_FILE": "dyzchaxun.ico"
}

# GUI字体配置
GUI_FONTS = {
    "TITLE": ("Arial", 16, "bold"),
    "NORMAL": ("Arial", 10),
    "SMALL": ("Arial", 8)
}

# ==================== Web界面配置 ====================
# Web页面标题
WEB_PAGE_TITLE = "典狱长数据查询系统"

# Web广告链接
WEB_AD_LINK = "https://dyzplugin.win/"

# ==================== 错误消息 ====================
# 错误消息模板
ERROR_MESSAGES = {
    "DIRECTORY_NOT_SELECTED": "请先选择服务端根目录",
    "INVALID_PORT": "端口号必须在1-65535之间",
    "PORT_OCCUPIED": "端口被占用",
    "DATABASE_NOT_INITIALIZED": "数据库未初始化",
    "DROP_RATE_DB_NOT_INITIALIZED": "爆率数据库未初始化",
    "SERVER_VERSION_UNKNOWN": "服务端版本未知",
    "LOAD_FAILED": "加载失败",
    "NO_DATA_FOUND": "没有找到数据"
}

# ==================== 成功消息 ====================
# 成功消息模板
SUCCESS_MESSAGES = {
    "DATA_INITIALIZED": "数据初始化成功",
    "SERVER_STARTED": "服务器启动成功",
    "SERVER_STOPPED": "服务器已停止"
}

# ==================== 文件扩展名 ====================
# 支持的文件扩展名
FILE_EXTENSIONS = {
    "TXT": ".txt",
    "INI": ".ini",
    "DB": ".db",
    "ICO": ".ico"
}

# ==================== 系统配置 ====================
# SQLite DLL文件名
SQLITE_DLL_FILE = "sqlite3.dll"

# 默认服务器名称
DEFAULT_SERVER_NAME = "DefaultServer"

# ==================== 开发配置 ====================
# 调试模式开关
DEBUG_MODE = False

# 日志级别
LOG_LEVEL = "INFO"

# ==================== 导出函数 ====================
def get_version():
    """获取软件版本号"""
    return SOFTWARE_VERSION

def get_software_name():
    """获取软件名称"""
    return SOFTWARE_NAME

def get_software_description():
    """获取软件描述"""
    return SOFTWARE_DESCRIPTION

def get_default_port():
    """获取默认端口号"""
    return DEFAULT_WEB_PORT

def get_table_name(table_key):
    """获取数据库表名"""
    return TABLE_NAMES.get(table_key, "")

def get_drop_rate_color_config():
    """获取爆率颜色配置"""
    return DROP_RATE_COLORS

def get_error_message(error_key):
    """获取错误消息"""
    return ERROR_MESSAGES.get(error_key, "未知错误")

def get_success_message(success_key):
    """获取成功消息"""
    return SUCCESS_MESSAGES.get(success_key, "操作成功")
