"""
任务管理 API - 查询处理任务的状态、进度和结果
"""
from flask import Blueprint, request, jsonify, send_file
from models.database import get_connection
import os

tasks_bp = Blueprint('tasks', __name__)


@tasks_bp.route('/', methods=['GET'])
def list_tasks():
    """列出所有任务"""
    task_type = request.args.get('type')
    status = request.args.get('status')
    limit = request.args.get('limit', 50, type=int)

    conn = get_connection()
    try:
        query = "SELECT * FROM processing_tasks WHERE 1=1"
        params = []
        if task_type:
            query += " AND task_type = ?"
            params.append(task_type)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        rows = conn.execute(query, params).fetchall()
        tasks = [dict(row) for row in rows]
        return jsonify({'success': True, 'data': tasks})
    finally:
        conn.close()


@tasks_bp.route('/<task_id>', methods=['GET'])
def get_task(task_id):
    """获取任务详情"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM processing_tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '任务不存在'}), 404
        return jsonify({'success': True, 'data': dict(row)})
    finally:
        conn.close()


@tasks_bp.route('/<task_id>/status', methods=['GET'])
def get_task_status(task_id):
    """获取任务状态（用于轮询）"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT status, progress, result_summary, error_message FROM processing_tasks WHERE id = ?",
            (task_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '任务不存在'}), 404
        return jsonify({'success': True, 'data': dict(row)})
    finally:
        conn.close()


@tasks_bp.route('/<task_id>/download', methods=['GET'])
def download_task_result(task_id):
    """下载任务结果文件"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM processing_tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '任务不存在'}), 404
        if row['status'] != 'done':
            return jsonify({'success': False, 'error': '任务尚未完成'}), 400
        if not row['output_path'] or not os.path.exists(row['output_path']):
            return jsonify({'success': False, 'error': '结果文件不存在，可能已被清理'}), 404

        return send_file(row['output_path'], as_attachment=True)
    finally:
        conn.close()


@tasks_bp.route('/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    """删除任务及结果文件"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM processing_tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '任务不存在'}), 404

        # 删除输出文件
        if row['output_path'] and os.path.exists(row['output_path']):
            os.remove(row['output_path'])

        conn.execute("DELETE FROM processing_tasks WHERE id = ?", (task_id,))
        conn.commit()
        return jsonify({'success': True, 'data': {'message': '任务已删除'}})
    finally:
        conn.close()
