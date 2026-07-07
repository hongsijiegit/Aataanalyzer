"""
文件管理 API
"""
import os
import uuid
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, send_file
from models.database import get_connection
from config import UPLOAD_DIR, ALLOWED_EXTENSIONS, FILE_RETENTION_HOURS

files_bp = Blueprint('files', __name__)


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def get_file_type(filename):
    """根据扩展名获取文件类型"""
    ext = filename.rsplit('.', 1)[1].lower()
    type_map = {
        'xlsx': 'xlsx', 'xls': 'xls', 'csv': 'csv',
        'pdf': 'pdf',
        'docx': 'docx', 'doc': 'docx',
    }
    return type_map.get(ext, 'unknown')


@files_bp.route('/upload', methods=['POST'])
def upload_file():
    """上传文件"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': '未选择文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': '未选择文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'success': False, 'error': f'不支持的文件格式。支持的格式：{", ".join(ALLOWED_EXTENSIONS)}'}), 400

    # 生成唯一 ID 和存储路径
    file_id = str(uuid.uuid4()).replace('-', '')[:12]
    ext = file.filename.rsplit('.', 1)[1].lower()
    stored_name = f"{file_id}.{ext}"

    # 按日期组织目录
    today = datetime.now().strftime('%Y-%m-%d')
    date_dir = os.path.join(UPLOAD_DIR, today)
    os.makedirs(date_dir, exist_ok=True)

    stored_path = os.path.join(date_dir, stored_name)
    file.save(stored_path)

    file_size = os.path.getsize(stored_path)
    file_type = get_file_type(file.filename)
    expires_at = datetime.now() + timedelta(hours=FILE_RETENTION_HOURS)

    # 记录到数据库
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO uploaded_files (id, original_name, stored_path, file_type, file_size, expires_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (file_id, file.filename, stored_path, file_type, file_size, expires_at)
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify({
        'success': True,
        'data': {
            'file_id': file_id,
            'original_name': file.filename,
            'file_type': file_type,
            'file_size': file_size,
        }
    })


@files_bp.route('/', methods=['GET'])
def list_files():
    """列出已上传的文件"""
    file_type = request.args.get('type')
    status = request.args.get('status')

    conn = get_connection()
    try:
        query = "SELECT * FROM uploaded_files WHERE 1=1"
        params = []
        if file_type:
            query += " AND file_type = ?"
            params.append(file_type)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT 100"

        rows = conn.execute(query, params).fetchall()
        files = [dict(row) for row in rows]
        return jsonify({'success': True, 'data': files})
    finally:
        conn.close()


@files_bp.route('/<file_id>', methods=['GET'])
def get_file_info(file_id):
    """获取文件元信息"""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM uploaded_files WHERE id = ?", (file_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '文件不存在'}), 404
        return jsonify({'success': True, 'data': dict(row)})
    finally:
        conn.close()


@files_bp.route('/<file_id>/download', methods=['GET'])
def download_file(file_id):
    """下载文件"""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM uploaded_files WHERE id = ?", (file_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '文件不存在'}), 404
        if not os.path.exists(row['stored_path']):
            return jsonify({'success': False, 'error': '文件已过期或已删除'}), 404
        return send_file(row['stored_path'], as_attachment=True, download_name=row['original_name'])
    finally:
        conn.close()


@files_bp.route('/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """删除文件及关联数据"""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM uploaded_files WHERE id = ?", (file_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '文件不存在'}), 404

        # 删除物理文件
        if os.path.exists(row['stored_path']):
            os.remove(row['stored_path'])

        # 删除数据库记录（级联删除关联数据）
        conn.execute("DELETE FROM uploaded_files WHERE id = ?", (file_id,))
        conn.commit()
        return jsonify({'success': True, 'data': {'message': '文件已删除'}})
    finally:
        conn.close()


@files_bp.route('/cleanup', methods=['POST'])
def cleanup_files():
    """清理过期或全部临时文件"""
    from core.file_manager import FileManager
    body = request.get_json(silent=True) or {}
    clean_all = body.get('all', False)

    if clean_all:
        # 清理所有临时文件
        cleaned = FileManager.cleanup_old_files(max_age_hours=0)
    else:
        cleaned = FileManager.cleanup_old_files()

    # 同步清理数据库中的过期记录
    if clean_all:
        conn = get_connection()
        try:
            conn.execute("DELETE FROM uploaded_files")
            conn.commit()
        finally:
            conn.close()

    return jsonify({'success': True, 'data': {'cleaned': cleaned}})
