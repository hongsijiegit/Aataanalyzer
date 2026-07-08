"""
可视化引擎 - Matplotlib/Seaborn 服务端图表生成
"""
import os
import uuid
import matplotlib
matplotlib.use('Agg')  # 非交互后端，不依赖 GUI

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import seaborn as sns
import pandas as pd
import numpy as np
from datetime import datetime
from config import CACHE_DIR, CHART_DPI, CHART_DEFAULT_WIDTH, CHART_DEFAULT_HEIGHT, FONTS_DIR


# ---- 中文字体注册 ----
def _setup_chinese_fonts():
    """尝试注册中文字体"""
    # 先试试从资源目录加载
    if os.path.exists(FONTS_DIR):
        for f in os.listdir(FONTS_DIR):
            if f.lower().endswith(('.ttf', '.otf')):
                try:
                    fm.fontManager.addfont(os.path.join(FONTS_DIR, f))
                except Exception:
                    pass

    # 再尝试系统字体
    cn_font_candidates = [
        'Microsoft YaHei', 'SimHei', 'SimSun', 'KaiTi', 'FangSong',
        'Noto Sans CJK SC', 'Noto Serif CJK SC', 'WenQuanYi Micro Hei',
    ]

    available = set(f.name for f in fm.fontManager.ttflist)
    for font_name in cn_font_candidates:
        if font_name in available:
            plt.rcParams['font.sans-serif'] = [font_name, 'DejaVu Sans']
            plt.rcParams['axes.unicode_minus'] = False
            return font_name

    # 没找到中文字体，使用英文
    plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    return None


_CN_FONT = _setup_chinese_fonts()
sns.set_style("whitegrid")


