"""
全局配置模块
"""
import os
import sys

# ---- 路径配置 ----
# 开发环境使用项目根目录，打包后使用可执行文件所在目录
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 用户数据目录（数据库、偏好设置等持久化数据）
USER_DATA_DIR = os.path.join(os.environ.get('LOCALAPPDATA', BASE_DIR), 'DataAnalyzer')
DB_PATH = os.path.join(USER_DATA_DIR, 'dataanalyzer.db')

# 运行时目录
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs')
CACHE_DIR = os.path.join(BASE_DIR, 'cache')

# 资源目录
RESOURCES_DIR = os.path.join(BASE_DIR, 'resources')
FONTS_DIR = os.path.join(RESOURCES_DIR, 'fonts')

# ---- 服务器配置 ----
FLASK_HOST = '127.0.0.1'
FLASK_PORT = 5000
DEBUG = False  # 打包后自动设为 False

# ---- 文件配置 ----
MAX_UPLOAD_SIZE = 500 * 1024 * 1024  # 500MB
ALLOWED_EXTENSIONS = {
    'xlsx', 'xls', 'csv',      # 数据文件
    'pdf',                       # PDF 文件
    'docx', 'doc',              # Word 文件
}
# 可导入的数据格式
IMPORTABLE_EXTENSIONS = {'xlsx', 'xls', 'csv'}
# 可提取表格的格式
TABLE_EXTRACTABLE_EXTENSIONS = {'pdf', 'docx', 'doc'}
# 可提取图表的格式
CHART_EXTRACTABLE_EXTENSIONS = {'pdf', 'docx', 'doc'}

# ---- 清理配置 ----
FILE_RETENTION_HOURS = 24  # 上传文件保留时间

# ---- 可视化配置 ----
CHART_DPI = 150
CHART_DEFAULT_WIDTH = 10
CHART_DEFAULT_HEIGHT = 6

# ---- 中文字体配置（matplotlib） ----
CN_FONT_NAMES = [
    'Microsoft YaHei',      # 微软雅黑（Windows 自带）
    'SimHei',                # 黑体（Windows 自带）
    'SimSun',                # 宋体（Windows 自带）
    'KaiTi',                 # 楷体（Windows 自带）
    'FangSong',              # 仿宋（Windows 自带）
]

# ---- 确保目录存在 ----
def ensure_directories():
    """创建所有必要的运行时目录"""
    for d in [UPLOAD_DIR, OUTPUT_DIR, CACHE_DIR, USER_DATA_DIR]:
        os.makedirs(d, exist_ok=True)

ensure_directories()
