"""
可视化 API - 服务端图表渲染
"""
from flask import Blueprint, request, jsonify
from core.visualizer import Visualizer

visualize_bp = Blueprint('visualize', __name__)
_visualizer = Visualizer()


@visualize_bp.route('/render', methods=['POST'])
def render_chart():
    """渲染图表并返回图片路径"""
    body = request.get_json()
    if not body:
        return jsonify({'success': False, 'error': '缺少请求参数'}), 400

    chart_type = body.get('chart_type', 'bar')
    data = body.get('data', {})
    config = body.get('config', {})

    try:
        if chart_type == 'bar':
            path = _visualizer.bar_chart(data, config)
        elif chart_type == 'line':
            path = _visualizer.line_chart(data, config)
        elif chart_type == 'scatter':
            path = _visualizer.scatter_plot(data, config)
        elif chart_type == 'hist':
            path = _visualizer.histogram(data, config)
        elif chart_type == 'box':
            path = _visualizer.box_plot(data, config)
        elif chart_type == 'pie':
            path = _visualizer.pie_chart(data, config)
        elif chart_type == 'heatmap':
            path = _visualizer.heatmap(data, config)
        else:
            return jsonify({'success': False, 'error': f'不支持的图表类型: {chart_type}'}), 400

        return jsonify({'success': True, 'data': {'image_path': path}})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
