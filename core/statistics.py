"""
统计分析引擎
描述统计 / 趋势分析 / 对比分析 / 相关性分析 / 自定义报表管道
"""
import os
import json
import pandas as pd
import numpy as np
from scipy import stats as scipy_stats
from models.database import get_connection


class StatisticsEngine:
    """统计分析引擎"""

    def __init__(self, db_path):
        self.db_path = db_path

    # ===== 1. 描述统计 =====

    def descriptive_stats(self, df, columns=None, group_by=None):
        """
        计算描述统计量

        Returns:
            dict: 包含 summary、missing、outliers、distribution 等信息
        """
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()

        if not columns:
            return {'error': '没有可分析的数值列'}

        result = {}

        # 基本统计量
        desc = df[columns].describe(percentiles=[0.25, 0.5, 0.75]).T
        # 转为可序列化的格式
        result['summary'] = {}
        for col in columns:
            if col in desc.index:
                result['summary'][col] = {
                    'count': int(desc.loc[col, 'count']) if 'count' in desc.columns else 0,
                    'mean': round(float(desc.loc[col, 'mean']), 4) if 'mean' in desc.columns else None,
                    'std': round(float(desc.loc[col, 'std']), 4) if 'std' in desc.columns else None,
                    'min': round(float(desc.loc[col, 'min']), 4) if 'min' in desc.columns else None,
                    'q1': round(float(desc.loc[col, '25%']), 4) if '25%' in desc.columns else None,
                    'median': round(float(desc.loc[col, '50%']), 4) if '50%' in desc.columns else None,
                    'q3': round(float(desc.loc[col, '75%']), 4) if '75%' in desc.columns else None,
                    'max': round(float(desc.loc[col, 'max']), 4) if 'max' in desc.columns else None,
                }

        # 偏度和峰度
        try:
            skewness = df[columns].skew()
            kurtosis = df[columns].kurtosis()
            for col in columns:
                if col in result['summary']:
                    result['summary'][col]['skewness'] = round(float(skewness[col]), 4) if col in skewness.index else None
                    result['summary'][col]['kurtosis'] = round(float(kurtosis[col]), 4) if col in kurtosis.index else None
        except Exception:
            pass

        # 缺失值分析
        result['missing'] = {}
        for col in columns:
            missing_count = int(df[col].isnull().sum())
            result['missing'][col] = {
                'count': missing_count,
                'percentage': round(missing_count / len(df) * 100, 2),
            }

        # 异常值检测 (IQR 方法)
        result['outliers'] = {}
        for col in columns:
            clean = df[col].dropna()
            if len(clean) < 4:
                continue
            q1 = clean.quantile(0.25)
            q3 = clean.quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            outlier_count = int(((clean < lower) | (clean > upper)).sum())
            if outlier_count > 0:
                result['outliers'][col] = {
                    'count': outlier_count,
                    'lower_bound': round(float(lower), 4),
                    'upper_bound': round(float(upper), 4),
                }

        # 正态性检验
        result['normality'] = {}
        for col in columns:
            clean = df[col].dropna()
            tests = {}
            if 3 <= len(clean) <= 5000:
                try:
                    s_stat, s_p = scipy_stats.shapiro(clean)
                    tests['shapiro'] = {
                        'statistic': round(float(s_stat), 4),
                        'p_value': round(float(s_p), 4),
                        'is_normal': bool(s_p > 0.05),
                    }
                except Exception:
                    pass
            if len(clean) >= 8:
                try:
                    ad_result = scipy_stats.anderson(clean, dist='norm')
                    is_normal = ad_result.statistic < ad_result.critical_values[2]
                    tests['anderson'] = {
                        'statistic': round(float(ad_result.statistic), 4),
                        'is_normal': bool(is_normal),
                    }
                except Exception:
                    pass
            if tests:
                result['normality'][col] = tests

        # 分组统计
        if group_by and group_by in df.columns:
            result['grouped'] = {}
            for name, group in df.groupby(group_by):
                result['grouped'][str(name)] = {
                    col: {
                        'mean': round(float(group[col].mean()), 4),
                        'std': round(float(group[col].std()), 4),
                    }
                    for col in columns if col in group.columns
                }

        return result

    # ===== 2. 趋势分析 =====

    def trend_analysis(self, df, date_col, value_col, options=None):
        """
        时间序列趋势分析
        """
        if options is None:
            options = {}

        df = df.copy()
        try:
            df[date_col] = pd.to_datetime(df[date_col])
        except Exception:
            return {'error': f'列 "{date_col}" 无法解析为日期格式'}

        df = df.sort_values(date_col).set_index(date_col)
        series = df[value_col].dropna()

        if len(series) < 2:
            return {'error': '数据量太少，至少需要2个数据点'}

        result = {}

        # 移动平均
        windows = options.get('moving_avg_windows', [3, 7])
        result['moving_averages'] = {}
        for w in windows:
            if w < len(series):
                ma = series.rolling(window=w, center=True).mean()
                valid = ma.dropna()
                result['moving_averages'][f'MA_{w}'] = {
                    'values': [round(float(v), 4) for v in valid.values],
                    'dates': [d.strftime('%Y-%m-%d') for d in valid.index],
                }

        # 时间序列分解
        if options.get('decompose', False) and len(series) >= 4:
            try:
                from statsmodels.tsa.seasonal import seasonal_decompose
                period = options.get('decompose_period', None)
                if period is None:
                    period = self._auto_detect_period(series)
                if period and len(series) >= 2 * period:
                    decomposition = seasonal_decompose(series, model='additive', period=period)
                    result['decomposition'] = {
                        'trend': [round(float(v), 4) if not np.isnan(v) else None
                                  for v in decomposition.trend.values],
                        'seasonal': [round(float(v), 4) if not np.isnan(v) else None
                                     for v in decomposition.seasonal.values],
                        'residual': [round(float(v), 4) if not np.isnan(v) else None
                                     for v in decomposition.resid.values],
                        'dates': [d.strftime('%Y-%m-%d') for d in series.index],
                        'period': period,
                    }
            except ImportError:
                pass

        # 线性回归趋势线
        if options.get('regression', True):
            try:
                x = np.arange(len(series))
                y = series.values
                mask = ~np.isnan(y)
                x_clean, y_clean = x[mask], y[mask]

                if len(x_clean) >= 2:
                    slope, intercept, r_value, p_value, std_err = scipy_stats.linregress(x_clean, y_clean)
                    trend_line = intercept + slope * x
                    result['regression'] = {
                        'slope': round(float(slope), 6),
                        'intercept': round(float(intercept), 4),
                        'r_squared': round(float(r_value ** 2), 4),
                        'p_value': round(float(p_value), 4),
                        'trend_direction': '上升' if slope > 0 else '下降' if slope < 0 else '平稳',
                        'trend_line': [round(float(v), 4) for v in trend_line],
                    }
            except Exception:
                pass

        return result

    # ===== 3. 对比分析 =====

    def group_comparison(self, df, group_col, value_col):
        """
        分组对比分析
        """
        groups_data = df[[group_col, value_col]].dropna()
        groups = [g[value_col].values for _, g in groups_data.groupby(group_col)]
        group_names = [str(n) for n in groups_data[group_col].unique()]

        if len(groups) < 2:
            return {'error': '至少需要2个分组'}

        result = {
            'group_stats': {},
            'test_used': None,
            'test_result': {},
        }

        # 各组描述统计
        for name, data in zip(group_names, groups):
            result['group_stats'][name] = {
                'n': len(data),
                'mean': round(float(np.mean(data)), 4),
                'std': round(float(np.std(data, ddof=1)), 4) if len(data) > 1 else 0,
                'median': round(float(np.median(data)), 4),
                'min': round(float(np.min(data)), 4),
                'max': round(float(np.max(data)), 4),
            }

        # 选择并执行统计检验
        try:
            if len(groups) == 2:
                # 两样本 t 检验
                t_stat, t_p = scipy_stats.ttest_ind(groups[0], groups[1])
                result['test_used'] = '独立样本 t 检验'
                result['test_result'] = {
                    'statistic': round(float(t_stat), 4),
                    'p_value': round(float(t_p), 4),
                    'significant': bool(t_p < 0.05),
                }
                # Cohen's d 效应量
                n1, n2 = len(groups[0]), len(groups[1])
                s1, s2 = np.var(groups[0], ddof=1), np.var(groups[1], ddof=1)
                pooled_std = np.sqrt(((n1-1)*s1 + (n2-1)*s2) / (n1+n2-2))
                if pooled_std > 0:
                    d = (np.mean(groups[0]) - np.mean(groups[1])) / pooled_std
                    result['effect_size'] = {
                        'cohens_d': round(float(d), 4),
                        'interpretation': '大' if abs(d) > 0.8 else '中' if abs(d) > 0.5 else '小',
                    }
            else:
                # 单因素 ANOVA
                f_stat, f_p = scipy_stats.f_oneway(*groups)
                result['test_used'] = '单因素方差分析 (ANOVA)'
                result['test_result'] = {
                    'statistic': round(float(f_stat), 4),
                    'p_value': round(float(f_p), 4),
                    'significant': bool(f_p < 0.05),
                }
        except Exception as e:
            result['test_error'] = str(e)

        return result

    # ===== 4. 相关性分析 =====

    def correlation_analysis(self, df, columns, method='pearson'):
        """
        相关性分析
        """
        valid_cols = [c for c in columns if c in df.columns and df[c].dtype in ('float64', 'int64')]
        if len(valid_cols) < 2:
            return {'error': '至少需要2个数值列进行相关性分析'}

        corr_df = df[valid_cols].corr(method=method)

        result = {
            'method': method,
            'matrix': {},
            'p_values': {},
        }

        # 转换相关矩阵
        for col1 in valid_cols:
            result['matrix'][col1] = {}
            result['p_values'][col1] = {}
            for col2 in valid_cols:
                r = corr_df.loc[col1, col2]
                result['matrix'][col1][col2] = round(float(r), 4)

                # 显著性检验
                if col1 != col2:
                    n = df[[col1, col2]].dropna().shape[0]
                    if n > 2:
                        try:
                            t_stat = r * np.sqrt((n - 2) / max(1e-10, (1 - r**2)))
                            p_val = 2 * scipy_stats.t.sf(abs(t_stat), n - 2)
                            result['p_values'][col1][col2] = round(float(p_val), 4)
                        except Exception:
                            result['p_values'][col1][col2] = None
                else:
                    result['p_values'][col1][col2] = 0.0

        return result

    # ===== 5. 多维度交叉分析 =====

    def cross_analyze(self, df, group_by_cols, value_col, agg_func='sum', top_n=20):
        """
        多维度交叉分析：按用户选择的维度分组，对目标值进行聚合计算

        Args:
            df: DataFrame
            group_by_cols: 分组维度列列表，如 ['区域', '产品类别']
            value_col: 目标数值列，如 '销售额'
            agg_func: 聚合函数 (sum/mean/count/max/min/median/std/var)
            top_n: 只展示前 N 组（按聚合值降序）

        Returns:
            dict: {
                result_table: { columns, rows },   # 分组结果表
                stats_summary: { total, avg, max_group, min_group, ... },  # 统计摘要
                group_count: 分组数量,
            }
        """
        import numpy as np

        # 验证列存在
        missing_cols = [c for c in group_by_cols if c not in df.columns]
        if missing_cols:
            return {'error': f'维度列不存在: {", ".join(missing_cols)}'}
        if value_col not in df.columns:
            return {'error': f'数值列 "{value_col}" 不存在'}

        # 聚合函数映射
        agg_funcs = {
            'sum': 'sum',
            'mean': 'mean',
            'avg': 'mean',
            'count': 'count',
            'max': 'max',
            'min': 'min',
            'median': 'median',
            'std': 'std',
            'var': 'var',
        }

        if agg_func not in agg_funcs:
            return {'error': f'不支持的聚合函数: {agg_func}，可选: {", ".join(agg_funcs.keys())}'}

        np_func = agg_funcs[agg_func]

        # 去除分析列的空值
        all_cols = group_by_cols + [value_col]
        clean_df = df[all_cols].dropna()

        if len(clean_df) == 0:
            return {'error': '去除空值后无有效数据'}

        # 执行分组聚合
        grouped = clean_df.groupby(group_by_cols, dropna=False).agg({value_col: np_func})
        grouped.columns = [f'{agg_func}_{value_col}']

        # 排序（降序）
        grouped = grouped.sort_values(f'{agg_func}_{value_col}', ascending=False)

        result_col_name = grouped.columns[0]
        total_groups = len(grouped)

        # 只保留 top_n 组
        if top_n and total_groups > top_n:
            grouped = grouped.head(top_n)

        # 转换为前端友好格式
        grouped_reset = grouped.reset_index()

        # 结果表
        result_columns = group_by_cols + [result_col_name]
        result_rows = []
        for _, row in grouped_reset.iterrows():
            result_rows.append([
                row[c] if isinstance(row[c], (int, float, str, bool)) else str(row[c])
                for c in result_columns
            ])

        # 统计摘要
        agg_values = grouped[result_col_name]
        stats_summary = {
            'groups_shown': len(grouped),
            'total_groups': total_groups,
            'total': round(float(agg_values.sum()), 4),
            'avg_per_group': round(float(agg_values.mean()), 4),
            'median': round(float(agg_values.median()), 4),
            'max': round(float(agg_values.max()), 4),
            'min': round(float(agg_values.min()), 4),
            'std': round(float(agg_values.std(ddof=0)), 4) if len(agg_values) > 1 else 0,
        }

        # 极值组
        max_idx = agg_values.idxmax()
        min_idx = agg_values.idxmin()
        if isinstance(max_idx, tuple):
            max_label = '-'.join(str(i) for i in max_idx)
            min_label = '-'.join(str(i) for i in min_idx)
        else:
            max_label = str(max_idx)
            min_label = str(min_idx)

        stats_summary['max_group'] = {
            'label': max_label,
            'value': round(float(agg_values.max()), 4),
        }
        stats_summary['min_group'] = {
            'label': min_label,
            'value': round(float(agg_values.min()), 4),
        }

        # 占比
        if agg_func in ('sum', 'count'):
            total_all = agg_values.sum()
            top3 = agg_values.head(3)
            stats_summary['top3_pct'] = round(float(top3.sum() / total_all * 100), 1) if total_all > 0 else 0
            stats_summary['top3_groups'] = [
                {'label': str(idx) if not isinstance(idx, tuple) else '-'.join(str(i) for i in idx),
                 'pct': round(float(v / total_all * 100), 1)}
                for idx, v in top3.items()
            ]

        return {
            'result_table': {
                'columns': result_columns,
                'rows': result_rows,
            },
            'stats_summary': stats_summary,
            'group_count': len(grouped),
        }

    # ===== 6. 自定义报表管道 =====

    def execute_pipeline(self, df, operations):
        """
        执行分析操作管道

        operations 格式:
        [
            {"type": "filter", "column": "age", "operator": ">=", "value": 18},
            {"type": "group_by", "column": "region", "agg": {"income": "mean"}},
            {"type": "describe", "columns": ["income"]},
        ]
        """
        current_df = df.copy()
        results = []

        for op in operations:
            op_type = op.get('type')

            if op_type == 'filter':
                col = op['column']
                operator = op.get('operator', '==')
                value = op['value']

                if col not in current_df.columns:
                    results.append({'step': 'filter', 'error': f'列 "{col}" 不存在'})
                    continue

                if operator == '==':
                    current_df = current_df[current_df[col] == value]
                elif operator == '!=':
                    current_df = current_df[current_df[col] != value]
                elif operator == '>':
                    current_df = current_df[current_df[col] > value]
                elif operator == '>=':
                    current_df = current_df[current_df[col] >= value]
                elif operator == '<':
                    current_df = current_df[current_df[col] < value]
                elif operator == '<=':
                    current_df = current_df[current_df[col] <= value]
                elif operator == 'contains':
                    current_df = current_df[current_df[col].astype(str).str.contains(str(value), na=False)]

                results.append({'step': 'filter', 'rows_remaining': len(current_df)})

            elif op_type == 'group_by':
                col = op['column']
                agg = op.get('agg', {})
                if col in current_df.columns:
                    current_df = current_df.groupby(col).agg(agg).reset_index()
                    results.append({'step': 'group_by', 'rows': len(current_df)})

            elif op_type == 'describe':
                columns = op.get('columns', current_df.select_dtypes(include=[np.number]).columns.tolist())
                stats_result = self.descriptive_stats(current_df, columns=columns)
                results.append({'step': 'describe', 'result': stats_result})

            elif op_type == 'select':
                columns = op.get('columns', [])
                valid = [c for c in columns if c in current_df.columns]
                if valid:
                    current_df = current_df[valid]
                results.append({'step': 'select', 'columns': valid})

            elif op_type == 'sort':
                col = op.get('column')
                ascending = op.get('ascending', True)
                if col and col in current_df.columns:
                    current_df = current_df.sort_values(col, ascending=ascending)
                results.append({'step': 'sort'})

        # 最终结果预览
        preview_rows = current_df.head(100).fillna('').values.tolist()
        preview_columns = current_df.columns.tolist()

        return {
            'steps': results,
            'final_rows': len(current_df),
            'final_columns': preview_columns,
            'preview': {
                'columns': preview_columns,
                'rows': preview_rows,
            },
        }

    # ===== 报表生成 =====

    def generate_report(self, session_ids, output_path, report_format='xlsx'):
        """根据分析会话生成综合报表"""
        conn = get_connection()
        try:
            all_results = []
            for sid in session_ids:
                row = conn.execute(
                    "SELECT * FROM analysis_sessions WHERE id = ?", (sid,)
                ).fetchone()
                if row:
                    all_results.append(dict(row))
        finally:
            conn.close()

        if report_format == 'xlsx':
            return self._generate_xlsx_report(all_results, output_path)
        else:
            return self._generate_html_report(all_results, output_path)

    def _generate_xlsx_report(self, sessions, output_path):
        """生成 Excel 报表"""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # 汇总页
            summary_data = []
            for s in sessions:
                summary_data.append({
                    '会话ID': s['id'],
                    '数据集ID': s['dataset_id'],
                    '分析类型': s['analysis_type'],
                    '创建时间': s.get('created_at', ''),
                })
            if summary_data:
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='分析汇总', index=False)

            # 每个会话的结果（如果有）
            for s in sessions:
                if s.get('result_json'):
                    try:
                        result = json.loads(s['result_json'])
                        sheet_name = f"{s['analysis_type']}_{s['id'][:8]}"[:31]
                        pd.DataFrame({'结果': [str(result)]}).to_excel(
                            writer, sheet_name=sheet_name, index=False
                        )
                    except json.JSONDecodeError:
                        pass

        return output_path

    def _generate_html_report(self, sessions, output_path):
        """生成 HTML 报表"""
        html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>数据分析报表</title>
<style>
body { font-family: 'Microsoft YaHei', sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }
h1 { color: #333; border-bottom: 2px solid #4A90D9; padding-bottom: 10px; }
.session { background: #f7f7f7; border-radius: 8px; padding: 15px; margin: 10px 0; }
.label { color: #666; font-size: 14px; }
</style>
</head>
<body>
<h1>数据分析报表</h1>
"""
        for s in sessions:
            html += f"""<div class="session">
<div class="label">会话ID: {s['id']} | 类型: {s['analysis_type']} | 时间: {s.get('created_at', '')}</div>
</div>"""

        html += "</body></html>"

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

        return output_path

    # ===== 辅助方法 =====

    @staticmethod
    def _auto_detect_period(series):
        """基于自相关检测时间序列的季节周期"""
        if len(series) < 4:
            return None
        try:
            from statsmodels.tsa.stattools import acf
            acf_values = acf(series.dropna(), nlags=min(len(series)//2, 100))
            peak_lags = []
            for i in range(2, len(acf_values)):
                if acf_values[i] > acf_values[i-1] and acf_values[i] > acf_values[i+1]:
                    peak_lags.append(i)
            return peak_lags[0] if peak_lags else None
        except Exception:
            return None
