/**
 * 历史记录页面
 */
App.register('/history', (container) => {
    container.innerHTML = `
        <h1 class="page-title">🕒 历史记录</h1>
        <p class="page-desc">查看所有处理任务的历史记录</p>

        <div class="card">
            <div class="flex-row mb-16">
                <select class="form-select" id="history-filter-type" style="width:200px;">
                    <option value="">全部类型</option>
                    <option value="pdf_to_word">PDF 转 Word</option>
                    <option value="table_extract">表格提取</option>
                    <option value="chart_extract">图表提取</option>
                </select>
                <button class="btn btn-outline" id="btn-refresh-history">刷新</button>
                <button class="btn btn-danger btn-sm" id="btn-clear-done" style="margin-left:auto;">清除已完成</button>
            </div>
            <div id="history-list"><p class="text-muted">加载中...</p></div>
        </div>
    `);

    initHistoryPage();
});

function initHistoryPage() {
    document.getElementById('history-filter-type').addEventListener('change', loadHistory);
    document.getElementById('btn-refresh-history').addEventListener('click', loadHistory);
    document.getElementById('btn-clear-done').addEventListener('click', clearDoneTasks);
    loadHistory();
}

async function loadHistory() {
    const container = document.getElementById('history-list');
    const typeFilter = document.getElementById('history-filter-type').value;
    try {
        let url = '/api/tasks/?limit=50';
        if (typeFilter) url += '&type=' + typeFilter;

        const res = await API.get(url);
        if (!res.success) throw new Error(res.error);

        const tasks = res.data || [];
        if (tasks.length === 0) {
            container.innerHTML = '<p class="text-muted">暂无记录</p>';
            return;
        }

        container.innerHTML = tasks.map(t => {
            const typeLabels = { pdf_to_word: 'PDF转Word', table_extract: '表格提取', chart_extract: '图表提取' };
            let summary = '';
            try { if (t.result_summary) summary = JSON.parse(t.result_summary).table_count + ' 个表格'; } catch (e) {}

            return `
            <div class="flex-between mb-8" style="padding:10px 0;border-bottom:1px solid var(--border);">
                <div style="flex:1;">
                    <span class="badge badge-info" style="margin-right:8px;">${typeLabels[t.task_type] || t.task_type}</span>
                    ${Utils.statusBadge(t.status)}
                    <span class="text-sm text-muted" style="margin-left:8px;">${Utils.formatDate(t.created_at)}</span>
                    <span class="text-sm" style="margin-left:8px;">${summary}</span>
                    ${t.error_message ? `<span class="text-sm text-danger" style="margin-left:8px;">错误: ${Utils.escapeHtml(t.error_message)}</span>` : ''}
                </div>
                <div class="flex-row">
                    ${t.status === 'done' ? `<button class="btn btn-sm btn-primary" onclick="API.download('/api/tasks/${t.id}/download')">下载</button>` : ''}
                    <button class="btn btn-sm btn-danger" onclick="deleteTask('${t.id}')">删除</button>
                </div>
            </div>`;
        }).join('');
    } catch (e) {
        container.innerHTML = `<p class="text-danger">加载失败: ${Utils.escapeHtml(e.message)}</p>`;
    }
}

async function deleteTask(id) {
    if (!confirm('确定删除此任务？')) return;
    try {
        const res = await API.delete(`/api/tasks/${id}`);
        if (res.success) { Toast.success('已删除'); loadHistory(); }
        else throw new Error(res.error);
    } catch (e) { Toast.error(e.message); }
}

async function clearDoneTasks() {
    if (!confirm('确定清除所有已完成的任务？此操作不可恢复。')) return;
    try {
        const res = await API.get('/api/tasks/?status=done&limit=100');
        if (!res.success) throw new Error(res.error);
        const tasks = res.data || [];
        for (const t of tasks) {
            try { await API.delete(`/api/tasks/${t.id}`); } catch (e) {}
        }
        Toast.success(`已清除 ${tasks.length} 个任务`);
        loadHistory();
    } catch (e) { Toast.error(e.message); }
}
