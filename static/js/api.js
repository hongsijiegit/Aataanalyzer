/**
 * API 请求封装
 * 所有请求统一走此模块
 */
const API = {
    BASE: '',

    /**
     * 通用请求方法
     */
    async request(method, url, options = {}) {
        const config = {
            method,
            headers: {},
            ...options,
        };

        // 如果传了 body 且不是 FormData，自动设置 Content-Type
        if (options.body && !(options.body instanceof FormData)) {
            config.headers['Content-Type'] = 'application/json';
            config.body = JSON.stringify(options.body);
        }

        // FormData 不设置 Content-Type（浏览器自动带 boundary）
        if (options.body instanceof FormData) {
            delete config.headers['Content-Type'];
        }

        try {
            const response = await fetch(this.BASE + url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `请求失败 (${response.status})`);
            }

            return data;
        } catch (err) {
            // 网络错误
            if (err.name === 'TypeError' && err.message === 'Failed to fetch') {
                throw new Error('无法连接到服务器，请确认程序已启动');
            }
            throw err;
        }
    },

    get(url) {
        return this.request('GET', url);
    },

    post(url, body) {
        return this.request('POST', url, { body });
    },

    put(url, body) {
        return this.request('PUT', url, { body });
    },

    delete(url) {
        return this.request('DELETE', url);
    },

    /**
     * 上传文件（带进度回调）
     */
    upload(url, file, onProgress) {
        return new Promise((resolve, reject) => {
            const formData = new FormData();
            formData.append('file', file);

            const xhr = new XMLHttpRequest();

            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable && onProgress) {
                    onProgress(Math.round((e.loaded / e.total) * 100));
                }
            });

            xhr.addEventListener('load', () => {
                try {
                    const data = JSON.parse(xhr.responseText);
                    if (xhr.status >= 200 && xhr.status < 300) {
                        resolve(data);
                    } else {
                        reject(new Error(data.error || `上传失败 (${xhr.status})`));
                    }
                } catch (e) {
                    reject(new Error('解析响应失败'));
                }
            });

            xhr.addEventListener('error', () => {
                reject(new Error('网络错误，上传失败'));
            });

            xhr.addEventListener('abort', () => {
                reject(new Error('上传已取消'));
            });

            xhr.open('POST', this.BASE + url);
            xhr.send(formData);
        });
    },

    /**
     * 轮询任务状态
     */
    async pollTask(taskId, onUpdate, interval = 1000) {
        while (true) {
            const res = await this.get(`/api/tasks/${taskId}/status`);
            const status = res.data;

            if (onUpdate) onUpdate(status);

            if (status.status === 'done') {
                return status;
            }
            if (status.status === 'error') {
                throw new Error(status.error_message || '任务执行失败');
            }

            await new Promise(r => setTimeout(r, interval));
        }
    },

    /**
     * 下载文件
     */
    download(url, filename) {
        const a = document.createElement('a');
        a.href = this.BASE + url;
        a.download = filename || '';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    },
};
