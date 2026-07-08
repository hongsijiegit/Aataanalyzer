"""
统计分析 API
"""
import json
import uuid
from flask import Blueprint, request, jsonify
from models.database import get_connection
from core.statistics import StatisticsEngine
from config import DB_PATH

analysis_bp = Blueprint('analysis', __name__)
_engine = StatisticsEngine(DB_PATH)


def _load_dataset(conn, dataset_id):
    """从数据库加载数据集为 DataFrame"""
    import pandas as pd
    row = conn.execute(
        "SELECT * FROM imported_datasets WHERE id = ?", (dataset_id,)
    ).fetchone()
    if not row:
        return None, None
    df = pd.read_sql_query(f"SELECT * FROM \"{row['table_name']}\"", conn)
    return dict(row), df


@analysis_bp.route('/descriptive', methods=['POST'])
def descriptive_stats():
    """描述性统计"""
    body = request.get_json()
    if not body or 'dataset_id' not in body:
        return jsonify({'success': False, 'error': '缺少 dataset_id'}), 400

    conn = get_connection()
    try:
        dataset, df = _load_dataset(conn, body['dataset_id'])
        if dataset is None:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        columns = body.get('columns', None)
        group_by = body.get('group_by', None)

        result = _engine.descriptive_stats(df, columns=columns, group_by=group_by)

        # 保存分析会话
        session_id = str(uuid.uuid4()).replace('-', '')[:12]
        conn.execute(
            """INSERT INTO analysis_sessions (id, dataset_id, analysis_type, config_json, result_json, status)
               VALUES (?, ?, 'descriptive', ?, ?, 'done')""",
            (session_id, body['dataset_id'], json.dumps(body, ensure_ascii=False),
             json.dumps({'success': True}, ensure_ascii=False))
        )
        conn.commit()

        return jsonify({'success': True, 'data': {
            'session_id': session_id,
            **result
        }})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@analysis_bp.route('/trend', methods=['POST'])
def trend_analysis():
    """趋势分析"""
    body = request.get_json()
    if not body or 'dataset_id' not in body or 'date_col' not in body or 'value_col' not in body:
        return jsonify({'success': False, 'error': '缺少必要参数: dataset_id, date_col, value_col'}), 400

    conn = get_connection()
    try:
        dataset, df = _load_dataset(conn, body['dataset_id'])
        if dataset is None:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        options = {
            'moving_avg_windows': body.get('moving_avg_windows', [3, 7]),
            'decompose': body.get('decompose', False),
            'decompose_period': body.get('decompose_period', None),
            'regression': body.get('regression', True),
        }

        result = _engine.trend_analysis(df, body['date_col'], body['value_col'], options)

        session_id = str(uuid.uuid4()).replace('-', '')[:12]
        conn.execute(
            """INSERT INTO analysis_sessions (id, dataset_id, analysis_type, config_json, result_json, status)
               VALUES (?, ?, 'trend', ?, ?, 'done')""",
            (session_id, body['dataset_id'], json.dumps(body, ensure_ascii=False),
             json.dumps({'success': True}, ensure_ascii=False))
        )
        conn.commit()

        return jsonify({'success': True, 'data': {'session_id': session_id, **result}})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@analysis_bp.route('/comparison', methods=['POST'])
def comparison_analysis():
    """对比分析"""
    body = request.get_json()
    if not body or 'dataset_id' not in body or 'group_col' not in body or 'value_col' not in body:
        return jsonify({'success': False, 'error': '缺少必要参数: dataset_id, group_col, value_col'}), 400

    conn = get_connection()
    try:
        dataset, df = _load_dataset(conn, body['dataset_id'])
        if dataset is None:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        result = _engine.group_comparison(df, body['group_col'], body['value_col'])

        session_id = str(uuid.uuid4()).replace('-', '')[:12]
        conn.execute(
            """INSERT INTO analysis_sessions (id, dataset_id, analysis_type, config_json, result_json, status)
               VALUES (?, ?, 'comparison', ?, ?, 'done')""",
            (session_id, body['dataset_id'], json.dumps(body, ensure_ascii=False),
             json.dumps({'success': True}, ensure_ascii=False))
        )
        conn.commit()

        return jsonify({'success': True, 'data': {'session_id': session_id, **result}})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@analysis_bp.route('/correlation', methods=['POST'])
def correlation_analysis():
    """相关性分析"""
    body = request.get_json()
    if not body or 'dataset_id' not in body or 'columns' not in body:
        return jsonify({'success': False, 'error': '缺少必要参数: dataset_id, columns'}), 400

    conn = get_connection()
    try:
        dataset, df = _load_dataset(conn, body['dataset_id'])
        if dataset is None:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        method = body.get('method', 'pearson')
        result = _engine.correlation_analysis(df, body['columns'], method=method)

        session_id = str(uuid.uuid4()).replace('-', '')[:12]
        conn.execute(
            """INSERT INTO analysis_sessions (id, dataset_id, analysis_type, config_json, result_json, status)
               VALUES (?, ?, 'correlation', ?, ?, 'done')""",
            (session_id, body['dataset_id'], json.dumps(body, ensure_ascii=False),
             json.dumps({'success': True}, ensure_ascii=False))
        )
        conn.commit()

        return jsonify({'success': True, 'data': {'session_id': session_id, **result}})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@analysis_bp.route('/custom', methods=['POST'])
