"""
导出 API - 图表导出、报表导出
"""
import os
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file
from config import OUTPUT_DIR

export_bp = Blueprint('export', __name__)


@export_bp.route('/chart', methods=['POST'])
def export_chart():
    """导出图表为图片"""
    body = request.get_json()
    if not body or 'chart_path' not in body:
        return jsonify({'success': False, 'error': '缺少 chart_path'}), 400

    chart_path = body['chart_path']
    export_format = body.get('format', 'png')

    if not os.path.exists(chart_path):
        return jsonify({'success': False, 'error': '图表文件不存在'}), 404

    return send_file(chart_path, as_attachment=True,
                     download_name=f"chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{export_format}")


@export_bp.route('/report', methods=['POST'])
def export_report():
    """导出分析报表"""
    body = request.get_json()
    if not body or 'session_ids' not in body:
        return jsonify({'success': False, 'error': '缺少 session_ids'}), 400

    report_format = body.get('format', 'xlsx')

    today = datetime.now().strftime('%Y-%m-%d')
    output_dir = os.path.join(OUTPUT_DIR, today)
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir,
        f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{report_format}")

    from core.statistics import StatisticsEngine
    from config import DB_PATH
    engine = StatisticsEngine(DB_PATH)

    result_path = engine.generate_report(body['session_ids'], output_path, report_format)

    if not os.path.exists(result_path):
        return jsonify({'success': False, 'error': '报表生成失败'}), 500

    return send_file(result_path, as_attachment=True,
                     download_name=os.path.basename(result_path))


@export_bp.route('/chart/view', methods=['GET'])
def view_chart():
    """查看图表图片"""
    path = request.args.get('path', '')
    if not path or not os.path.exists(path):
        return jsonify({'success': False, 'error': '图表文件不存在'}), 404
    return send_file(path)
