/**
 * 首页 - 仪表盘
 */
App.register('/', (container) => {
    container.innerHTML = `
        <h1 class="page-title">📊 数据概览</h1>
        <p class="page-desc">欢迎使用 DataAnalyzer 本地数据分析工具</p>
        <div class="stats-grid" id="home-stats">
            <div class="stat-card">
                <div class="stat-value" id="stat-datasets">-</div>
                <div class="stat-label">已导入数据集</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="stat-files">-</div>
                <div class="stat-label">已上传文件</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="stat-tasks">-</div>
                <div class="stat-label">处理任务</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="stat-sessions">-</div>
                <div class="stat-label">分析会话</div>
            </div>
        </div>

        <div class="flex-row" style="gap:16px;">
            <div class="card" style="flex:1;">
                <div class="card-title">📋 最近的数据集</div>
                <div id="home-datasets"><p class="text-muted">加载中...</p></div>
            </div>
            <div class="card" style="flex:1;">
                <div class="card-title">⚡ 快速操作</div>
                <div class="flex-col" style="gap:8px;">
                    <button class="btn btn-primary w-full" onclick="App.navigate('/import')">
                        📥 导入数据
                    </button>
                    <button class="btn btn-outline w-full" onclick="App.navigate('/pdf-to-word')">
                        📄 PDF 转 Word
                    </button>
                    <button class="btn btn-outline w-full" onclick="App.navigate('/table-extract')">
                        📋 提取表格
                    </button>
                    <button class="btn btn-outline w-full" onclick="App.navigate('/analysis')">
                        🔬 统计分析
                    </button>
                </div>
            </div>
        </div>
    `;

    // 加载统计数据
    loadHomeStats();
});

async function loadHomeStats() {
    try {
        // 并行加载各项统计
        const [datasetsRes, filesRes, tasksRes, sessionsRes] = await Promise.allSettled([
            API.get('/api/import/datasets'),
            API.get('/api/files/'),
            API.get('/api/tasks/'),
            API.get('/api/analysis/sessions'),
        ]);

        document.getElementById('stat-datasets').textContent =
            datasetsRes.status === 'fulfilled' ? (datasetsRes.value.data || []).length : '0';
        document.getElementById('stat-files').textContent =
            filesRes.status === 'fulfilled' ? (filesRes.value.data || []).length : '0';
        document.getElementById('stat-tasks').textContent =
            tasksRes.status === 'fulfilled' ? (tasksRes.value.data || []).length : '0';
        document.getElementById('stat-sessions').textContent =
            sessionsRes.status === 'fulfilled' ? (sessionsRes.value.data || []).length : '0';

        // 渲染最近的数据集
        if (datasetsRes.status === 'fulfilled') {
            const datasets = (datasetsRes.value.data || []).slice(0, 5);
            const container = document.getElementById('home-datasets');
            if (datasets.length === 0) {
                container.innerHTML = '<p class="text-muted">暂无数据，请先<a href="#/import" onclick="App.navigate(\'/import\')">导入数据</a></p>';
            } else {
                container.innerHTML = datasets.map(d => `
                    <div class="flex-between mb-8" style="padding:8px 0;border-bottom:1px solid var(--border);">
                        <div>
                            <strong>${Utils.escapeHtml(d.display_name)}</strong>
                            <span class="text-muted text-sm" style="margin-left:8px;">${d.row_count || 0} 行 × ${d.col_count || 0} 列</span>
                        </div>
                        <div>
                            <button class="btn btn-sm btn-outline" onclick="App.navigate('/analysis')">分析</button>
                        </div>
                    </div>
                `).join('');
            }
        }
    } catch (e) {
        console.error('加载首页数据失败:', e);
    }
}
