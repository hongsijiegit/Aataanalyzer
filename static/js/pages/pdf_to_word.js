/**
 * PDF 转 Word 页面
 */
App.register('/pdf-to-word', (container) => {
    container.innerHTML = `
        <h1 class="page-title">📄 PDF 转 Word</h1>
        <p class="page-desc">将 PDF 文件转换为可编辑的 Word 文档，支持中文、保留布局</p>

        <div class="card">
            <div class="upload-zone" id="pdf-upload-zone">
                <div class="upload-icon">📄</div>
                <div class="upload-text">选择 PDF 文件</div>
                <div class="upload-hint">支持中文 PDF，最大 500MB</div>
            </div>
            <input type="file" id="pdf-file-input" accept=".pdf" style="display:none;">
        </div>

        <div class="card" id="convert-card" style="display:none;">
            <div class="flex-between mb-16">
                <div>
                    <strong id="convert-filename"></strong>
                    <span class="text-sm text-muted" style="margin-left:8px;" id="convert-filesize"></span>
                </div>
                <button class="btn btn-primary" id="btn-convert">开始转换</button>
            </div>
            <div id="convert-progress" style="display:none;">
                <div class="flex-between mb-8">
                    <span id="convert-status-text">处理中...</span>
                    <span class="text-sm" id="convert-percent">0%</span>
                </div>
                <div class="progress-bar-container">
                    <div class="progress-bar-fill" id="convert-progress-fill"></div>
                </div>
            </div>
            <div id="convert-result" style="display:none;margin-top:12px;"></div>
        </div>

        <div class="card">
            <div class="card-title">🕒 最近转换</div>
            <div id="recent-converts"><p class="text-muted">加载中...</p></div>
        </div>
    `;

    initPdfToWordPage();
});

let _currentPdfFileId = null;

function initPdfToWordPage() {
    const uploadZone = document.getElementById('pdf-upload-zone');
    const fileInput = document.getElementById('pdf-file-input');

    uploadZone.addEventListener('click', () => fileInput.click());
    uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
    uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) handlePdfFile(file);
    });
    fileInput.addEventListener('change', () => {
        const file = fileInput.files[0];
        if (file) handlePdfFile(file);
    });

    document.getElementById('btn-convert').addEventListener('click', startConvert);
    loadRecentConverts();
}

async function handlePdfFile(file) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        Toast.error('请选择 PDF 文件');
        return;
    }

    Toast.info('正在上传...');
    try {
        const res = await API.upload('/api/files/upload', file);
        if (!res.success) throw new Error(res.error);

        _currentPdfFileId = res.data.file_id;
        document.getElementById('convert-card').style.display = 'block';
        document.getElementById('convert-filename').textContent = file.name;
        document.getElementById('convert-filesize').textContent = Utils.formatSize(file.size);
        document.getElementById('convert-result').style.display = 'none';
        document.getElementById('convert-progress').style.display = 'none';
        Toast.success('文件上传成功');
    } catch (e) {
        Toast.error(e.message);
    }
}

async function startConvert() {
    if (!_currentPdfFileId) return;

    const btn = document.getElementById('btn-convert');
    const progressDiv = document.getElementById('convert-progress');
    btn.disabled = true;
    btn.textContent = '提交中...';
    progressDiv.style.display = 'block';

    try {
        const res = await API.post(`/api/pdf/to-word/${_currentPdfFileId}`, {
            preserve_layout: true,
        });
        if (!res.success) throw new Error(res.error);

        const taskId = res.data.task_id;

        // 轮询状态
        await API.pollTask(taskId, (status) => {
            document.getElementById('convert-progress-fill').style.width = (status.progress * 100) + '%';
            document.getElementById('convert-percent').textContent = Math.round(status.progress * 100) + '%';

            if (status.status === 'running') {
                document.getElementById('convert-status-text').textContent = '转换中...';
            }
        });

        // 完成
        document.getElementById('convert-status-text').textContent = '转换完成！';
        document.getElementById('convert-progress-fill').style.width = '100%';
        document.getElementById('convert-percent').textContent = '100%';

        const resultDiv = document.getElementById('convert-result');
        resultDiv.style.display = 'block';
        resultDiv.innerHTML = `
            <div class="flex-row">
                <span class="text-success">✅ 转换成功</span>
                <button class="btn btn-primary btn-sm" onclick="API.download('/api/tasks/${taskId}/download')">📥 下载 Word 文件</button>
            </div>`;

        Toast.success('PDF 转 Word 完成');
        loadRecentConverts();

    } catch (e) {
        Toast.error(e.message);
        document.getElementById('convert-status-text').textContent = '转换失败: ' + e.message;
    } finally {
        btn.disabled = false;
        btn.textContent = '开始转换';
    }
}

async function loadRecentConverts() {
    const container = document.getElementById('recent-converts');
    try {
        const res = await API.get('/api/tasks/?type=pdf_to_word&limit=10');
        if (!res.success) throw new Error(res.error);

        const tasks = (res.data || []).filter(t => t.task_type === 'pdf_to_word');
        if (tasks.length === 0) {
            container.innerHTML = '<p class="text-muted">暂无转换记录</p>';
            return;
        }

        container.innerHTML = tasks.map(t => `
            <div class="flex-between mb-8" style="padding:8px 0;border-bottom:1px solid var(--border);">
                <div>
                    <span class="text-sm">${Utils.formatDate(t.created_at)}</span>
                    <span style="margin-left:8px;">${Utils.statusBadge(t.status)}</span>
                </div>
                <div>
                    ${t.status === 'done' ? `<button class="btn btn-sm btn-primary" onclick="API.download('/api/tasks/${t.id}/download')">下载</button>` : ''}
                    <button class="btn btn-sm btn-outline" onclick="App.navigate('/history')">详情</button>
                </div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = `<p class="text-danger">加载失败: ${Utils.escapeHtml(e.message)}</p>`;
    }
}
