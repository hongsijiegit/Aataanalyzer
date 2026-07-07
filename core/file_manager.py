"""
文件管理器 - 文件上传、存储、清理
"""
import os
import uuid
import shutil
from datetime import datetime, timedelta
from config import UPLOAD_DIR, OUTPUT_DIR, CACHE_DIR, FILE_RETENTION_HOURS


class FileManager:
    """管理所有文件的存储和生命周期"""

    @staticmethod
    def save_upload(file_obj, original_name):
        """保存上传文件，返回唯一 ID"""
        file_id = str(uuid.uuid4()).replace('-', '')[:12]
        ext = original_name.rsplit('.', 1)[1].lower() if '.' in original_name else ''
        stored_name = f"{file_id}.{ext}" if ext else file_id

        today = datetime.now().strftime('%Y-%m-%d')
        date_dir = os.path.join(UPLOAD_DIR, today)
        os.makedirs(date_dir, exist_ok=True)

        stored_path = os.path.join(date_dir, stored_name)
        file_obj.save(stored_path)

        return {
            'file_id': file_id,
            'stored_path': stored_path,
            'file_size': os.path.getsize(stored_path),
        }

    @staticmethod
    def get_file_path(file_id):
        """根据 ID 查找文件路径（可能在任意日期目录下）"""
        for root, dirs, files in os.walk(UPLOAD_DIR):
            for f in files:
                if f.startswith(file_id):
                    return os.path.join(root, f)
        return None

    @staticmethod
    def get_output_path(prefix, ext):
        """生成输出文件路径"""
        today = datetime.now().strftime('%Y-%m-%d')
        output_dir = os.path.join(OUTPUT_DIR, today)
        os.makedirs(output_dir, exist_ok=True)

        filename = f"{prefix}_{uuid.uuid4().hex[:8]}.{ext}"
        return os.path.join(output_dir, filename)

    @staticmethod
    def cleanup_old_files(max_age_hours=None):
        """清理过期文件"""
        if max_age_hours is None:
            max_age_hours = FILE_RETENTION_HOURS

        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        cleaned = 0

        for directory in [UPLOAD_DIR, OUTPUT_DIR]:
            if not os.path.exists(directory):
                continue
            for root, dirs, files in os.walk(directory):
                for f in files:
                    filepath = os.path.join(root, f)
                    mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                    if mtime < cutoff:
                        try:
                            os.remove(filepath)
                            cleaned += 1
                        except OSError:
                            pass

                # 清理空目录
                for d in dirs:
                    dirpath = os.path.join(root, d)
                    try:
                        if not os.listdir(dirpath):
                            os.rmdir(dirpath)
                    except OSError:
                        pass

        return cleaned

    @staticmethod
    def get_file_info(stored_path):
        """获取文件元信息"""
        if not os.path.exists(stored_path):
            return None
        stat = os.stat(stored_path)
        return {
            'path': stored_path,
            'size': stat.st_size,
            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
        }
