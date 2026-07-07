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
