/**
 * 统计分析页面
 */
App.register('/analysis', (container) => {
    container.innerHTML = `
        <h1 class="page-title">🔬 统计分析</h1>
        <p class="page-desc">对已导入的数据集进行描述统计、趋势分析、对比分析和相关性分析</p>

        <!-- 选择数据集 -->
        <div class="card">
            <div class="card-title">📦 选择数据集</div>
            <div class="flex-row">
                <select class="form-select" id="analysis-dataset-select" style="flex:1;">
                    <option value="">-- 请先导入数据 --</option>
                </select>
                <button class="btn btn-outline" id="btn-refresh-datasets">刷新</button>
            </div>
            <div id="analysis-dataset-info" class="text-sm text-muted mt-8"></div>
        </div>

        <!-- 分析类型选择 -->
        <div class="card" id="analysis-type-card" style="display:none;">
            <div class="card-title">🔧 分析类型</div>
            <div class="tabs" id="analysis-tabs">
                <div class="tab active" data-tab="descriptive">描述统计</div>
                <div class="tab" data-tab="trend">趋势分析</div>
                <div class="tab" data-tab="comparison">对比分析</div>
                <div class="tab" data-tab="correlation">相关性分析</div>
                <div class="tab" data-tab="cross" style="color:var(--primary);font-weight:600;">🎯 个性化分析</div>
            </div>

            <div id="analysis-config"></div>
            <div id="analysis-result" style="margin-top:16px;"></div>
        </div>

        <!-- 历史记录 -->
        <div class="card">
            <div class="card-title">🕒 最近分析</div>
            <div id="analysis-sessions"><p class="text-muted">暂无记录</p></div>
        </div>
    `;

    initAnalysisPage();
});

let _currentDatasetId = null;
let _currentColumns = [];

function initAnalysisPage() {
    loadDatasetsIntoSelect();

    document.getElementById('btn-refresh-datasets').addEventListener('click', loadDatasetsIntoSelect);
    document.getElementById('analysis-dataset-select').addEventListener('change', onDatasetChange);

    // Tab 切换
    document.querySelectorAll('#analysis-tabs .tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('#analysis-tabs .tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            renderAnalysisConfig(tab.dataset.tab);
        });
    });

    loadSessions();
}

async function loadDatasetsIntoSelect() {
    const select = document.getElementById('analysis-dataset-select');
    try {
        const res = await API.get('/api/import/datasets');
        if (!res.success) throw new Error(res.error);

        const datasets = res.data || [];
        select.innerHTML = '<option value="">-- 选择数据集 --</option>' +
            datasets.map(d => `<option value="${d.id}">${Utils.escapeHtml(d.display_name)} (${d.row_count}行×${d.col_count}列)</option>`).join('');
    } catch (e) {
        select.innerHTML = '<option value="">加载失败</option>';
    }
}

async function onDatasetChange() {
    const datasetId = document.getElementById('analysis-dataset-select').value;
    if (!datasetId) {
        document.getElementById('analysis-type-card').style.display = 'none';
        return;
    }

    try {
        const res = await API.get(`/api/import/datasets/${datasetId}`);
        if (!res.success) throw new Error(res.error);

        _currentDatasetId = parseInt(datasetId);
        _currentColumns = res.data.preview ? res.data.preview.columns : [];

        document.getElementById('analysis-dataset-info').textContent =
            `${res.data.row_count} 行 × ${res.data.col_count} 列 | 列: ${_currentColumns.join(', ').substring(0, 100)}`;
        document.getElementById('analysis-type-card').style.display = 'block';

        renderAnalysisConfig('descriptive');
    } catch (e) {
        Toast.error(e.message);
    }
}

