/**
 * 可视化页面
 */
App.register('/visualization', (container) => {
    container.innerHTML = `
        <h1 class="page-title">🎨 可视化</h1>
        <p class="page-desc">生成统计图表，支持交互式探索和导出</p>

        <div class="card">
            <div class="card-title">创建图表</div>
            <div class="form-group">
                <label class="form-label">数据集</label>
                <select class="form-select" id="viz-dataset-select">
                    <option value="">-- 选择数据集 --</option>
                </select>
            </div>
            <div class="flex-row" style="flex-wrap:wrap;gap:8px;">
                <div class="form-group" style="flex:1;min-width:150px;">
                    <label class="form-label">图表类型</label>
                    <select class="form-select" id="viz-chart-type">
                        <option value="bar">柱状图</option>
                        <option value="line">折线图</option>
                        <option value="scatter">散点图</option>
                        <option value="hist">直方图</option>
                        <option value="box">箱线图</option>
                        <option value="pie">饼图</option>
                    </select>
                </div>
                <div class="form-group" style="flex:1;min-width:150px;">
                    <label class="form-label">X轴/标签列</label>
                    <select class="form-select" id="viz-x-col"></select>
                </div>
                <div class="form-group" style="flex:1;min-width:150px;">
                    <label class="form-label">Y轴/数值列</label>
                    <select class="form-select" id="viz-y-col"></select>
                </div>
            </div>
            <div class="form-group">
                <label class="form-label">标题</label>
                <input type="text" class="form-input" id="viz-title" placeholder="图表标题">
            </div>
            <button class="btn btn-primary" id="btn-generate-chart">生成图表</button>
        </div>

        <div class="card" id="viz-result-card" style="display:none;">
            <div class="card-title">📊 图表结果</div>
            <div id="viz-result"></div>
        </div>
    `;

    initVisualizationPage();
});

function initVisualizationPage() {
    loadVizDatasets();
    document.getElementById('viz-dataset-select').addEventListener('change', onVizDatasetChange);
    document.getElementById('btn-generate-chart').addEventListener('click', generateChart);
}

async function loadVizDatasets() {
    const select = document.getElementById('viz-dataset-select');
    try {
        const res = await API.get('/api/import/datasets');
        if (!res.success) throw new Error(res.error);
        select.innerHTML = '<option value="">-- 选择数据集 --</option>' +
            (res.data || []).map(d => `<option value="${d.id}">${Utils.escapeHtml(d.display_name)}</option>`).join('');
    } catch (e) {}
}

async function onVizDatasetChange() {
    const dsId = document.getElementById('viz-dataset-select').value;
    if (!dsId) return;
    try {
        const res = await API.get(`/api/import/datasets/${dsId}`);
        if (!res.success) throw new Error(res.error);
        const cols = res.data.preview ? res.data.preview.columns : [];
        const options = cols.map(c => `<option value="${Utils.escapeHtml(c)}">${Utils.escapeHtml(c)}</option>`).join('');
        document.getElementById('viz-x-col').innerHTML = options;
        document.getElementById('viz-y-col').innerHTML = options;
    } catch (e) {}
}

async function generateChart() {
    const dsId = document.getElementById('viz-dataset-select').value;
    if (!dsId) { Toast.warning('请选择数据集'); return; }

    const btn = document.getElementById('btn-generate-chart');
    btn.disabled = true;
    btn.textContent = '生成中...';

    try {
        // 获取数据
        const dataRes = await API.get(`/api/import/datasets/${dsId}/data?page=1&page_size=500`);
        if (!dataRes.success) throw new Error(dataRes.error);

        const chartType = document.getElementById('viz-chart-type').value;
        const xCol = document.getElementById('viz-x-col').value;
        const yCol = document.getElementById('viz-y-col').value;
        const title = document.getElementById('viz-title').value || '';

        const rows = dataRes.data.rows;
        const cols = dataRes.data.columns;

        // 构建图表数据
        const chartData = {
            x: rows.map(r => r[cols.indexOf(xCol)]),
            y: rows.map(r => parseFloat(r[cols.indexOf(yCol)]) || 0),
            title: title,
            x_label: xCol,
            y_label: yCol,
        };

        // 通过服务端生成图表
        const chartRes = await API.post('/api/visualize/render', {
            chart_type: chartType,
            data: chartData,
            config: {
                title: title,
                x_label: xCol,
                y_label: yCol,
                width: 10,
                height: 6,
                format: 'png',
            },
        });

        const resultCard = document.getElementById('viz-result-card');
        const resultDiv = document.getElementById('viz-result');

        if (chartRes.success && chartRes.data && chartRes.data.image_path) {
            resultCard.style.display = 'block';
            resultDiv.innerHTML = `<img src="/api/export/chart/view?path=${encodeURIComponent(chartRes.data.image_path)}"
                style="max-width:100%;border-radius:8px;box-shadow:var(--shadow);" alt="chart">`;
        } else {
            // 在浏览器端用表格展示（无服务端渲染时的后备方案）
            resultCard.style.display = 'block';
            resultDiv.innerHTML = `
                <p class="text-warning">⚠️ 服务端图表渲染不可用，显示数据预览</p>
                ${Utils.buildTable(cols, rows, {maxRows: 20})}`;
        }
    } catch (e) {
        Toast.error(e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = '生成图表';
    }
}
