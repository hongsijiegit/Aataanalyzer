"""
图表数据提取器 - 从 PDF 和 Word 中提取图表背后的数据
三种策略：Word原生图表解析 / PDF矢量路径分析 / 光栅图图像处理
"""
import os
import json
import pandas as pd
from models.database import get_connection


class ChartExtractor:
    """图表数据提取器"""

    def extract_from_docx(self, docx_path, output_path, task_id=None):
        """
        从 Word 文档提取图表数据

        Returns:
            dict: 提取结果摘要
        """
        charts = []

        # 方法1: 提取 Word 原生图表
        try:
            native_charts = self._extract_docx_native_charts(docx_path)
            charts.extend(native_charts)
        except Exception as e:
            pass

        # 方法2: 提取文档中的图片（用于后续分析）
        try:
            image_charts = self._extract_docx_chart_images(docx_path)
            charts.extend(image_charts)
        except Exception:
            pass

        # 导出到 Excel
        if charts:
            self._charts_to_excel(charts, output_path)
        else:
            df = pd.DataFrame({'提示': ['未检测到可提取数据的图表']})
            df.to_excel(output_path, index=False)

        if task_id:
            self._save_chart_records(task_id, charts)

        return {
            'output_path': output_path,
            'chart_count': len(charts),
            'charts': [
                {
                    'index': c.get('index', i),
                    'chart_type': c.get('chart_type', 'unknown'),
                    'extraction_method': c.get('method', 'unknown'),
                    'confidence': c.get('confidence', 0),
                }
                for i, c in enumerate(charts)
            ],
        }

    def extract_from_pdf(self, pdf_path, output_path, task_id=None):
        """
        从 PDF 提取图表数据

        Returns:
            dict: 提取结果摘要
        """
        charts = []

        # 方法1: 矢量路径分析
        try:
            vector_charts = self._extract_pdf_vector_charts(pdf_path)
            charts.extend(vector_charts)
        except Exception:
            pass

        # 导出
        if charts:
            self._charts_to_excel(charts, output_path)
        else:
            df = pd.DataFrame({'提示': ['未检测到可提取数据的图表。PDF中的矢量图表可尝试提取，光栅图片图表请使用专业OCR工具。']})
            df.to_excel(output_path, index=False)

        if task_id:
            self._save_chart_records(task_id, charts)

        return {
            'output_path': output_path,
            'chart_count': len(charts),
            'charts': [
                {
                    'index': c.get('index', i),
                    'chart_type': c.get('chart_type', 'unknown'),
                    'extraction_method': c.get('method', 'unknown'),
                    'confidence': c.get('confidence', 0),
                }
                for i, c in enumerate(charts)
            ],
        }

    # ===== Word 原生图表提取 =====

    def _extract_docx_native_charts(self, docx_path):
        """提取 Word 文档中嵌入的原生图表数据"""
        from docx import Document
        from lxml import etree

        charts = []
        try:
            doc = Document(docx_path)
            doc_part = doc.part

            for rel_id, rel in doc_part.rels.items():
                if "chart" not in rel.reltype:
                    continue

                try:
                    chart_part = rel.target_part
                    chart_xml = chart_part.blob
                    tree = etree.fromstring(chart_xml)

                    ns = {
                        'c': 'http://schemas.openxmlformats.org/drawingml/2006/chart',
                        'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
                    }

                    # 检测图表类型
                    chart_type = self._detect_chart_type(tree, ns)

                    # 提取系列数据
                    series_list = tree.findall('.//c:ser', ns)
                    chart_data = {'series': [], 'categories': []}

                    for ser in series_list:
                        # 系列名称
                        name_el = ser.find('.//c:tx//c:v', ns)
                        name = name_el.text if name_el is not None else f"Series_{len(chart_data['series'])+1}"

                        # 数据值
                        values = []
                        for val_el in ser.findall('.//c:val//c:numRef//c:numCache//c:pt', ns):
                            v = val_el.find('c:v', ns)
                            if v is not None and v.text:
                                try:
                                    values.append(float(v.text))
                                except ValueError:
                                    values.append(v.text)

                        if values:
                            chart_data['series'].append({
                                'name': name,
                                'values': values,
                            })

                    # 类别标签
                    cat_els = tree.findall('.//c:cat//c:strRef//c:strCache//c:pt', ns)
                    for cat_el in cat_els:
                        v = cat_el.find('c:v', ns)
                        if v is not None:
                            chart_data['categories'].append(v.text)

                    if chart_data['series'] or chart_data['categories']:
                        charts.append({
                            'index': len(charts),
                            'page': None,
                            'chart_type': chart_type,
                            'data': chart_data,
                            'method': 'native_chart_xml',
                            'confidence': 0.90,
                        })
                except Exception:
                    continue

        except Exception:
            pass

        return charts

    def _detect_chart_type(self, tree, ns):
        """检测图表类型"""
        type_mapping = {
            'barChart': 'bar',
            'bar3DChart': 'bar',
            'lineChart': 'line',
            'line3DChart': 'line',
            'pieChart': 'pie',
            'pie3DChart': 'pie',
            'areaChart': 'area',
            'scatterChart': 'scatter',
            'radarChart': 'radar',
            'doughnutChart': 'doughnut',
        }
        for tag, chart_type in type_mapping.items():
            if tree.find(f'.//c:plotArea//c:{tag}', ns) is not None:
                return chart_type
        return 'unknown'

    def _extract_docx_chart_images(self, docx_path):
        """提取 Word 文档中的图表图片（标记为光栅，不做数据提取）"""
        from docx import Document

        charts = []
        try:
            doc = Document(docx_path)
            doc_part = doc.part

            for rel in doc_part.rels.values():
                if "image" in rel.reltype:
                    charts.append({
                        'index': len(charts),
                        'page': None,
                        'chart_type': 'image',
                        'data': {'note': '光栅图片图表，无法自动提取数据。建议使用专业OCR工具或手动录入。'},
                        'method': 'raster_image',
                        'confidence': 0.0,
                    })
        except Exception:
            pass

        return charts

    # ===== PDF 矢量图表提取 =====

    def _extract_pdf_vector_charts(self, pdf_path):
        """提取 PDF 中的矢量图表数据"""
        import fitz

        charts = []
        try:
            doc = fitz.open(pdf_path)

            for page_num, page in enumerate(doc):
                drawings = page.get_drawings()

                # 收集绘图元素
                rects = []
                lines = []
                curves = []

                for drawing in drawings:
                    for item in drawing.get('items', []):
                        if item[0] == 're':  # 矩形 → 可能是柱状图
                            rects.append(item)
                        elif item[0] == 'l':  # 直线 → 可能是坐标轴
                            lines.append(item)
                        elif item[0] == 'c':  # 曲线 → 可能是折线图
                            curves.append(item)

                # 简单检测：如果有柱状图元素
                if rects and len(rects) >= 3:
                    # 尝试提取柱状图数据
                    bar_data = self._extract_bar_from_rects(rects, page.rect)
                    if bar_data:
                        charts.append({
                            'index': len(charts),
                            'page': page_num + 1,
                            'chart_type': 'bar',
                            'data': bar_data,
                            'method': 'vector_rect_analysis',
                            'confidence': 0.50,
                        })

            doc.close()
        except Exception:
            pass

        return charts

    def _extract_bar_from_rects(self, rects, page_rect):
        """从矩形元素集合中提取柱状图数据"""
        if not rects:
            return None

        # 矩形格式: ('re', rect_bbox)
        # rect_bbox 可能是 (x0, y0, x1, y1) 或 Rect 对象
        heights = []
        for rect in rects:
            try:
                bbox = rect[1]
                if hasattr(bbox, 'height'):
                    h = bbox.height
                elif hasattr(bbox, 'y1') and hasattr(bbox, 'y0'):
                    h = abs(bbox.y1 - bbox.y0)
                elif len(bbox) >= 4:
                    h = abs(float(bbox[3]) - float(bbox[1]))
                else:
                    continue
                heights.append(h)
            except (TypeError, IndexError, ValueError):
                continue

        if not heights:
            return None

        # 归一化为简单数值
        max_h = max(heights)
        if max_h <= 0:
            return None

        normalized = [round(h / max_h * 100, 1) for h in heights]

        return {
            'series': [{
                'name': '柱状图系列1',
                'values': normalized,
            }],
            'categories': [f'类别{i+1}' for i in range(len(normalized))],
            'note': '基于PDF矢量矩形高度提取的近似数据，可能不精确。',
        }

    # ===== 通用工具 =====

    def _charts_to_excel(self, charts, output_path):
        """将提取的图表数据保存为 Excel"""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            sheet_count = 0

            for chart in charts:
                data = chart.get('data', {})
                if not data:
                    continue

                series_list = data.get('series', [])
                categories = data.get('categories', [])

                # 每个图表创建一个 sheet
                for ser in series_list:
                    if not ser.get('values'):
                        continue

                    sheet_name = f"Chart_{sheet_count+1}"[:31]
                    rows = []

                    # 构建表格：类别 | 系列值
                    values = ser['values']
                    if categories and len(categories) == len(values):
                        rows = list(zip(categories, values))
                        df = pd.DataFrame(rows, columns=['类别', ser.get('name', '值')])
                    else:
                        df = pd.DataFrame({
                            '索引': range(1, len(values) + 1),
                            ser.get('name', '值'): values,
                        })

                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    sheet_count += 1

                # 如果有备注，添加说明 sheet
                if 'note' in data:
                    note_df = pd.DataFrame({'说明': [data['note']]})
                    note_df.to_excel(writer, sheet_name=f"Chart_{sheet_count+1}_说明"[:31], index=False)
                    sheet_count += 1

    def _save_chart_records(self, task_id, charts):
        """保存图表提取记录到数据库"""
        conn = get_connection()
        try:
            for i, chart in enumerate(charts):
                data = chart.get('data', {})
                conn.execute(
                    """INSERT INTO extracted_chart_data
                       (task_id, chart_index, page_number, chart_type,
                        extraction_method, confidence, preview_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        task_id, i, chart.get('page'),
                        chart.get('chart_type', 'unknown'),
                        chart.get('method', 'unknown'),
                        chart.get('confidence', 0),
                        json.dumps(data, ensure_ascii=False),
                    )
                )
            conn.commit()
        finally:
            conn.close()