function renderAnalysisConfig(tab) {
    const configDiv = document.getElementById('analysis-config');
    const numCols = _currentColumns;

    switch (tab) {
        case 'descriptive':
            configDiv.innerHTML = `
                <div class="form-group">
                    <label class="form-label">分析列（留空则分析所有数值列）</label>
                    <div id="desc-columns" class="flex-row" style="flex-wrap:wrap;gap:8px;">
                        ${numCols.map(c => `<label class="text-sm"><input type="checkbox" value="${Utils.escapeHtml(c)}" checked> ${Utils.escapeHtml(c)}</label>`).join('')}
                    </div>
                </div>
                <div class="form-group">
                    <label class="form-label">分组列（可选）</label>
                    <select class="form-select" id="desc-group-by">
                        <option value="">-- 不分组 --</option>
                        ${_currentColumns.map(c => `<option value="${Utils.escapeHtml(c)}">${Utils.escapeHtml(c)}</option>`).join('')}
                    </select>
                </div>
                <button class="btn btn-primary" onclick="runDescriptive()">运行描述统计</button>`;
            break;

        case 'trend':
            configDiv.innerHTML = `
                <div class="form-group">
                    <label class="form-label">日期列</label>
                    <select class="form-select" id="trend-date-col">
                        ${_currentColumns.map(c => `<option value="${Utils.escapeHtml(c)}">${Utils.escapeHtml(c)}</option>`).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">数值列</label>
                    <select class="form-select" id="trend-value-col">
                        ${numCols.map(c => `<option value="${Utils.escapeHtml(c)}">${Utils.escapeHtml(c)}</option>`).join('')}
                    </select>
                </div>
                <label class="text-sm"><input type="checkbox" id="trend-regression" checked> 线性回归趋势线</label>
                <br>
                <button class="btn btn-primary mt-16" onclick="runTrend()">运行趋势分析</button>`;
            break;

        case 'comparison':
            configDiv.innerHTML = `
                <div class="form-group">
                    <label class="form-label">分组列</label>
                    <select class="form-select" id="comp-group-col">
                        ${_currentColumns.map(c => `<option value="${Utils.escapeHtml(c)}">${Utils.escapeHtml(c)}</option>`).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">数值列</label>
                    <select class="form-select" id="comp-value-col">
                        ${numCols.map(c => `<option value="${Utils.escapeHtml(c)}">${Utils.escapeHtml(c)}</option>`).join('')}
                    </select>
                </div>
                <button class="btn btn-primary" onclick="runComparison()">运行对比分析</button>`;
            break;

        case 'correlation':
            configDiv.innerHTML = `
                <div class="form-group">
                    <label class="form-label">分析列（至少选2列）</label>
                    <div id="corr-columns" class="flex-row" style="flex-wrap:wrap;gap:8px;">
                        ${numCols.map(c => `<label class="text-sm"><input type="checkbox" value="${Utils.escapeHtml(c)}" ${numCols.length <= 6 ? 'checked' : ''}> ${Utils.escapeHtml(c)}</label>`).join('')}
                    </div>
                </div>
                <div class="form-group">
                    <label class="form-label">方法</label>
                    <select class="form-select" id="corr-method">
                        <option value="pearson">Pearson（线性相关）</option>
                        <option value="spearman">Spearman（秩相关）</option>
                        <option value="kendall">Kendall（秩相关）</option>
                    </select>
                </div>
                <button class="btn btn-primary" onclick="runCorrelation()">运行相关性分析</button>`;
            break;

        case 'cross':
            // 加载列元数据以区分数值/非数值列
            loadColumnMetadata().then(colMeta => {
                const dimCols = colMeta.filter(c => !c.is_date);   // 所有非日期列可选为维度
                const numCols2 = colMeta.filter(c => c.is_numeric); // 仅数值列可选为目标值

                configDiv.innerHTML = `
                    <div class="card" style="background:#f0f7ff;border-left:3px solid var(--primary);margin-bottom:12px;">
                        <p class="text-sm" style="margin:0;">💡 <strong>使用说明：</strong>选择 1~3 个维度列进行分组，选择 1 个数值列作为分析目标，系统将自动计算聚合结果并生成对比图表。</p>
                    </div>
                    <div class="flex-row" style="gap:24px;">
                        <div class="form-group" style="flex:1;">
                            <label class="form-label">📊 维度列（分组依据，可多选 1~3 个）</label>
                            <div id="cross-dim-cols" class="flex-row" style="flex-wrap:wrap;gap:6px;max-height:200px;overflow-y:auto;padding:8px;border:1px solid var(--border);border-radius:6px;">
                                ${dimCols.map(c => `<label class="text-sm" style="display:block;padding:3px 0;"><input type="checkbox" value="${Utils.escapeHtml(c.name)}" class="cross-dim-cb"> ${Utils.escapeHtml(c.name)} <span class="text-muted">(${c.unique_count} 个不同值)</span></label>`).join('')}
                            </div>
                            <p id="cross-dim-hint" class="text-sm text-muted mt-4">已选 0 个维度（请选 1~3 个）</p>
                        </div>
                        <div class="form-group" style="flex:1;">
                            <div class="form-group">
                                <label class="form-label">🎯 目标值列</label>
                                <select class="form-select" id="cross-value-col">
                                    <option value="">-- 选择数值列 --</option>
                                    ${numCols2.map(c => `<option value="${Utils.escapeHtml(c.name)}">${Utils.escapeHtml(c.name)}（空值: ${c.null_pct}%）</option>`).join('')}
                                </select>
                            </div>
                            <div class="form-group">
                                <label class="form-label">📐 聚合方式</label>
                                <select class="form-select" id="cross-agg-func">
                                    <option value="sum">求和 (SUM)</option>
                                    <option value="mean">平均值 (AVG)</option>
                                    <option value="count">计数 (COUNT)</option>
                                    <option value="max">最大值 (MAX)</option>
                                    <option value="min">最小值 (MIN)</option>
                                    <option value="median">中位数 (MEDIAN)</option>
                                    <option value="std">标准差 (STD)</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label class="form-label">📈 图表类型</label>
                                <select class="form-select" id="cross-chart-type">
                                    <option value="bar">柱状图（纵向）</option>
                                    <option value="horizontal_bar">柱状图（横向）</option>
                                    <option value="pie">饼图</option>
                                </select>
                            </div>
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">展示前 <span id="cross-topn-label">20</span> 组</label>
                        <input type="range" class="form-range" id="cross-top-n" min="5" max="50" value="20" step="5" style="width:100%;">
                    </div>
                    <button class="btn btn-primary" id="btn-cross-run" style="font-size:15px;padding:10px 32px;">🚀 开始个性化分析</button>`;

                // 绑定事件
                setupCrossAnalysisEvents();
            });
            break;
    }

    document.getElementById('analysis-result').innerHTML = '';
}

