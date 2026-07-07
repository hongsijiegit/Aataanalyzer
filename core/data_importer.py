"""
数据导入器 - Excel/CSV 解析、预览、数据库导入
"""
import os
import uuid
import json
import pandas as pd
from models.database import get_connection


class DataImporter:
    """数据导入器：解析 Excel/CSV 文件，导入 SQLite"""

    # CSV 编码检测顺序（中文优先）
    ENCODINGS = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'latin-1', 'utf-16']

    @staticmethod
    def detect_csv_encoding(file_path):
        """自动检测 CSV 文件编码"""
        for enc in DataImporter.ENCODINGS:
            try:
                with open(file_path, 'r', encoding=enc) as f:
                    f.read(1024 * 1024)  # 读取 1MB 测试
                return enc
            except (UnicodeDecodeError, UnicodeError):
                continue
        return 'utf-8'  # 默认回退

    @staticmethod
    def infer_column_types(df):
        """推断 DataFrame 列类型"""
        info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            if 'int' in dtype:
                py_type = 'integer'
            elif 'float' in dtype:
                py_type = 'float'
            elif 'datetime' in dtype:
                py_type = 'datetime'
            else:
                py_type = 'text'
            info.append({
                'name': col,
                'dtype': dtype,
                'type': py_type,
                'null_count': int(df[col].isnull().sum()),
                'unique_count': int(df[col].nunique()),
            })
        return info

    def preview_file(self, file_path, file_type, max_rows=100):
        """预览文件内容"""
        if file_type in ('xlsx', 'xls'):
            xl = pd.ExcelFile(file_path)
            sheets = {}
            for sheet in xl.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet, nrows=max_rows)
                sheets[sheet] = {
                    'columns': df.columns.tolist(),
                    'rows': df.fillna('').head(max_rows).values.tolist(),
                    'row_count_preview': len(df),
                }
            return {
                'type': 'excel',
                'sheet_names': xl.sheet_names,
                'sheets': sheets,
            }

        elif file_type == 'csv':
            encoding = self.detect_csv_encoding(file_path)
            df = pd.read_csv(file_path, encoding=encoding, nrows=max_rows)
            return {
                'type': 'csv',
                'encoding': encoding,
                'columns': df.columns.tolist(),
                'rows': df.fillna('').head(max_rows).values.tolist(),
                'row_count_preview': len(df),
            }

        return {'type': 'unknown'}

    def import_excel(self, file_path, file_id, sheet_names=None):
        """导入 Excel 文件到 SQLite"""
        xl = pd.ExcelFile(file_path)
        sheets_to_import = sheet_names or xl.sheet_names

        datasets = []
        for sheet in sheets_to_import:
            if sheet not in xl.sheet_names:
                continue

            df = pd.read_excel(file_path, sheet_name=sheet)
            dataset_info = self._save_dataframe(df, file_id, sheet, file_path)
            datasets.append(dataset_info)

        return {
            'file_id': file_id,
            'datasets': datasets,
            'total_sheets': len(datasets),
        }

    def import_csv(self, file_path, file_id, delimiter=',', encoding='auto', has_header=True):
        """导入 CSV 文件到 SQLite"""
        if encoding == 'auto':
            encoding = self.detect_csv_encoding(file_path)

        header = 0 if has_header else None
        df = pd.read_csv(file_path, delimiter=delimiter, encoding=encoding, header=header)

        if not has_header:
            df.columns = [f"Column_{i+1}" for i in range(len(df.columns))]

        dataset_info = self._save_dataframe(df, file_id, None, file_path)

        return {
            'file_id': file_id,
            'datasets': [dataset_info],
            'encoding_used': encoding,
        }

    def _save_dataframe(self, df, file_id, sheet_name, source_path):
        """将 DataFrame 存入 SQLite 动态表"""
        table_name = f"ds_{str(uuid.uuid4()).replace('-', '')[:10]}"
        base_name = os.path.splitext(os.path.basename(source_path))[0]

        # 清理列名（移除特殊字符）
        df.columns = [str(c).strip().replace(' ', '_').replace('\n', '_') for c in df.columns]

        conn = get_connection()
        try:
            # 创建动态表
            df.to_sql(table_name, conn, if_exists='replace', index=False)

            row_count, col_count = df.shape
            columns_info = json.dumps(self.infer_column_types(df), ensure_ascii=False)

            display_name = f"{base_name}" + (f" - {sheet_name}" if sheet_name else "")

            conn.execute(
                """INSERT INTO imported_datasets
                   (file_id, table_name, sheet_name, display_name, row_count, col_count, columns_info)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (file_id, table_name, sheet_name, display_name, row_count, col_count, columns_info)
            )
            conn.commit()

            return {
                'table_name': table_name,
                'sheet_name': sheet_name,
                'display_name': display_name,
                'row_count': row_count,
                'col_count': col_count,
                'columns': self.infer_column_types(df),
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def get_dataset_preview(table_name, max_rows=100):
        """获取数据集预览"""
        conn = get_connection()
        try:
            df = pd.read_sql_query(f"SELECT * FROM \"{table_name}\" LIMIT ?", conn, params=(max_rows,))
            return {
                'columns': df.columns.tolist(),
                'rows': df.fillna('').values.tolist(),
                'row_count_preview': len(df),
            }
        finally:
            conn.close()

    @staticmethod
    def get_dataset_paginated(table_name, page=1, page_size=500):
        """分页获取数据集"""
        conn = get_connection()
        try:
            total = conn.execute(f"SELECT COUNT(*) FROM \"{table_name}\"").fetchone()[0]
            offset = (page - 1) * page_size
            df = pd.read_sql_query(
                f"SELECT * FROM \"{table_name}\" LIMIT ? OFFSET ?",
                conn, params=(page_size, offset)
            )
            return {
                'columns': df.columns.tolist(),
                'rows': df.fillna('').values.tolist(),
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size,
            }
        finally:
            conn.close()
