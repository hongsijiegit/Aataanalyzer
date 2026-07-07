"""
PDF 处理 API - PDF 转 Word、表格提取、图表提取
"""
import os
import uuid
import json
import threading
from datetime import datetime
from flask import Blueprint, request, jsonify
from models.database import get_connection
from config import OUTPUT_DIR

pdf_bp = Blueprint('pdf', __name__)


def _update_task(task_id, **kwargs):
    """更新任务状态"""
    conn = get_connection()
    try:
        sets = ', '.join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values()) + [task_id]
        conn.execute(
            f"UPDATE processing_tasks SET {sets} WHERE id = ?", values
        )
        conn.commit()
    finally:
        conn.close()


def _run_async(task_id, target_func, *args):
    """在后台线程运行任务"""
    def wrapper():
        try:
            _update_task(task_id, status='running', progress=0.0)
            result = target_func(*args)
            _update_task(
                task_id,
                status='done',
                progress=1.0,
                result_summary=json.dumps(result, ensure_ascii=False),
                completed_at=datetime.now().isoformat()
            )
        except Exception as e:
            _update_task(
                task_id,
                status='error',
                error_message=str(e),
                completed_at=datetime.now().isoformat()
            )
    thread = threading.Thread(target=wrapper, daemon=True)
    thread.start()


def _create_task(file_id, task_type, input_path, output_path=None):
    """创建任务记录"""
    task_id = str(uuid.uuid4()).replace('-', '')[:12]
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO processing_tasks (id, file_id, task_type, input_path, output_path)
               VALUES (?, ?, ?, ?, ?)""",
            (task_id, file_id, task_type, input_path, output_path)
        )
        conn.commit()
    finally:
        conn.close()
    return task_id


def _get_file_row(file_id):
    """获取文件记录"""
    conn = get_connection()
    try:
        return conn.execute(
            "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
        ).fetchone()
    finally:
        conn.close()


@pdf_bp.route('/to-word/<file_id>', methods=['POST'])
def pdf_to_word(file_id):
    """提交 PDF 转 Word 任务"""
    file_row = _get_file_row(file_id)
    if not file_row:
        return jsonify({'success': False, 'error': '文件不存在'}), 404
    if file_row['file_type'] != 'pdf':
        return jsonify({'success': False, 'error': '仅支持 PDF 文件'}), 400

    body = request.get_json(silent=True) or {}
    preserve_layout = body.get('preserve_layout', True)

    # 生成输出路径
    today = datetime.now().strftime('%Y-%m-%d')
    output_dir = os.path.join(OUTPUT_DIR, today)
    os.makedirs(output_dir, exist_ok=True)
    output_name = f"pdf2word_{file_id}.docx"
    output_path = os.path.join(output_dir, output_name)

    task_id = _create_task(file_id, 'pdf_to_word', file_row['stored_path'], output_path)

    from core.pdf_to_word import PdfToWordConverter
    converter = PdfToWordConverter()
    _run_async(task_id, converter.convert, file_row['stored_path'], output_path, preserve_layout)

    return jsonify({'success': True, 'data': {'task_id': task_id}}), 202


@pdf_bp.route('/extract-tables/<file_id>', methods=['POST'])
def extract_tables(file_id):
    """提交 PDF 表格提取任务"""
    file_row = _get_file_row(file_id)
    if not file_row:
        return jsonify({'success': False, 'error': '文件不存在'}), 404
    if file_row['file_type'] != 'pdf':
        return jsonify({'success': False, 'error': '仅支持 PDF 文件'}), 400

    body = request.get_json(silent=True) or {}
    pages = body.get('pages', None)

    today = datetime.now().strftime('%Y-%m-%d')
    output_dir = os.path.join(OUTPUT_DIR, today)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"tables_{file_id}.xlsx")

    task_id = _create_task(file_id, 'table_extract', file_row['stored_path'], output_path)

    from core.table_extractor import TableExtractor
    extractor = TableExtractor()
    _run_async(task_id, extractor.extract_from_pdf, file_row['stored_path'], output_path, pages, task_id)

    return jsonify({'success': True, 'data': {'task_id': task_id}}), 202


@pdf_bp.route('/extract-charts/<file_id>', methods=['POST'])
def extract_charts(file_id):
    """提交 PDF 图表提取任务"""
    file_row = _get_file_row(file_id)
    if not file_row:
        return jsonify({'success': False, 'error': '文件不存在'}), 404
    if file_row['file_type'] != 'pdf':
        return jsonify({'success': False, 'error': '仅支持 PDF 文件'}), 400

    today = datetime.now().strftime('%Y-%m-%d')
    output_dir = os.path.join(OUTPUT_DIR, today)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"charts_{file_id}.xlsx")

    task_id = _create_task(file_id, 'chart_extract', file_row['stored_path'], output_path)

    from core.chart_extractor import ChartExtractor
    extractor = ChartExtractor()
    _run_async(task_id, extractor.extract_from_pdf, file_row['stored_path'], output_path, task_id)

    return jsonify({'success': True, 'data': {'task_id': task_id}}), 202