async function runDescriptive() {
    showLoading('analysis-result');
    const groupBy = document.getElementById('desc-group-by').value || null;
    const checked = [...document.querySelectorAll('#desc-columns input:checked')].map(cb => cb.value);
    const columns = checked.length === _currentColumns.length ? null : checked;

    try {
        const res = await API.post('/api/analysis/descriptive', {
            dataset_id: _currentDatasetId,
            columns, group_by: groupBy,
        });
        if (!res.success) throw new Error(res.error);

        renderDescriptiveResult(res.data);
    } catch (e) { showError('analysis-result', e.message); }
}

async function runTrend() {
    showLoading('analysis-result');
    try {
        const res = await API.post('/api/analysis/trend', {
            dataset_id: _currentDatasetId,
            date_col: document.getElementById('trend-date-col').value,
            value_col: document.getElementById('trend-value-col').value,
            moving_avg_windows: [3, 7],
            decompose: false,
            regression: document.getElementById('trend-regression').checked,
        });
        if (!res.success) throw new Error(res.error);
        renderTrendResult(res.data);
    } catch (e) { showError('analysis-result', e.message); }
}

async function runComparison() {
    showLoading('analysis-result');
    try {
        const res = await API.post('/api/analysis/comparison', {
            dataset_id: _currentDatasetId,
            group_col: document.getElementById('comp-group-col').value,
            value_col: document.getElementById('comp-value-col').value,
        });
        if (!res.success) throw new Error(res.error);
        renderComparisonResult(res.data);
    } catch (e) { showError('analysis-result', e.message); }
}

async function runCorrelation() {
    showLoading('analysis-result');
    const columns = [...document.querySelectorAll('#corr-columns input:checked')].map(cb => cb.value);
    if (columns.length < 2) {
        Toast.warning('请至少选择2列');
        return;
    }
    try {
        const res = await API.post('/api/analysis/correlation', {
            dataset_id: _currentDatasetId,
            columns,
            method: document.getElementById('corr-method').value,
        });
        if (!res.success) throw new Error(res.error);
        renderCorrelationResult(res.data);
    } catch (e) { showError('analysis-result', e.message); }
}

