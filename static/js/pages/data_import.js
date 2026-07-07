/**
 * 数据导入页面
 */
App.register('/import', (container) => {
    container.innerHTML = `
        <h1 class="page-title">📥 数据导入</h1>
        <p class="page-desc">支持 Excel (.xlsx/.xls) 和 CSV 文件，自动检测编码和列类型</p>

        <!-- 上传区域 -->
        <div class="card">
            <div class="upload-zone" id="upload-zone">
                <div class="upload-icon">📂</div>
                <div class="upload-text">点击或拖拽文件到这里</div>
                <div class="upload-hint">支持 .xlsx .xls .csv 格式，最大 500MB</div>
            </div>
            <input type="file" id="file-input" accept=".xlsx,.xls,.csv" style="display:none;">
            <div id="upload-progress" style="display:none;margin-top:12px;">
                <div class="flex-between mb-8">
                    <span id="upload-filename"></span>
                    <span class="text-sm" id="upload-percent">0%</span>
                </div>
                <div class="progress-bar-container">
                    <div class="progress-bar-fill" id="progress-fill"></div>
                </div>
            </div>
        </div>

        <!-- 预览区域 -->
        <div class="card" id="preview-card" style="display:none;">
            <div class="flex-between mb-16">
                <div class="card-title" style="margin-bottom:0;">📋 数据预览</div>
                <div class="flex-row">
                    <span class="text-sm text-muted" id="preview-info"></span>
                    <button class="btn btn-primary" id="btn-import">确认导入</button>
                    <button class="btn btn-outline" id="btn-cancel">取消</button>
                </div>
            </div>
            <div id="sheet-tabs" class="tabs"></div>
            <div id="preview-content"></div>
        </div>

        <!-- 已导入数据集列表 -->
        <div class="card">
            <div class="card-title">📦 已导入的数据集</div>
            <div id="datasets-list"><p class="text-muted">加载中...</p></div>
        </div>
    `;

    initImportPage();
});

let _currentPreviewData = null;
let _currentFileId = null;

function initImportPage() {
    // 上传区域事件
    const uploadZone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('file-input');

    uploadZone.addEventListener('click', () => fileInput.click());
    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('drag-over');
    });
    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('drag-over');
    });
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) handleFileSelect(file);
    });

    fileInput.addEventListener('change', () => {
        const file = fileInput.files[0];
        if (file) handleFileSelect(file);
    });

    // 确认导入按钮
    document.getElementById('btn-import').addEventListener('click', () => confirmImport());
    document.getElementById('btn-cancel').addEventListener('click', () => resetPreview());

    // 加载已有数据集
    loadDatasets();
}

async function handleFileSelect(file) {
    // 检查扩展名
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['xlsx', 'xls', 'csv'].includes(ext)) {
        Toast.error('不支持的文件格式，请选择 Excel 或 CSV 文件');
        return;
    }

    // 显示上传进度
    const progressDiv = document.getElementById('upload-progress');
    const progressFill = document.getElementById('progress-fill');
    const uploadPercent = document.getElementById('upload-percent');
    const uploadFilename = document.getElementById('upload-filename');

    progressDiv.style.display = 'block';
    uploadFilename.textContent = file.name;
    uploadPercent.textContent = '0%';
    progressFill.style.width = '0%';

    try {
        // 上传文件
        const uploadRes = await API.upload('/api/files/upload', file, (pct) => {
            uploadPercent.textContent = pct + '%';
            progressFill.style.width = pct + '%';
        });

        if (!uploadRes.success) {
            throw new Error(uploadRes.error || '上传失败');
        }

        _currentFileId = uploadRes.data.file_id;
        Toast.success('文件上传成功');

        // 获取预览
        const previewRes = await API.get(`/api/import/preview/${_currentFileId}?rows=100`);
        if (!previewRes.success) {
            throw new Error(previewRes.error || '预览失败');
        }

        _currentPreviewData = previewRes.data;
        renderPreview(previewRes.data);

    } catch (e) {
        Toast.error(e.message);
        progressDiv.style.display = 'none';
    }
}

function renderPreview(data) {
    const previewCard = document.getElementById('preview-card');
    const previewInfo = document.getElementById('preview-info');
    const sheetTabs = document.getElementById('sheet-tabs');
    const previewContent = document.getElementById('preview-content');

    previewCard.style.display = 'block';

    if (data.type === 'excel') {
        previewInfo.textContent = `${data.sheet_names.length} 个Sheet`;
        renderExcelPreview(data);
    } else if (data.type === 'csv') {
        previewInfo.textContent = `编码: ${data.encoding || 'auto'} | ${data.row_count_preview || 0} 行预览`;
        sheetTabs.innerHTML = '';
        previewContent.innerHTML = Utils.buildTable(
            data.columns,
            data.rows,
            { maxRows: 50 }
        );
    }
}

