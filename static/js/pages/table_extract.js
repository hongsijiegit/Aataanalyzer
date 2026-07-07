/**
 * 表格提取页面
 */
App.register('/table-extract', (container) => {
    container.innerHTML = `
        <h1 class="page-title">📋 表格提取</h1>
        <p class="page-desc">从 PDF 或 Word 文档中自动检测并提取表格，导出为 Excel</p>

        <div class="card">
            <div class="upload-zone" id="table-upload-zone">
                <div class="upload-icon">📋</div>
                <div class="upload-text">选择 PDF 或 Word 文件</div>
                <div class="upload-hint">支持 .pdf .docx .doc 格式</div>
            </div>
            <input type="file" id="table-file-input" accept=".pdf,.docx,.doc" style="display:none;">
        </div>

        <div class="card" id="table-task-card" style="display:none;">
            <div class="flex-between mb-16">
                <strong id="table-task-filename"></strong>
                <button class="btn btn-primary" id="btn-extract-tables">开始提取</button>
            </div>
            <div id="table-task-progress" style="display:none;">
                <div class="progress-bar-container">
                    <div class="progress-bar-fill" id="table-progress-fill"></div>
                </div>
                <p class="text-sm text-muted mt-8" id="table-status-text">提取中...</p>
            </div>
            <div id="table-task-result" style="display:none;"></div>
        </div>

        <div class="card">
            <div class="card-title">📦 提取历史</div>
            <div id="table-history"><p class="text-muted">加载中...</p></div>
        </div>
    `;

    initTableExtractPage();
});

let _tableFileId = null;
let _tableFileType = null;

function initTableExtractPage() {
    const uploadZone = document.getElementById('table-upload-zone');
    const fileInput = document.getElementById('table-file-input');

    uploadZone.addEventListener('click', () => fileInput.click());
    uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
    uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        if (e.dataTransfer.files[0]) handleTableFile(e.dataTransfer.files[0]);
    });
    fileInput.addEventListener('change', () => {
        if (fileInput.files[0]) handleTableFile(fileInput.files[0]);
    });

    document.getElementById('btn-extract-tables').addEventListener('click', startTableExtract);
    loadTableHistory();
}

async function handleTableFile(file) {
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'docx', 'doc'].includes(ext)) {
        Toast.error('请选择 PDF 或 Word 文件');
        return;
    }

    try {
        const res = await API.upload('/api/files/upload', file);
        if (!res.success) throw new Error(res.error);

        _tableFileId = res.data.file_id;
        _tableFileType = res.data.file_type;

        document.getElementById('table-task-card').style.display = 'block';
        document.getElementById('table-task-filename').textContent = file.name;
        document.getElementById('table-task-result').style.display = 'none';
        document.getElementById('table-task-progress').style.display = 'none';
        Toast.success('文件上传成功');
    } catch (e) {
        Toast.error(e.message);
    }
}

async function startTableExtract() {
    if (!_tableFileId) return;

    const btn = document.getElementById('btn-extract-tables');
    btn.disabled = true;
    btn.textContent = '提取中...';

    const progressDiv = document.getElementById('table-task-progress');
    const statusText = document.getElementById('table-status-text');
    progressDiv.style.display = 'block';

    try {
        const url = _tableFileType === 'pdf'
            ? `/api/pdf/extract-tables/${_tableFileId}`
            : `/api/word/extract-tables/${_tableFileId}`;

        const res = await API.post(url, {});
        if (!res.success) throw new Error(res.error);

        const taskId = res.data.task_id;

        await API.pollTask(taskId, (status) => {
            const pct = Math.round(status.progress * 100);
            document.getElementById('table-progress-fill').style.width = pct + '%';
            statusText.textContent = status.status === 'running' ? `提取中... ${pct}%` : status.status;
        });

        // 获取结果详情
        const taskRes = await API.get(`/api/tasks/${taskId}`);
        const summary = taskRes.data.result_summary
            ? JSON.parse(taskRes.data.result_summary)
            : {};

        const resultDiv = document.getElementById('table-task-result');
        resultDiv.style.display = 'block';
        resultDiv.innerHTML = `
            <div class="flex-row mt-8">
                <span class="text-success">✅ 提取完成：检测到 ${summary.table_count || 0} 个表格</span>
                <button class="btn btn-primary btn-sm" onclick="API.download('/api/tasks/${taskId}/download')">📥 下载 Excel</button>
            </div>
            ${summary.tables ? `
                <div class="mt-8">
                    ${summary.tables.map(t => `
                        <div class="text-sm mb-4">
                            表格 ${t.index + 1}: ${t.rows} 行 × ${t.cols} 列 | 方法: ${t.method}
                            ${t.page ? ` | 第 ${t.page} 页` : ''}
                        </div>
                    `).join('')}
                </div>
            ` : ''}`;

        Toast.success(`成功提取 ${summary.table_count || 0} 个表格`);
        loadTableHistory();

    } catch (e) {
        Toast.error(e.message);
        statusText.textContent = '提取失败: ' + e.message;
    } finally {
        btn.disabled = false;
        btn.textContent = '开始提取';
    }
}

async function loadTableHistory() {
    const container = document.getElementById('table-history');
    try {
        const res = await API.get('/api/tasks/?type=table_extract&limit=10');
        if (!res.success) throw new Error(res.error);

        const tasks = res.data || [];
        if (tasks.length === 0) {
            container.innerHTML = '<p class="text-muted">暂无提取记录</p>';
            return;
        }

        container.innerHTML = tasks.map(t => `
            <div class="flex-between mb-8" style="padding:8px 0;border-bottom:1px solid var(--border);">
                <div>
                    <span class="text-sm">${Utils.formatDate(t.created_at)}</span>
                    <span style="margin-left:8px;">${Utils.statusBadge(t.status)}</span>
                    <span class="text-sm text-muted" style="margin-left:8px;">${t.result_summary ? JSON.parse(t.result_summary).table_count + ' 个表格' : ''}</span>
                </div>
                <div>
                    ${t.status === 'done' ? `<button class="btn btn-sm btn-primary" onclick="API.download('/api/tasks/${t.id}/download')">下载</button>` : ''}
                </div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = `<p class="text-danger">加载失败</p>`;
    }
}