function renderDescriptiveResult(data) {
    const div = document.getElementById('analysis-result');
    let html = '<h3 class="mb-8">📋 描述统计结果</h3>';

    if (data.summary) {
        for (const [col, stats] of Object.entries(data.summary)) {
            html += `<div class="card" style="padding:12px;margin-bottom:8px;">
                <strong>${Utils.escapeHtml(col)}</strong>
                <div class="stats-grid" style="margin:8px 0;">
                    ${['count','mean','std','min','q1','median','q3','max','skewness','kurtosis'].map(k =>
                        `<div class="stat-card" style="padding:8px;">
                            <div class="stat-value" style="font-size:16px;">${stats[k] ?? '-'}</div>
                            <div class="stat-label">${k}</div>
                        </div>`
                    ).join('')}
                </div>
            </div>`;
        }
    }

    if (data.normality) {
        html += '<div class="card"><strong>正态性检验</strong><ul class="mt-8">';
        for (const [col, tests] of Object.entries(data.normality)) {
            if (tests.shapiro) {
                html += `<li class="text-sm">${Utils.escapeHtml(col)}: Shapiro-Wilk p=${tests.shapiro.p_value} ${tests.shapiro.is_normal ? '✅ 正态' : '⚠️ 非正态'}</li>`;
            }
        }
        html += '</ul></div>';
    }

    if (data.outliers && Object.keys(data.outliers).length > 0) {
        html += '<div class="card"><strong>⚠️ 异常值</strong><ul class="mt-8">';
        for (const [col, info] of Object.entries(data.outliers)) {
            html += `<li class="text-sm">${Utils.escapeHtml(col)}: ${info.count} 个异常值 (范围: ${info.lower_bound} ~ ${info.upper_bound})</li>`;
        }
        html += '</ul></div>';
    }

    div.innerHTML = html;
}

function renderTrendResult(data) {
    const div = document.getElementById('analysis-result');
    let html = '<h3 class="mb-8">📈 趋势分析结果</h3>';

    if (data.regression) {
        html += `<div class="card">
            <strong>回归分析</strong>
            <p class="mt-8">趋势方向: <strong>${data.regression.trend_direction}</strong> | R² = ${data.regression.r_squared} | p = ${data.regression.p_value}</p>
            <p class="text-sm text-muted">斜率: ${data.regression.slope} | 截距: ${data.regression.intercept}</p>
        </div>`;
    }

    if (data.moving_averages) {
        html += '<div class="card"><strong>移动平均</strong><div class="mt-8">';
        for (const [key, ma] of Object.entries(data.moving_averages)) {
            html += `<p class="text-sm">${key}: ${ma.values.slice(0, 10).join(', ')}${ma.values.length > 10 ? '...' : ''}</p>`;
        }
        html += '</div></div>';
    }

    if (data.error) html += `<p class="text-danger">${data.error}</p>`;
    div.innerHTML = html;
}