function renderExcelPreview(data) {
    const sheetTabs = document.getElementById('sheet-tabs');
    const previewContent = document.getElementById('preview-content');

    // 切换标签页时记住当前 sheet
    sheetTabs.innerHTML = data.sheet_names.map((name, i) =>
        `<div class="tab ${i === 0 ? 'active' : ''}" data-sheet="${Utils.escapeHtml(name)}">${Utils.escapeHtml(name)}</div>`
    ).join('');

    // 默认显示第一个 sheet
    showSheetPreview(data, data.sheet_names[0]);

    // Tab 切换
    sheetTabs.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', () => {
            sheetTabs.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            showSheetPreview(data, tab.dataset.sheet);
        });
    });
}

function showSheetPreview(data, sheetName) {
    const previewContent = document.getElementById('preview-content');
    const sheet = data.sheets[sheetName];
    if (sheet) {
        previewContent.innerHTML = Utils.buildTable(
            sheet.columns,
            sheet.rows,
            { maxRows: 50 }
        );
    }
}

function resetPreview() {
    _currentPreviewData = null;
    _currentFileId = null;
    document.getElementById('preview-card').style.display = 'none';
    document.getElementById('upload-progress').style.display = 'none';
    document.getElementById('file-input').value = '';
}

async function confirmImport() {
    if (!_currentFileId || !_currentPreviewData) {
        Toast.warning('请先选择文件');
        return;
    }

    const btn = document.getElementById('btn-import');
    btn.disabled = true;
    btn.textContent = '导入中...';

    try {
        let result;
        if (_currentPreviewData.type === 'csv') {
            result = await API.post(`/api/import/csv/${_currentFileId}`, {
                delimiter: ',',
                encoding: 'auto',
                has_header: true,
            });
        } else {
            result = await API.post(`/api/import/excel/${_currentFileId}`, {
                sheet_names: null,  // 导入所有 sheet
            });
        }

        if (!result.success) {
            throw new Error(result.error || '导入失败');
        }

        Toast.success(`成功导入 ${result.data.total_sheets || result.data.datasets.length} 个数据集`);
        resetPreview();
        loadDatasets();  // 刷新列表

    } catch (e) {
        Toast.error(e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = '确认导入';
    }
}

async function loadDatasets() {
    const container = document.getElementById('datasets-list');
    try {
        const res = await API.get('/api/import/datasets');
        if (!res.success) throw new Error(res.error);

        const datasets = res.data || [];
        if (datasets.length === 0) {
            container.innerHTML = '<p class="text-muted">暂无导入的数据集</p>';
            return;
        }

        container.innerHTML = `
            <div class="table-container">
            <table class="data-table">
                <thead><tr>
                    <th>名称</th><th>来源</th><th>行数</th><th>列数</th><th>导入时间</th><th>操作</th>
                </tr></thead>
                <tbody>
                ${datasets.map(d => `
                    <tr>
                        <td><strong>${Utils.escapeHtml(d.display_name)}</strong></td>
                        <td>${Utils.escapeHtml(d.sheet_name || '-')}</td>
                        <td>${d.row_count || 0}</td>
                        <td>${d.col_count || 0}</td>
                        <td class="text-sm">${Utils.formatDate(d.created_at)}</td>
                        <td>
                            <button class="btn btn-sm btn-outline" onclick="viewDataset(${d.id})">预览</button>
                            <button class="btn btn-sm btn-danger" onclick="deleteDataset(${d.id}, '${Utils.escapeHtml(d.display_name)}')">删除</button>
                        </td>
                    </tr>
                `).join('')}
                </tbody>
            </table>
            </div>`;
    } catch (e) {
        container.innerHTML = `<p class="text-danger">加载失败: ${Utils.escapeHtml(e.message)}</p>`;
    }
}

async function viewDataset(id) {
    try {
        const res = await API.get(`/api/import/datasets/${id}`);
        if (!res.success) throw new Error(res.error);

        const d = res.data;
        const preview = d.preview;
        const modalHtml = `
            <div id="modal-overlay" style="position:fixed;top:0;left:0;right:0;bottom:0;
                background:rgba(0,0,0,0.4);z-index:999;display:flex;align-items:center;justify-content:center;"
                onclick="if(event.target===this)this.remove()">
                <div style="background:white;border-radius:12px;max-width:90vw;max-height:85vh;overflow:auto;padding:24px;">
                    <div class="flex-between mb-16">
                        <h3>${Utils.escapeHtml(d.display_name)}</h3>
                        <button class="btn btn-sm btn-outline" onclick="document.getElementById('modal-overlay').remove()">✕ 关闭</button>
                    </div>
                    <p class="text-sm text-muted mb-16">${d.row_count} 行 × ${d.col_count} 列</p>
                    ${preview ? Utils.buildTable(preview.columns, preview.rows, {maxRows: 100}) : '<p class="text-muted">无数据</p>'}
                </div>
            </div>`;
        document.body.insertAdjacentHTML('beforeend', modalHtml);
    } catch (e) {
        Toast.error(e.message);
    }
}

async function deleteDataset(id, name) {
    if (!confirm(`确定要删除数据集 "${name}" 吗？此操作不可恢复。`)) return;

    try {
        const res = await API.delete(`/api/import/datasets/${id}`);
        if (res.success) {
            Toast.success('数据集已删除');
            loadDatasets();
        } else {
            throw new Error(res.error);
        }
    } catch (e) {
        Toast.error(e.message);
    }
}
