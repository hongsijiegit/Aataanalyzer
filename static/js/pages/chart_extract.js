/**
 * 图表数据提取页面
 */
App.register('/chart-extract', (container) => {
    container.innerHTML = `
        <h1 class="page-title">📈 图表数据提取</h1>
        <p class="page-desc">从 Word 和 PDF 文档中提取图表背后的数据，转为 Excel 格式</p>

        <div class="card">
            <div class="upload-zone" id="chart-upload-zone">
                <div class="upload-icon">📈</div>
                <div class="upload-text">选择包含图表的 PDF 或 Word 文件</div>
                <div class="upload-hint">Word 原生图表数据提取准确率较高；PDF 光栅图表为实验性功能</div>
            </div>
            <input type="file" id="chart-file-input" accept=".pdf,.docx,.doc" style="display:none;">
        </div>

        <div class="card" id="chart-task-card" style="display:none;">
            <div class="flex-between mb-16">
                <strong id="chart-task-filename"></strong>
                <button class="btn btn-primary" id="btn-extract-charts">开始提取</button>
            </div>
            <div id="chart-task-progress" style="display:none;">
                <div class="progress-bar-container">
                    <div class="progress-bar-fill" id="chart-progress-fill"></div>
                </div>
                <p class="text-sm text-muted mt-8" id="chart-status-text">提取中...</p>
            </div>
            <div id="chart-task-result" style="display:none;"></div>
        </div>

        <div class="card">
            <div class="card-title">📦 提取历史</div>
            <div id="chart-history"><p class="text-muted">加载中...</p></div>
        </div>
    `;

    initChartExtractPage();
});

let _chartFileId = null;
let _chartFileType = null;

function initChartExtractPage() {
    const uploadZone = document.getElementById('chart-upload-zone');
    const fileInput = document.getElementById('chart-file-input');

    uploadZone.addEventListener('click', () => fileInput.click());
    uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
    uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        if (e.dataTransfer.files[0]) handleChartFile(e.dataTransfer.files[0]);
    });
    fileInput.addEventListener('change', () => {
        if (fileInput.files[0]) handleChartFile(fileInput.files[0]);
    });

    document.getElementById('btn-extract-charts').addEventListener('click', startChartExtract);
    loadChartHistory();
}

async function handleChartFile(file) {
    const ext = file.name.split('.').pop().toLowerCase();
    try {
        const res = await API.upload('/api/files/upload', file);
        if (!res.success) throw new Error(res.error);

        _chartFileId = res.data.file_id;
        _chartFileType = res.data.file_type;
        document.getElementById('chart-task-card').style.display = 'block';
        document.getElementById('chart-task-filename').textContent = file.name;
        document.getElementById('chart-task-result').style.display = 'none';
        document.getElementById('chart-task-progress').style.display = 'none';
        Toast.success('文件上传成功');
    } catch (e) {
        Toast.error(e.message);
    }
}

async function startChartExtract() {
    if (!_chartFileId) return;

    const btn = document.getElementById('btn-extract-charts');
    btn.disabled = true;
    btn.textContent = '提取中...';
    document.getElementById('chart-task-progress').style.display = 'block';

    try {
        const url = _chartFileType === 'pdf'
            ? `/api/pdf/extract-charts/${_chartFileId}`
            : `/api/word/extract-charts/${_chartFileId}`;

        const res = await API.post(url, {});
        if (!res.success) throw new Error(res.error);

        const taskId = res.data.task_id;
        await API.pollTask(taskId, (status) => {
            document.getElementById('chart-progress-fill').style.width = Math.round(status.progress * 100) + '%';
            document.getElementById('chart-status-text').textContent =
                status.status === 'running' ? '提取中...' : status.status;
        });

        const taskRes = await API.get(`/api/tasks/${taskId}`);
        const summary = taskRes.data.result_summary
            ? JSON.parse(taskRes.data.result_summary)
            : {};

        const resultDiv = document.getElementById('chart-task-result');
        resultDiv.style.display = 'block';
        resultDiv.innerHTML = `
            <div class="flex-row mt-8">
                <span class="text-success">✅ 提取完成：检测到 ${summary.chart_count || 0} 个图表</span>
                <button class="btn btn-primary btn-sm" onclick="API.download('/api/tasks/${taskId}/download')">📥 下载 Excel</button>
            </div>
            ${summary.charts ? summary.charts.map(c => `
                <div class="mt-8 text-sm">
                    图表 ${c.index + 1}:
                    类型: ${c.chart_type || 'unknown'} |
                    方法: ${c.extraction_method || 'unknown'} |
                    置信度: <span class="${Utils.confidenceClass(c.confidence || 0)}">${Math.round((c.confidence || 0) * 100)}%</span>
                </div>
            `).join('') : ''}`;

        Toast.success(`处理完成`);
        loadChartHistory();
    } catch (e) {
        Toast.error(e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = '开始提取';
    }
}

async function loadChartHistory() {
    const container = document.getElementById('chart-history');
    try {
        const res = await API.get('/api/tasks/?type=chart_extract&limit=10');
        if (!res.success) throw new Error(res.error);

        const tasks = res.data || [];
        if (tasks.length === 0) {
            container.innerHTML = '<p class="text-muted">暂无提取记录</p>';
            return;
        }

        container.innerHTML = tasks.map(t => `
            <div class="flex-between mb-8" style="padding:8px 0;border-bottom:1px solid var(--border);">
                <div><span class="text-sm">${Utils.formatDate(t.created_at)}</span> ${Utils.statusBadge(t.status)}</div>
                <div>
                    ${t.status === 'done' ? `<button class="btn btn-sm btn-primary" onclick="API.download('/api/tasks/${t.id}/download')">下载</button>` : ''}
                </div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = '<p class="text-danger">加载失败</p>';
    }
}