function renderComparisonResult(data) {
    const div = document.getElementById('analysis-result');
    let html = '<h3 class="mb-8">🔬 对比分析结果</h3>';

    if (data.group_stats) {
        html += '<div class="card"><strong>分组统计</strong><div class="table-container mt-8"><table class="data-table"><thead><tr><th>分组</th><th>N</th><th>均值</th><th>标准差</th><th>中位数</th></tr></thead><tbody>';
        for (const [name, stats] of Object.entries(data.group_stats)) {
            html += `<tr><td>${Utils.escapeHtml(name)}</td><td>${stats.n}</td><td>${stats.mean}</td><td>${stats.std}</td><td>${stats.median}</td></tr>`;
        }
        html += '</tbody></table></div></div>';
    }

    if (data.test_used) {
        const sig = data.test_result?.significant;
        html += `<div class="card">
            <strong>${data.test_used}</strong>
            <p class="mt-8">统计量: ${data.test_result?.statistic || '-'} | p值: ${data.test_result?.p_value || '-'}</p>
            <p class="${sig ? 'text-warning' : 'text-success'} mt-8" style="color:${sig ? 'var(--warning)' : 'var(--success)'}">
                ${sig ? '⚠️ 差异显著 (p < 0.05)' : '✅ 差异不显著 (p ≥ 0.05)'}
            </p>
            ${data.effect_size ? `<p class="text-sm text-muted">效应量 (Cohen's d): ${data.effect_size.cohens_d} (${data.effect_size.interpretation})</p>` : ''}
        </div>`;
    }

    if (data.error) html += `<p class="text-danger">${data.error}</p>`;
    div.innerHTML = html;
}

function renderCorrelationResult(data) {
    const div = document.getElementById('analysis-result');
    let html = '<h3 class="mb-8">🔗 相关性分析结果</h3>';

    if (data.matrix) {
        const cols = Object.keys(data.matrix);
        html += '<div class="card"><strong>相关矩阵 (' + data.method + ')</strong><div class="table-container mt-8"><table class="data-table"><thead><tr><th></th>';
        cols.forEach(c => html += `<th>${Utils.escapeHtml(c)}</th>`);
        html += '</tr></thead><tbody>';
        cols.forEach(ci => {
            html += `<tr><td><strong>${Utils.escapeHtml(ci)}</strong></td>`;
            cols.forEach(cj => {
                const r = data.matrix[ci][cj];
                const p = data.p_values[ci]?.[cj];
                let color = '';
                if (Math.abs(r) > 0.7) color = 'color:var(--danger);font-weight:bold';
                else if (Math.abs(r) > 0.4) color = 'color:var(--warning);';
                html += `<td style="${color}">${r ?? '-'}${p !== undefined ? `<br><span class="text-sm text-muted">p=${p}</span>` : ''}</td>`;
            });
            html += '</tr>';
        });
        html += '</tbody></table></div></div>';
    }

    if (data.error) html += `<p class="text-danger">${data.error}</p>`;
    div.innerHTML = html;
}

async function loadSessions() {
    const container = document.getElementById('analysis-sessions');
    try {
        const res = await API.get('/api/analysis/sessions');
        if (!res.success) throw new Error(res.error);
        const sessions = res.data || [];
        if (sessions.length === 0) return;
        container.innerHTML = sessions.slice(0, 10).map(s => `
            <div class="mb-8 text-sm">${Utils.formatDate(s.created_at)} | ${s.analysis_type} | ${Utils.statusBadge(s.status)}</div>
        `).join('');
    } catch (e) {}
}

function showLoading(id) {
    document.getElementById(id).innerHTML = '<div class="loading-spinner"><div class="spinner"></div><p>分析中...</p></div>';
}
function showError(id, msg) {
    document.getElementById(id).innerHTML = `<p class="text-danger">❌ ${Utils.escapeHtml(msg)}</p>`;
}

// ========== 个性化分析 ==========

let _colMetadataCache = null;

async function loadColumnMetadata() {
    if (_colMetadataCache) return _colMetadataCache;
    try {
        const res = await API.get(`/api/import/datasets/${_currentDatasetId}/columns`);
        if (!res.success) throw new Error(res.error);
        _colMetadataCache = res.data.columns;
        return _colMetadataCache;
    } catch (e) {
        Toast.error('加载列信息失败: ' + e.message);
        // fallback: 全部当作维度列
        return _currentColumns.map(c => ({ name: c, is_numeric: true, is_date: false, unique_count: 0, null_pct: 0 }));
    }
}

function setupCrossAnalysisEvents() {
    // 维度选择计数
    const cbs = document.querySelectorAll('.cross-dim-cb');
    cbs.forEach(cb => {
        cb.addEventListener('change', () => {
            const checked = [...document.querySelectorAll('.cross-dim-cb:checked')];
            const hint = document.getElementById('cross-dim-hint');
            if (hint) {
                hint.textContent = `已选 ${checked.length} 个维度（请选 1~3 个）`;
                hint.style.color = checked.length >= 1 && checked.length <= 3 ? 'var(--success)' : 'var(--danger)';
            }
            // 超过3个自动取消最早的
            if (checked.length > 3) {
                checked[0].checked = false;
            }
        });
    });

    // Top N 滑块
    const slider = document.getElementById('cross-top-n');
    if (slider) {
        slider.addEventListener('input', () => {
            const label = document.getElementById('cross-topn-label');
            if (label) label.textContent = slider.value;
        });
    }

    // 运行按钮
    const btn = document.getElementById('btn-cross-run');
    if (btn) {
        btn.addEventListener('click', runCrossAnalyze);
    }
}

async function runCrossAnalyze() {
    const dimCbs = [...document.querySelectorAll('.cross-dim-cb:checked')];
    const groupByCols = dimCbs.map(cb => cb.value);

    if (groupByCols.length === 0) {
        Toast.warning('请至少选择 1 个维度列');
        return;
    }

    const valueCol = document.getElementById('cross-value-col').value;
    if (!valueCol) {
        Toast.warning('请选择目标值列');
        return;
    }

    const aggFunc = document.getElementById('cross-agg-func').value;
    const chartType = document.getElementById('cross-chart-type').value;
    const topN = parseInt(document.getElementById('cross-top-n').value) || 20;

    showLoading('analysis-result');
    const btn = document.getElementById('btn-cross-run');
    btn.disabled = true;
    btn.textContent = '⏳ 分析中...';

    try {
        const res = await API.post('/api/analysis/cross-analyze', {
            dataset_id: _currentDatasetId,
            group_by_cols: groupByCols,
            value_col: valueCol,
            agg_func: aggFunc,
            chart_type: chartType,
            top_n: topN,
        });
        if (!res.success) throw new Error(res.error);

        renderCrossResult(res.data, groupByCols, valueCol, aggFunc);
        loadSessions();
    } catch (e) {
        showError('analysis-result', e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = '🚀 开始个性化分析';
    }
}

function renderCrossResult(data, groupByCols, valueCol, aggFunc) {
    const div = document.getElementById('analysis-result');
    const ss = data.stats_summary;

    let html = `<h3 class="mb-8">🎯 个性化分析结果</h3>`;

    // 分析参数
    html += `<div class="text-sm text-muted mb-12">
        维度: <strong>${groupByCols.map(c => Utils.escapeHtml(c)).join('、')}</strong> |
        目标: <strong>${Utils.escapeHtml(valueCol)}</strong> |
        聚合: <strong>${aggFunc}</strong> |
        展示 ${ss.groups_shown}/${ss.total_groups} 组
    </div>`;

    // 统计摘要卡片
    html += `<div class="card"><div class="card-title">📋 统计摘要</div>
        <div class="stats-grid" style="margin-top:8px;">
            <div class="stat-card"><div class="stat-value">${ss.total.toLocaleString()}</div><div class="stat-label">总计</div></div>
            <div class="stat-card"><div class="stat-value">${ss.avg_per_group.toLocaleString()}</div><div class="stat-label">组均值</div></div>
            <div class="stat-card"><div class="stat-value">${ss.median.toLocaleString()}</div><div class="stat-label">中位数</div></div>
            <div class="stat-card"><div class="stat-value">${ss.max.toLocaleString()}</div><div class="stat-label">最大值</div></div>
            <div class="stat-card"><div class="stat-value">${ss.min.toLocaleString()}</div><div class="stat-label">最小值</div></div>
            ${ss.std !== undefined ? `<div class="stat-card"><div class="stat-value">${ss.std.toLocaleString()}</div><div class="stat-label">标准差</div></div>` : ''}
        </div>`;

    // 极值组信息
    html += `<div style="margin-top:12px;display:flex;gap:24px;">
        <div class="text-sm"><span style="color:var(--success);">▲ 最高组：</span><strong>${ss.max_group.label}</strong> = ${ss.max_group.value.toLocaleString()}</div>
        <div class="text-sm"><span style="color:var(--danger);">▼ 最低组：</span><strong>${ss.min_group.label}</strong> = ${ss.min_group.value.toLocaleString()}</div>
    </div>`;

    // Top3 占比
    if (ss.top3_pct !== undefined) {
        html += `<div style="margin-top:10px;"><p class="text-sm"><strong>前3组占比：</strong><span style="color:var(--warning);font-size:16px;">${ss.top3_pct}%</span></p>`;
        html += ss.top3_groups.map(g => `<span class="text-sm text-muted">${Utils.escapeHtml(g.label)}: ${g.pct}%</span>`).join(' &nbsp;|&nbsp; ');
        html += `</div>`;
    }
    html += `</div>`;

    // 数据表格
    if (data.result_table && data.result_table.rows.length > 0) {
        const rcols = data.result_table.columns.map(c => {
            if (c === data.result_table.columns[data.result_table.columns.length - 1]) {
                return `${c} <span class="badge badge-info" style="font-size:10px;">${aggFunc}</span>`;
            }
            return c;
        });
        const rrows = data.result_table.rows;
        html += `<div class="card" style="margin-top:12px;">
            <div class="card-title">📊 数据明细</div>
            ${Utils.buildTable(rcols, rrows, { maxRows: 50 })}
        </div>`;
    }

    // 图表
    if (data.chart_path) {
        html += `<div class="card" style="margin-top:12px;">
            <div class="card-title">📈 可视化对比</div>
            <div style="text-align:center;overflow-x:auto;">
                <img src="/cache/${data.chart_path.replace(/\\\\/g, '/').split('/').pop()}" style="max-width:100%;border-radius:4px;" alt="分析图表" onerror="this.parentElement.innerHTML='<p class=\\'text-muted\\'>图表加载失败</p>'">
            </div>
            <div class="text-sm text-muted mt-4">💡 提示：图表保存在本地缓存目录，重启后可能被清理</div>
        </div>`;
    }

    div.innerHTML = html;
}