class Visualizer:
    """图表生成器"""

    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)

    def bar_chart(self, data, config):
        """柱状图"""
        return self._render_chart('bar', data, config)

    def barh_chart(self, data, config):
        """横向柱状图"""
        return self._render_chart('barh', data, config)

    def line_chart(self, data, config):
        """折线图"""
        return self._render_chart('line', data, config)

    def scatter_plot(self, data, config):
        """散点图"""
        return self._render_chart('scatter', data, config)

    def histogram(self, data, config):
        """直方图"""
        return self._render_chart('hist', data, config)

    def box_plot(self, data, config):
        """箱线图"""
        return self._render_chart('box', data, config)

    def heatmap(self, data, config):
        """热力图"""
        return self._render_chart('heatmap', data, config)

    def pie_chart(self, data, config):
        """饼图"""
        return self._render_chart('pie', data, config)

    def _render_chart(self, chart_type, data, config):
        """
        渲染图表并保存为 PNG

        Args:
            chart_type: 图表类型
            data: 数据（dict 或 DataFrame）
            config: 配置 dict
                - title: 标题
                - x_label: X轴标签
                - y_label: Y轴标签
                - width: 图片宽度（英寸）
                - height: 图片高度（英寸）
                - dpi: 分辨率
                - format: 输出格式 (png/svg)

        Returns:
            str: 图片文件路径
        """
        fig, ax = plt.subplots(
            figsize=(
                config.get('width', CHART_DEFAULT_WIDTH),
                config.get('height', CHART_DEFAULT_HEIGHT)
            )
        )

        try:
            if chart_type == 'bar':
                self._draw_bar(ax, data, config)
            elif chart_type == 'barh':
                self._draw_barh(ax, data, config)
            elif chart_type == 'line':
                self._draw_line(ax, data, config)
            elif chart_type == 'scatter':
                self._draw_scatter(ax, data, config)
            elif chart_type == 'hist':
                self._draw_histogram(ax, data, config)
            elif chart_type == 'box':
                self._draw_box(ax, data, config)
            elif chart_type == 'heatmap':
                self._draw_heatmap(ax, data, config)
            elif chart_type == 'pie':
                self._draw_pie(ax, data, config)

            # 设置标题和标签
            if config.get('title'):
                ax.set_title(config['title'], fontsize=14, fontweight='bold')
            if config.get('x_label'):
                ax.set_xlabel(config['x_label'])
            if config.get('y_label'):
                ax.set_ylabel(config['y_label'])

            plt.tight_layout()

        except Exception as e:
            plt.close(fig)
            raise e

        # 保存
        fmt = config.get('format', 'png')
        filename = f"chart_{uuid.uuid4().hex[:8]}.{fmt}"
        filepath = os.path.join(CACHE_DIR, filename)

        fig.savefig(filepath, dpi=config.get('dpi', CHART_DPI), format=fmt,
                    bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return filepath

    def _draw_bar(self, ax, data, config):
        """绘制柱状图"""
        x = data.get('x', [])
        y = data.get('y', [])

        if isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            ax.bar(x, y, color=config.get('color', '#4A90D9'), alpha=0.85)
        elif isinstance(data, dict):
            # 多系列
            for label, values in data.items():
                if label in ('x', 'y', 'title'):
                    continue
                if isinstance(values, list):
                    ax.bar(range(len(values)), values, label=label, alpha=0.85)
            ax.legend()

    def _draw_barh(self, ax, data, config):
        """绘制横向柱状图"""
        y_labels = data.get('x', [])  # x 数据用作 y 轴标签
        values = data.get('y', [])

        if isinstance(y_labels, list) and isinstance(values, list) and len(y_labels) == len(values):
            colors = plt.cm.viridis(np.linspace(0.2, 0.8, len(values)))
            ax.barh(range(len(values)), values, color=colors, alpha=0.85, edgecolor='white')
            ax.set_yticks(range(len(values)))
            ax.set_yticklabels(y_labels, fontsize=9)
            ax.invert_yaxis()  # 最大值在最上方

    def _draw_line(self, ax, data, config):
        """绘制折线图"""
        x = data.get('x', [])
        y = data.get('y', [])

        if isinstance(x, list) and isinstance(y, list):
            ax.plot(x, y, marker='o', linewidth=2, markersize=4,
                    color=config.get('color', '#4A90D9'))
        elif isinstance(data, dict):
            for label, values in data.items():
                if label in ('x', 'y', 'title'):
                    continue
                if isinstance(values, list):
                    ax.plot(values, marker='o', linewidth=2, markersize=4, label=label)
            ax.legend()

    def _draw_scatter(self, ax, data, config):
        """绘制散点图"""
        x = data.get('x', [])
        y = data.get('y', [])
        if x and y:
            ax.scatter(x, y, alpha=0.7, s=30, color=config.get('color', '#4A90D9'))

    def _draw_histogram(self, ax, data, config):
        """绘制直方图"""
        values = data.get('values', data.get('data', []))
        bins = config.get('bins', 'auto')
        if isinstance(values, list) and values:
            ax.hist(values, bins=bins, alpha=0.75, edgecolor='white',
                    color=config.get('color', '#4A90D9'))

    def _draw_box(self, ax, data, config):
        """绘制箱线图"""
        if isinstance(data, dict):
            plot_data = [v for k, v in data.items() if k not in ('title',) and isinstance(v, list)]
            labels = [k for k, v in data.items() if k not in ('title',) and isinstance(v, list)]
            if plot_data:
                ax.boxplot(plot_data, labels=labels, patch_artist=True)
        elif isinstance(data, list):
            ax.boxplot(data, patch_artist=True)

    def _draw_heatmap(self, ax, data, config):
        """绘制热力图"""
        matrix = data.get('matrix', data.get('data', []))
        labels = data.get('labels', [])
        if isinstance(matrix, list) and matrix:
            im = ax.imshow(matrix, cmap=config.get('cmap', 'RdYlBu_r'), aspect='auto')
            plt.colorbar(im, ax=ax)
            if labels:
                ax.set_xticks(range(len(labels)))
                ax.set_yticks(range(len(labels)))
                ax.set_xticklabels(labels, rotation=45)
                ax.set_yticklabels(labels)

    def _draw_pie(self, ax, data, config):
        """绘制饼图"""
        values = data.get('values', data.get('data', []))
        labels = data.get('labels', [])
        if values:
            ax.pie(values, labels=labels, autopct='%1.1f%%',
                   startangle=90, colors=plt.cm.Set3(np.linspace(0, 1, len(values))))
