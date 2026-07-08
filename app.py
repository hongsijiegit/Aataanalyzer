"""
DataAnalyzer - 本地数据分析工具
Flask 应用入口
"""
import os
import sys
import webbrowser
import threading
import time
from flask import Flask, send_from_directory

from config import (
    FLASK_HOST, FLASK_PORT, DEBUG,
    UPLOAD_DIR, OUTPUT_DIR, CACHE_DIR,
    MAX_UPLOAD_SIZE
)
from models.database import init_database


def create_app() -> Flask:
    """创建并配置 Flask 应用"""
    app = Flask(__name__, static_folder='static', static_url_path='/static')

    # 基础配置
    app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_SIZE
    app.config['UPLOAD_DIR'] = UPLOAD_DIR
    app.config['OUTPUT_DIR'] = OUTPUT_DIR
    app.config['CACHE_DIR'] = CACHE_DIR

    # ---- 注册蓝图 ----
    from api.files import files_bp
    from api.import_api import import_bp
    from api.pdf_api import pdf_bp
    from api.word_api import word_bp
    from api.analysis_api import analysis_bp
    from api.export_api import export_bp
    from api.tasks_api import tasks_bp
    from api.visualize_api import visualize_bp

    app.register_blueprint(files_bp, url_prefix='/api/files')
    app.register_blueprint(import_bp, url_prefix='/api/import')
    app.register_blueprint(pdf_bp, url_prefix='/api/pdf')
    app.register_blueprint(word_bp, url_prefix='/api/word')
    app.register_blueprint(analysis_bp, url_prefix='/api/analysis')
    app.register_blueprint(export_bp, url_prefix='/api/export')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(visualize_bp, url_prefix='/api/visualize')

    # ---- 前端路由（SPA 入口） ----
    @app.route('/')
    def index():
        return send_from_directory(app.static_folder, 'index.html')

    @app.route('/cache/<path:filename>')
    def serve_cache(filename):
        """提供缓存文件（图表图片等）"""
        return send_from_directory(CACHE_DIR, filename)

    # ---- 错误处理 ----
    @app.errorhandler(413)
    def too_large(e):
        return {'success': False, 'error': f'文件过大，最大支持 {MAX_UPLOAD_SIZE // (1024*1024)}MB'}, 413

    @app.errorhandler(404)
    def not_found(e):
        return {'success': False, 'error': '接口不存在'}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {'success': False, 'error': '服务器内部错误'}, 500

    return app


def open_browser():
    """延迟打开浏览器"""
    time.sleep(0.5)
    webbrowser.open(f'http://{FLASK_HOST}:{FLASK_PORT}')


def main():
    """应用启动入口"""
    print("=" * 50)
    print("  DataAnalyzer - 本地数据分析工具")
    print("=" * 50)

    # 初始化数据库
    init_database()

    # 创建应用
    app = create_app()

    # 自动打开浏览器
    if not DEBUG:
        threading.Thread(target=open_browser, daemon=True).start()

    print(f"\n  服务地址: http://{FLASK_HOST}:{FLASK_PORT}")
    print(f"  按 Ctrl+C 停止服务\n")

    try:
        app.run(host=FLASK_HOST, port=FLASK_PORT, debug=DEBUG, use_reloader=False)
    except KeyboardInterrupt:
        print("\n  服务已停止")


if __name__ == '__main__':
    main()
