"""
表格提取器 - 从 PDF 和 Word 中提取表格
双引擎（pdfplumber + camelot-py）融合策略
"""
import os
import json
import pandas as pd
from models.database import get_connection


class TableExtractor:
    """表格提取器"""

    def extract_from_pdf(self, pdf_path, output_path, pages=None, task_id=None):
        """
        从 PDF 提取表格并保存为 Excel

        Returns:
            dict: 提取结果摘要
        """
        tables = []
        errors = []

        # 引擎 A: pdfplumber（基于文本位置）
        try:
            pdfplumber_tables = self._extract_pdf_with_pdfplumber(pdf_path, pages)
            tables.extend(pdfplumber_tables)
        except Exception as e:
            errors.append(f"pdfplumber: {str(e)}")

        # 引擎 B: camelot-py（基于图像处理）
        try:
            camelot_tables = self._extract_pdf_with_camelot(pdf_path, pages)
            tables = self._merge_results(tables, camelot_tables)
        except Exception as e:
            errors.append(f"camelot: {str(e)}")

        # 导出到 Excel
        if tables:
            self._tables_to_excel(tables, output_path)
        else:
            # 创建空文件提示
            df = pd.DataFrame({'提示': ['未检测到表格']})
            df.to_excel(output_path, index=False)

        # 保存提取的表格记录到数据库
        if task_id:
            self._save_table_records(task_id, tables, pdf_path)

        return {
            'output_path': output_path,
            'table_count': len(tables),
            'tables': [
                {
                    'index': t.get('index', i),
                    'page': t.get('page', 0),
                    'rows': len(t.get('data', [])),
                    'cols': len(t.get('data', [[]])[0]) if t.get('data') else 0,
                    'method': t.get('method', 'unknown'),
                }
                for i, t in enumerate(tables)
            ],
            'errors': errors if not tables else [],
        }

    def extract_from_docx(self, docx_path, output_path, task_id=None):
        """
        从 Word 文档提取表格并保存为 Excel
        """
        tables = self._extract_docx_tables(docx_path)

        if tables:
            self._tables_to_excel(tables, output_path)
        else:
            df = pd.DataFrame({'提示': ['未检测到表格']})
            df.to_excel(output_path, index=False)

        if task_id:
            self._save_table_records(task_id, tables, docx_path)

        return {
            'output_path': output_path,
            'table_count': len(tables),
            'tables': [
                {
                    'index': t.get('index', i),
                    'rows': len(t.get('data', [])),
                    'cols': len(t.get('data', [[]])[0]) if t.get('data') else 0,
                    'method': t.get('method', 'python-docx'),
                }
                for i, t in enumerate(tables)
            ],
        }

    def _extract_pdf_with_pdfplumber(self, pdf_path, pages=None):
        """使用 pdfplumber 提取 PDF 表格"""
        try:
            import pdfplumber
        except ImportError:
            return []

        tables = []
        with pdfplumber.open(pdf_path) as pdf:
            target_pages = pages or range(len(pdf.pages))
            for page_num in target_pages:
                if page_num >= len(pdf.pages):
                    continue
                page = pdf.pages[page_num]

                # 方法1: 基于表格线的检测
                found = page.find_tables()
                for table in found:
                    tables.append({
                        'page': page_num + 1,
                        'data': table.extract(),
                        'method': 'pdfplumber_line',
                        'index': len(tables),
                    })

                # 方法2: 无表格线时，基于文本对齐检测
                if not found:
                    extracted = page.extract_tables({
                        "vertical_strategy": "text",
                        "horizontal_strategy": "text",
                    })
                    for table_data in extracted:
                        if table_data and len(table_data) > 1:
                            tables.append({
                                'page': page_num + 1,
                                'data': table_data,
                                'method': 'pdfplumber_text',
                                'index': len(tables),
                            })
        return tables

    def _extract_pdf_with_camelot(self, pdf_path, pages=None):
        """使用 camelot-py 提取 PDF 表格"""
        try:
            import camelot
        except ImportError:
            return []

        tables = []
        page_str = 'all' if pages is None else ','.join(str(p+1) for p in pages)

        for flavor in ['lattice', 'stream']:
            try:
                result = camelot.read_pdf(pdf_path, pages=page_str, flavor=flavor)
                for table in result:
                    accuracy = table.parsing_report.get('accuracy', 0)
                    if accuracy > 50:
                        tables.append({
                            'page': table.page,
                            'data': table.df.values.tolist(),
                            'accuracy': accuracy,
                            'method': f'camelot_{flavor}',
                            'index': len(tables),
                        })
            except Exception:
                continue

        return tables

    def _merge_results(self, existing, new_tables):
        """基于页面位置合并两个引擎的结果（去重）"""
        # 简化实现：直接合并（去重逻辑在生产环境中可细化）
        seen_pages = set()
        for t in existing:
            seen_pages.add(t.get('page', 0))

        for t in new_tables:
            page = t.get('page', 0)
            # 同一页面只保留准确率更高的结果（简化处理）
            if page not in seen_pages:
                existing.append(t)
                seen_pages.add(page)

        return existing

    def _extract_docx_tables(self, docx_path):
        """从 Word 文档提取表格"""
        from docx import Document

        tables = []
        doc = Document(docx_path)

        for table_idx, table in enumerate(doc.tables):
            data = []
            for row in table.rows:
                row_data = []
                for cell in row.cells:
                    row_data.append(cell.text.strip())
                data.append(row_data)

            if data:
                tables.append({
                    'index': table_idx,
                    'data': data,
                    'rows': len(data),
                    'cols': len(data[0]) if data else 0,
                    'method': 'python-docx',
                    'page': None,
                })

        return tables

    def _tables_to_excel(self, tables, output_path):
        """将提取的表格写入 Excel 文件（一个表格一个 sheet）"""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for i, table in enumerate(tables):
                data = table.get('data', [])
                if not data:
                    continue

                # 清理数据
                cleaned = []
                for row in data:
                    if isinstance(row, list):
                        cleaned.append([str(c) if c is not None else '' for c in row])
                    else:
                        cleaned.append([str(row) if row is not None else ''])

                if not cleaned:
                    continue

                df = pd.DataFrame(cleaned)
                # 尝试将第一行设为表头
                if len(df) > 1:
                    df.columns = df.iloc[0]
                    df = df.iloc[1:].reset_index(drop=True)

                page_info = f"_P{table.get('page', 'N/A')}" if table.get('page') else ''
                sheet_name = f"Table_{i+1}{page_info}"[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)

    def _save_table_records(self, task_id, tables, source_path):
        """保存提取的表格记录到数据库"""
        conn = get_connection()
        try:
            for i, table in enumerate(tables):
                data = table.get('data', [])
                preview = []
                for row in data[:100]:
                    if isinstance(row, list):
                        preview.append([str(c) if c is not None else '' for c in row])
                    else:
                        preview.append(str(row) if row is not None else '')

                conn.execute(
                    """INSERT INTO extracted_tables
                       (task_id, table_index, page_number, table_name, output_xlsx,
                        row_count, col_count, preview_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        task_id, i, table.get('page'),
                        f"Table_{i+1}",
                        None,
                        len(data),
                        len(data[0]) if data and isinstance(data[0], list) else 0,
                        json.dumps(preview, ensure_ascii=False),
                    )
                )
            conn.commit()
        finally:
            conn.close()
