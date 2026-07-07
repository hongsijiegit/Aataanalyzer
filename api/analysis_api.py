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