def custom_analysis():
    """自定义分析（操作管道）"""
    body = request.get_json()
    if not body or 'dataset_id' not in body or 'operations' not in body:
        return jsonify({'success': False, 'error': '缺少必要参数: dataset_id, operations'}), 400

    conn = get_connection()
    try:
        dataset, df = _load_dataset(conn, body['dataset_id'])
        if dataset is None:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        result = _engine.execute_pipeline(df, body['operations'])

        session_id = str(uuid.uuid4()).replace('-', '')[:12]
        conn.execute(
            """INSERT INTO analysis_sessions (id, dataset_id, analysis_type, config_json, result_json, status)
               VALUES (?, ?, 'custom', ?, ?, 'done')""",
            (session_id, body['dataset_id'], json.dumps(body, ensure_ascii=False),
             json.dumps({'success': True}, ensure_ascii=False))
        )
        conn.commit()

        return jsonify({'success': True, 'data': {'session_id': session_id, **result}})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@analysis_bp.route('/cross-analyze', methods=['POST'])
def cross_analyze():
    """多维度交叉分析：自定义维度分组 + 指标聚合 + 可视化图表"""
    body = request.get_json()
    if not body:
        return jsonify({'success': False, 'error': '缺少请求参数'}), 400

    required_fields = ['dataset_id', 'group_by_cols', 'value_col']
    for field in required_fields:
        if field not in body:
            return jsonify({'success': False, 'error': f'缺少必要参数: {field}'}), 400

    group_by_cols = body['group_by_cols']
    if not isinstance(group_by_cols, list) or len(group_by_cols) == 0:
        return jsonify({'success': False, 'error': 'group_by_cols 必须是非空数组'}), 400
    if len(group_by_cols) > 3:
        return jsonify({'success': False, 'error': '维度列最多选择3个'}), 400

    agg_func = body.get('agg_func', 'sum')
    chart_type = body.get('chart_type', 'bar')
    top_n = body.get('top_n', 20)

    conn = get_connection()
    try:
        dataset, df = _load_dataset(conn, body['dataset_id'])
        if dataset is None:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        # 执行交叉分析
        result = _engine.cross_analyze(
            df, group_by_cols, body['value_col'],
            agg_func=agg_func, top_n=top_n
        )

        if 'error' in result:
            return jsonify({'success': False, 'error': result['error']}), 400

        # 生成可视化图表
        chart_path = None
        try:
            from core.visualizer import Visualizer
            viz = Visualizer()

            result_table = result['result_table']
            result_col_name = result_table['columns'][-1]

            # 构建图表数据
            chart_data = _build_chart_data(result_table, group_by_cols, result_col_name, chart_type)

            if chart_type == 'bar':
                chart_path = viz.bar_chart(chart_data, {
                    'title': f'{result_col_name} 按 {"-".join(group_by_cols)} 分组对比',
                    'x_label': '分组' if len(group_by_cols) == 1 else '维度组合',
                    'y_label': result_col_name,
                    'width': max(10, len(result_table['rows']) * 0.4),
                    'height': 6,
                })
            elif chart_type == 'pie':
                chart_path = viz.pie_chart(chart_data, {
                    'title': f'{result_col_name} 占比分布',
                })
            elif chart_type == 'horizontal_bar':
                chart_path = viz.barh_chart(chart_data, {
                    'title': f'{result_col_name} 按 {"-".join(group_by_cols)} 对比',
                    'x_label': result_col_name,
                    'y_label': '分组',
                    'width': 10,
                    'height': max(6, len(result_table['rows']) * 0.35),
                })
        except Exception as viz_err:
            # 图表生成失败不应该阻止分析结果返回
            chart_path = None

        result['chart_path'] = chart_path

        # 保存分析会话
        session_id = str(uuid.uuid4()).replace('-', '')[:12]
        conn.execute(
            """INSERT INTO analysis_sessions (id, dataset_id, analysis_type, config_json, result_json, chart_paths, status)
               VALUES (?, ?, 'cross', ?, ?, ?, 'done')""",
            (session_id, body['dataset_id'],
             json.dumps(body, ensure_ascii=False),
             json.dumps({k: v for k, v in result.items() if k != 'result_table'}, ensure_ascii=False),
             json.dumps([chart_path] if chart_path else [], ensure_ascii=False))
        )
        conn.commit()

        return jsonify({'success': True, 'data': {
            'session_id': session_id,
            **result,
        }})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


def _build_chart_data(result_table, group_by_cols, value_col_name, chart_type):
    """根据分析结果构建图表所需数据格式"""
    columns = result_table['columns']
    rows = result_table['rows']
    value_idx = columns.index(value_col_name) if value_col_name in columns else -1

    if value_idx < 0:
        return {}

    # 构建标签：用所有维度列拼接
    dim_indices = [i for i, c in enumerate(columns) if c != value_col_name]
    labels = []
    values = []
    for row in rows:
        label = '-'.join(str(row[i]) for i in dim_indices)
        labels.append(label)
        values.append(row[value_idx])

    if chart_type in ('bar', 'horizontal_bar'):
        return {'x': labels, 'y': values}
    elif chart_type == 'pie':
        return {'labels': labels, 'values': values}

    return {'x': labels, 'y': values}


@analysis_bp.route('/sessions', methods=['GET'])
def list_sessions():
    """列出分析会话历史"""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM analysis_sessions ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
        return jsonify({'success': True, 'data': [dict(r) for r in rows]})
    finally:
        conn.close()
