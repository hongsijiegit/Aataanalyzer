"""
数据导入 API - Excel/CSV 导入、预览、数据集管理
"""
from flask import Blueprint, request, jsonify
from models.database import get_connection
from core.data_importer import DataImporter

import_bp = Blueprint('import', __name__)
_importer = DataImporter()


@import_bp.route('/excel/<file_id>', methods=['POST'])
def import_excel(file_id):
    """导入 Excel 文件"""
    conn = get_connection()
    try:
        # 验证文件存在
        file_row = conn.execute(
            "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
        ).fetchone()
        if not file_row:
            return jsonify({'success': False, 'error': '文件不存在'}), 404

        body = request.get_json(silent=True) or {}
        sheet_names = body.get('sheet_names', None)

        result = _importer.import_excel(file_row['stored_path'], file_id, sheet_names)

        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@import_bp.route('/csv/<file_id>', methods=['POST'])
def import_csv(file_id):
    """导入 CSV 文件"""
    conn = get_connection()
    try:
        file_row = conn.execute(
            "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
        ).fetchone()
        if not file_row:
            return jsonify({'success': False, 'error': '文件不存在'}), 404

        body = request.get_json(silent=True) or {}
        delimiter = body.get('delimiter', ',')
        encoding = body.get('encoding', 'auto')
        has_header = body.get('has_header', True)

        result = _importer.import_csv(
            file_row['stored_path'], file_id,
            delimiter=delimiter, encoding=encoding, has_header=has_header
        )

        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@import_bp.route('/preview/<file_id>', methods=['GET'])
def preview_file(file_id):
    """预览文件内容（导入前）"""
    conn = get_connection()
    try:
        file_row = conn.execute(
            "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
        ).fetchone()
        if not file_row:
            return jsonify({'success': False, 'error': '文件不存在'}), 404

        rows = request.args.get('rows', 100, type=int)
        preview_data = _importer.preview_file(
            file_row['stored_path'], file_row['file_type'], rows
        )

        return jsonify({'success': True, 'data': preview_data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@import_bp.route('/datasets', methods=['GET'])
def list_datasets():
    """列出所有已导入的数据集"""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM imported_datasets ORDER BY created_at DESC"
        ).fetchall()
        return jsonify({'success': True, 'data': [dict(r) for r in rows]})
    finally:
        conn.close()


@import_bp.route('/datasets/<int:dataset_id>', methods=['GET'])
def get_dataset(dataset_id):
    """获取数据集详情"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM imported_datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        dataset = dict(row)
        # 获取前100行数据
        preview = _importer.get_dataset_preview(row['table_name'], 100)
        dataset['preview'] = preview

        return jsonify({'success': True, 'data': dataset})
    finally:
        conn.close()


@import_bp.route('/datasets/<int:dataset_id>/columns', methods=['GET'])
def get_dataset_columns(dataset_id):
    """获取数据集的列信息（含数据类型）"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM imported_datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        import pandas as pd
        df = pd.read_sql_query(f"SELECT * FROM \"{row['table_name']}\"", conn)

        columns_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            col_info = {
                'name': col,
                'dtype': dtype,
                'is_numeric': bool(df[col].dtype in ('float64', 'int64', 'float32', 'int32')),
                'is_date': bool('datetime' in dtype.lower()),
                'null_count': int(df[col].isnull().sum()),
                'null_pct': round(float(df[col].isnull().sum() / len(df) * 100), 2),
                'unique_count': int(df[col].nunique()),
                'sample_values': [str(v) for v in df[col].dropna().head(5).tolist()],
            }
            columns_info.append(col_info)

        return jsonify({'success': True, 'data': {
            'columns': columns_info,
            'total_rows': len(df),
            'total_cols': len(df.columns),
        }})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        conn.close()


@import_bp.route('/datasets/<int:dataset_id>/data', methods=['GET'])
def get_dataset_data(dataset_id):
    """获取数据集完整数据（分页）"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM imported_datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 500, type=int)

        data = _importer.get_dataset_paginated(row['table_name'], page, page_size)

        return jsonify({'success': True, 'data': data})
    finally:
        conn.close()


@import_bp.route('/datasets/<int:dataset_id>', methods=['DELETE'])
def delete_dataset(dataset_id):
    """删除数据集"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM imported_datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if not row:
            return jsonify({'success': False, 'error': '数据集不存在'}), 404

        # 删除动态数据表
        conn.execute(f"DROP TABLE IF EXISTS \"{row['table_name']}\"")
        # 删除记录
        conn.execute("DELETE FROM imported_datasets WHERE id = ?", (dataset_id,))
        conn.commit()

        return jsonify({'success': True, 'data': {'message': '数据集已删除'}})
    finally:
        conn.close()
