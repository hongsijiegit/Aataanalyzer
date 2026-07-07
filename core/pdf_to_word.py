"""
PDF 转 Word 引擎
三层架构：文本提取(PyMuPDF) → 布局重建 → Word生成(python-docx)
"""
import os
import io
import fitz  # PyMuPDF
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


# 中文字体名映射表
CN_FONT_MAP = {
    'SimSun': '宋体',
    'SimHei': '黑体',
    'KaiTi': '楷体',
    'FangSong': '仿宋',
    'STSong': '华文宋体',
    'STHeiti': '华文黑体',
    'STKaiti': '华文楷体',
    'STFangsong': '华文仿宋',
    'Microsoft YaHei': '微软雅黑',
    'Microsoft JhengHei': '微软正黑体',
    'Noto Sans CJK SC': '思源黑体',
    'Noto Serif CJK SC': '思源宋体',
    'DengXian': '等线',
}

# 已知中文字体的前缀（用于识别嵌入子集字体）
CN_FONT_PREFIXES = [
    'ABCDEF+', 'BCDDEE+', 'CDEFGH+', 'DEFGHI+', 'EFGHIJ+',
    'FGHIJK+', 'GHIJKL+', 'HIJKLM+', 'IJKLMN+', 'JKLMNO+',
]


def _clean_font_name(font_name):
    """清理字体名：去除嵌入子集前缀"""
    if not font_name:
        return '宋体'
    for prefix in CN_FONT_PREFIXES:
        if font_name.upper().startswith(prefix):
            font_name = font_name[len(prefix):]
            break
    return CN_FONT_MAP.get(font_name, font_name)


def _has_cjk(text):
    """检测文本是否包含 CJK 字符"""
    if not text:
        return False
    for ch in text:
        cp = ord(ch)
        if (0x4E00 <= cp <= 0x9FFF or
            0x3400 <= cp <= 0x4DBF or
            0x3000 <= cp <= 0x303F or
            0xFF00 <= cp <= 0xFFEF or
            0x3040 <= cp <= 0x309F or
            0x30A0 <= cp <= 0x30FF):
            return True
    return False


def cluster_chars_to_words(chars, gap_threshold=0.3):
    """基于字符间距将字符聚合成词/短语"""
    if not chars:
        return []
    words = []
    current_word = [chars[0]]
    for char in chars[1:]:
        prev = current_word[-1]
        gap = char['x0'] - prev['x1']
        avg_size = (prev.get('size', 12) + char.get('size', 12)) / 2
        if gap > avg_size * gap_threshold:
            words.append(current_word)
            current_word = [char]
        else:
            current_word.append(char)
    words.append(current_word)
    return words


def cluster_words_to_lines(words, y_tolerance=2.0):
    """基于 y 坐标将词聚合成行"""
    if not words:
        return []
    lines = []
    current_line = [words[0]]
    for word in words[1:]:
        prev_mid_y = sum(w.get('y0', 0) + w.get('y1', 0) for w in current_line) / (2 * len(current_line))
        curr_mid_y = (word.get('y0', 0) + word.get('y1', 0)) / 2
        if abs(curr_mid_y - prev_mid_y) > y_tolerance * (word.get('size', 12)):
            lines.append(current_line)
            current_line = [word]
        else:
            current_line.append(word)
    lines.append(current_line)
    return lines


class PdfToWordConverter:
    """PDF 到 Word 文档转换器"""

    def __init__(self):
        self._progress = 0.0

    def convert(self, pdf_path, output_path, preserve_layout=True):
        """
        将 PDF 转换为 Word 文档

        Args:
            pdf_path: PDF 文件路径
            output_path: 输出 Word 文件路径
            preserve_layout: 是否尽量保持原始布局

        Returns:
            dict: 转换结果摘要
        """
        doc = Document()

        # 设置默认样式
        style = doc.styles['Normal']
        style.font.name = '宋体'
        style.font.size = Pt(10.5)
        style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

        pdf = fitz.open(pdf_path)
        total_pages = len(pdf)
        total_text_blocks = 0
        total_image_blocks = 0

        for page_num, page in enumerate(pdf):
            self._progress = page_num / max(total_pages, 1)
            blocks = page.get_text("dict")["blocks"]

            for block in blocks:
                if block['type'] == 0:  # 文本块
                    self._add_text_block(doc, block, preserve_layout)
                    total_text_blocks += 1
                elif block['type'] == 1:  # 图片块
                    self._add_image_block(doc, block)
                    total_image_blocks += 1

            # 页面间添加分页符
            if page_num < total_pages - 1:
                doc.add_page_break()

        pdf.close()
        doc.save(output_path)

        self._progress = 1.0

        return {
            'output_path': output_path,
            'total_pages': total_pages,
            'text_blocks': total_text_blocks,
            'image_blocks': total_image_blocks,
        }

    def _add_text_block(self, doc, block, preserve_layout):
        """添加文本块到 Word 文档"""
        if 'lines' not in block:
            return

        for line in block['lines']:
            spans = line.get('spans', [])
            if not spans:
                continue

            # 检测是否为标题行（基于字体大小和样式）
            is_heading = False
            if spans:
                font_size = spans[0].get('size', 10.5)
                font_flags = spans[0].get('flags', 0)
                is_bold = bool(font_flags & 2)
                if font_size >= 16 or (font_size >= 14 and is_bold):
                    is_heading = True

            if is_heading:
                p = doc.add_heading(level=min(1 + int(font_size > 18), 3))
            else:
                p = doc.add_paragraph()

            # 设置段落格式
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)

            for span in spans:
                text = span.get('text', '')
                if not text.strip():
                    continue

                font_size = span.get('size', 10.5)
                font_name = _clean_font_name(span.get('font', '宋体'))
                font_flags = span.get('flags', 0)

                run = p.add_run(text)
                run.font.size = Pt(font_size)

                # 设置字体
                if _has_cjk(text):
                    run.font.name = font_name
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
                else:
                    run.font.name = font_name

                # 字体样式
                if font_flags & 2:
                    run.bold = True
                if font_flags & 4:
                    run.italic = True

                # 颜色
                color_val = span.get('color', 0)
                if color_val:
                    color_hex = f"{color_val:06X}"
                    r = int(color_hex[0:2], 16)
                    g = int(color_hex[2:4], 16)
                    b = int(color_hex[4:6], 16)
                    if (r, g, b) != (0, 0, 0):
                        run.font.color.rgb = RGBColor(r, g, b)

    def _add_image_block(self, doc, block):
        """添加图片块到 Word 文档"""
        if 'image' in block:
            try:
                image_bytes = block['image']
                image_stream = io.BytesIO(image_bytes)
                # 限制图片宽度
                doc.add_picture(image_stream, width=Inches(5.5))
                # 添加一行居中说明
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run('[图片]')
                run.font.size = Pt(8)
                run.font.color.rgb = RGBColor(128, 128, 128)
            except Exception:
                pass

    def extract_text(self, pdf_path):
        """提取 PDF 的纯文本内容"""
        doc = fitz.open(pdf_path)
        all_text = []
        for page in doc:
            all_text.append(page.get_text())
        doc.close()
        return '\n'.join(all_text)

    @property
    def progress(self):
        return self._progress
