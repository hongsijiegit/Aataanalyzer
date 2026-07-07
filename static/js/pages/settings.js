/**
 * 设置页面
 */
App.register('/settings', (container) => {
    container.innerHTML = `
        <h1 class="page-title">⚙️ 设置</h1>
        <p class="page-desc">应用偏好设置（存储在本地数据库中）</p>

        <div class="card">
            <div class="card-title">🖥️ 应用信息</div>
            <div class="text-sm">
                <div class="flex-between mb-8"><span>版本</span><span class="text-muted">v1.0.0</span></div>
                <div class="flex-between mb-8"><span>运行模式</span><span class="badge badge-success">离线模式</span></div>
                <div class="flex-between mb-8"><span>数据库位置</span><span class="text-muted">%LOCALAPPDATA%/DataAnalyzer/</span></div>
            </div>
        </div>

        <div class="card">
            <div class="card-title">📁 存储管理</div>
            <div class="text-sm mb-16">
                <p>上传文件将在 24 小时后自动清理。处理后生成的结果文件建议及时下载保存。</p>
            </div>
            <div class="flex-row">
                <button class="btn btn-outline" id="btn-cleanup-now">立即清理过期文件</button>
                <button class="btn btn-danger" id="btn-clear-all">清除所有临时文件</button>
            </div>
            <div id="cleanup-result" class="text-sm mt-8"></div>
        </div>

        <div class="card">
            <div class="card-title">📋 关于</div>
            <p class="text-sm text-muted">
                DataAnalyzer 是一款完全离线运行的本地数据分析工具。<br>
                支持 Excel/CSV 数据导入、PDF 转 Word、表格和图表数据提取、统计分析等功能。<br>
                所有数据均存储在本地，不会上传至互联网。
            </p>
        </div>
    `);

    initSettingsPage();
});

function initSettingsPage() {
    document.getElementById('btn-cleanup-now').addEventListener('click', async () => {
        try {
            const res = await API.post('/api/files/cleanup', {});
            if (res.success) {
                document.getElementById('cleanup-result').innerHTML =
                    `<span class="text-success">✅ 已清理 ${res.data.cleaned || 0} 个过期文件</span>`;
            }
        } catch (e) {
            document.getElementById('cleanup-result').innerHTML =
                `<span class="text-danger">清理失败: ${Utils.escapeHtml(e.message)}</span>`;
        }
    });

    document.getElementById('btn-clear-all').addEventListener('click', async () => {
        if (!confirm('确定清除所有临时文件？这不会删除已导入的数据集。')) return;
        try {
            const res = await API.post('/api/files/cleanup', { all: true });
            if (res.success) {
                document.getElementById('cleanup-result').innerHTML =
                    `<span class="text-success">✅ 已清除所有临时文件（${res.data.cleaned || 0} 个）</span>`;
            }
        } catch (e) {
            document.getElementById('cleanup-result').innerHTML =
                `<span class="text-danger">清除失败</span>`;
        }
    });
}
