/**
 * DataAnalyzer - 主应用 (SPA Router)
 */
const App = {
    /** 页面渲染函数注册表 */
    pages: {},

    /** 当前路由 */
    currentRoute: null,

    /**
     * 注册页面渲染函数
     * @param {string} route - 路由路径，如 '/import'
     * @param {function} renderFn - 渲染函数，接收容器元素
     */
    register(route, renderFn) {
        this.pages[route] = renderFn;
    },

    /**
     * 应用初始化
     */
    init() {
        // 监听 hash 变化
        window.addEventListener('hashchange', () => this._route());
        // 初始路由
        this._route();
    },

    /**
     * 路由处理
     */
    _route() {
        const hash = window.location.hash || '#/';
        const route = hash.replace('#', '') || '/';

        // 更新侧边栏高亮
        this._updateSidebar(route);

        // 渲染页面
        const container = document.getElementById('page-container');
        if (!container) return;

        container.innerHTML = '';

        const renderFn = this.pages[route];
        if (renderFn) {
            this.currentRoute = route;
            renderFn(container);
        } else {
            // 404 页面
            container.innerHTML = `
                <div class="empty-state">
                    <div class="icon">🔍</div>
                    <h3>页面未找到</h3>
                    <p>路由 "${route}" 不存在</p>
                </div>`;
        }
    },

    /**
     * 更新侧边栏导航高亮
     */
    _updateSidebar(route) {
        document.querySelectorAll('.nav-item').forEach(item => {
            const itemRoute = item.getAttribute('data-route');
            if (itemRoute === route) {
                item.classList.add('active');
            } else {
                item.classList.remove('active');
            }
        });
    },

    /**
     * 导航到指定路由
     */
    navigate(route) {
        window.location.hash = '#' + route;
    },
};

/**
 * Toast 消息工具
 */
const Toast = {
    show(message, type = 'info', duration = 3000) {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const el = document.createElement('div');
        el.className = `toast toast-${type}`;
        el.textContent = message;
        container.appendChild(el);

        setTimeout(() => {
            el.style.opacity = '0';
            el.style.transition = 'opacity 0.3s ease';
            setTimeout(() => el.remove(), 300);
        }, duration);
    },

    success(msg) { this.show(msg, 'success'); },
    error(msg) { this.show(msg, 'error', 5000); },
    warning(msg) { this.show(msg, 'warning'); },
    info(msg) { this.show(msg, 'info'); },
};

/**
 * 工具函数
 */
const Utils = {
    /**
     * 格式化文件大小
     */
    formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
    },

    /**
     * 格式化日期
     */
    formatDate(dateStr) {
        if (!dateStr) return '-';
        const d = new Date(dateStr);
        return d.toLocaleString('zh-CN');
    },

    /**
     * 转义 HTML
     */
    escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    },

    /**
     * 获取状态徽章 HTML
     */
    statusBadge(status) {
        const map = {
            'uploaded': 'badge-info',
            'pending': 'badge-gray',
            'running': 'badge-warning',
            'done': 'badge-success',
            'error': 'badge-danger',
        };
        const cls = map[status] || 'badge-gray';
        const labels = {
            'uploaded': '已上传',
            'pending': '等待中',
            'running': '处理中',
            'done': '已完成',
            'error': '失败',
        };
        return `<span class="badge ${cls}">${labels[status] || status}</span>`;
    },

    /**
     * 置信度样式类
     */
    confidenceClass(val) {
        if (val >= 0.8) return 'conf-high';
        if (val >= 0.4) return 'conf-medium';
        return 'conf-low';
    },

    /**
     * 构建表格 HTML
     */
    buildTable(columns, rows, options = {}) {
        if (!columns || columns.length === 0) {
            return '<p class="text-muted text-center">无数据</p>';
        }

        const maxRows = options.maxRows || 100;
        const displayRows = rows.slice(0, maxRows);
        const hasMore = rows.length > maxRows;

        let html = '<div class="table-container"><table class="data-table"><thead><tr>';
        for (const col of columns) {
            html += `<th>${this.escapeHtml(String(col))}</th>`;
        }
        html += '</tr></thead><tbody>';

        for (const row of displayRows) {
            html += '<tr>';
            if (Array.isArray(row)) {
                for (const cell of row) {
                    html += `<td>${this.escapeHtml(String(cell ?? ''))}</td>`;
                }
            } else if (typeof row === 'object') {
                for (const col of columns) {
                    html += `<td>${this.escapeHtml(String(row[col] ?? ''))}</td>`;
                }
            }
            html += '</tr>';
        }
        html += '</tbody></table></div>';

        if (hasMore) {
            html += `<p class="text-muted text-sm mt-8">显示前 ${maxRows} 行，共 ${rows.length} 行</p>`;
        }

        return html;
    },
};
