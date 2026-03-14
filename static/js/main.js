/**
 * PP-OCR在线打印系统 - 前端脚本
 */

// 全局状态
const state = {
    currentFile: null,
    previewUrl: null,
    recognitionResult: null,
    isLoading: false
};

// DOM元素引用
const elements = {
    uploadArea: document.getElementById('uploadArea'),
    fileInput: document.getElementById('fileInput'),
    selectFileBtn: document.getElementById('selectFileBtn'),
    previewContainer: document.getElementById('previewContainer'),
    previewImage: document.getElementById('previewImage'),
    previewInfo: document.getElementById('previewInfo'),
    actionBar: document.getElementById('actionBar'),
    recognizeBtn: document.getElementById('recognizeBtn'),
    loadingSpinner: document.getElementById('loadingSpinner'),
    visualizationCard: document.getElementById('visualizationCard'),
    visualizationImg: document.getElementById('visualizationImg'),
    resultStats: document.getElementById('resultStats'),
    textCount: document.getElementById('textCount'),
    charCount: document.getElementById('charCount'),
    avgConfidence: document.getElementById('avgConfidence'),
    textOutput: document.getElementById('textOutput'),
    detailsContainer: document.getElementById('detailsContainer'),
    detailsTableBody: document.getElementById('detailsTableBody'),
    downloadCard: document.getElementById('downloadCard'),
    downloadJsonLink: document.getElementById('downloadJsonLink'),
    downloadTxtBtn: document.getElementById('downloadTxtBtn'),
    copyTextBtn: document.getElementById('copyTextBtn'),
    printBtn: document.getElementById('printBtn'),
    systemStatus: document.getElementById('systemStatus'),
    toastContainer: document.getElementById('toastContainer'),
    loadingOverlay: document.getElementById('loadingOverlay'),
    loadingText: document.getElementById('loadingText')
};

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    initUpload();
    checkSystemHealth();
});

// 检查系统健康状态
async function checkSystemHealth() {
    try {
        const response = await fetch('/health');
        const data = await response.json();

        const statusDot = elements.systemStatus.querySelector('.status-dot');
        const statusText = elements.systemStatus.querySelector('.status-text');

        if (data.ocr_available) {
            statusDot.classList.add('online');
            statusDot.classList.remove('offline');
            statusText.textContent = '系统就绪';
        } else {
            statusDot.classList.add('offline');
            statusDot.classList.remove('online');
            statusText.textContent = 'OCR服务未就绪';
            showToast('OCR服务未就绪，请检查后端配置', 'error');
        }
    } catch (error) {
        console.error('健康检查失败:', error);
        const statusDot = elements.systemStatus.querySelector('.status-dot');
        const statusText = elements.systemStatus.querySelector('.status-text');
        statusDot.classList.add('offline');
        statusText.textContent = '连接失败';
    }
}

// 初始化上传功能
function initUpload() {
    // 点击上传区域
    elements.uploadArea.addEventListener('click', () => {
        elements.fileInput.click();
    });

    // 选择文件按钮
    elements.selectFileBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        elements.fileInput.click();
    });

    // 文件选择变化
    elements.fileInput.addEventListener('change', handleFileSelect);

    // 拖拽上传
    elements.uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        elements.uploadArea.classList.add('dragover');
    });

    elements.uploadArea.addEventListener('dragleave', () => {
        elements.uploadArea.classList.remove('dragover');
    });

    elements.uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        elements.uploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });

    // 移除图片
    document.getElementById('removeImageBtn').addEventListener('click', resetUpload);

    // 识别按钮
    elements.recognizeBtn.addEventListener('click', performRecognition);

    // 输出操作按钮
    elements.copyTextBtn.addEventListener('click', copyText);
    elements.downloadTxtBtn.addEventListener('click', downloadTxt);
    elements.printBtn.addEventListener('click', printDocument);
}

// 处理文件选择
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

// 处理文件
function handleFile(file) {
    // 验证文件类型
    const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/bmp', 'image/gif', 'image/tiff', 'image/webp'];
    if (!allowedTypes.includes(file.type)) {
        showToast('不支持的文件格式', 'error');
        return;
    }

    // 验证文件大小 (16MB)
    if (file.size > 16 * 1024 * 1024) {
        showToast('文件大小超过16MB限制', 'error');
        return;
    }

    state.currentFile = file;

    // 创建预览URL
    if (state.previewUrl) {
        URL.revokeObjectURL(state.previewUrl);
    }
    state.previewUrl = URL.createObjectURL(file);

    // 显示预览
    elements.previewImage.src = state.previewUrl;
    elements.previewContainer.style.display = 'block';
    elements.actionBar.style.display = 'flex';

    // 更新预览信息
    const sizeInKB = (file.size / 1024).toFixed(2);
    const sizeInMB = (file.size / (1024 * 1024)).toFixed(2);
    const sizeDisplay = file.size > 1024 * 1024 ? `${sizeInMB} MB` : `${sizeInKB} KB`;
    elements.previewInfo.textContent = `${file.name} (${sizeDisplay})`;

    // 启用识别按钮
    elements.recognizeBtn.disabled = false;

    showToast('图片已选择', 'success');
}

// 重置上传
function resetUpload() {
    state.currentFile = null;
    if (state.previewUrl) {
        URL.revokeObjectURL(state.previewUrl);
        state.previewUrl = null;
    }
    state.recognitionResult = null;

    elements.fileInput.value = '';
    elements.previewContainer.style.display = 'none';
    elements.actionBar.style.display = 'none';
    elements.recognizeBtn.disabled = true;
    elements.visualizationCard.style.display = 'none';
    elements.resultStats.style.display = 'none';
    elements.textOutput.classList.remove('has-text');
    elements.textOutput.innerHTML = '<p class="placeholder-text">请先上传图片并进行识别</p>';
    elements.detailsContainer.style.display = 'none';
    elements.downloadCard.style.display = 'none';
    elements.copyTextBtn.disabled = true;
    elements.downloadTxtBtn.disabled = true;
    elements.printBtn.disabled = true;
}

// 执行OCR识别
async function performRecognition() {
    if (!state.currentFile || state.isLoading) return;

    state.isLoading = true;
    showLoading(true, '正在识别图片中的文字...');

    const formData = new FormData();
    formData.append('image', state.currentFile);

    try {
        const response = await fetch('/api/ocr', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (!result.success) {
            throw new Error(result.error || '识别失败');
        }

        state.recognitionResult = result;
        displayResult(result);
        showToast('识别完成！', 'success');

    } catch (error) {
        console.error('识别失败:', error);
        showToast(`识别失败: ${error.message}`, 'error');
    } finally {
        state.isLoading = false;
        showLoading(false);
    }
}

// 显示识别结果
function displayResult(result) {
    // 显示统计信息
    const detailCount = result.details ? result.details.length : 0;
    const totalChars = result.text ? result.text.length : 0;

    elements.textCount.textContent = detailCount;
    elements.charCount.textContent = totalChars;

    // 计算平均置信度
    if (result.details && result.details.length > 0) {
        const confidences = result.details
            .map(d => d.confidence)
            .filter(c => c !== null && c !== undefined);
        const avgConf = confidences.length > 0
            ? (confidences.reduce((a, b) => a + b, 0) / confidences.length * 100).toFixed(1)
            : 0;
        elements.avgConfidence.textContent = `${avgConf}%`;
    } else {
        elements.avgConfidence.textContent = 'N/A';
    }

    // 显示全文
    elements.textOutput.textContent = result.text || '未识别到文字';
    elements.textOutput.classList.add('has-text');

    // 显示可视化图片
    if (result.visualization_url) {
        elements.visualizationImg.src = result.visualization_url;
        elements.visualizationCard.style.display = 'block';
    }

    // 显示详细表格
    if (result.details && result.details.length > 0) {
        renderDetailsTable(result.details);
        elements.detailsContainer.style.display = 'block';
    } else {
        elements.detailsContainer.style.display = 'none';
    }

    // 显示下载链接
    if (result.files) {
        elements.downloadJsonLink.href = result.files.json;
        elements.downloadCard.style.display = 'block';
    }

    // 启用操作按钮
    elements.resultStats.style.display = 'grid';
    elements.copyTextBtn.disabled = false;
    elements.downloadTxtBtn.disabled = false;
    elements.printBtn.disabled = false;
}

// 渲染详细表格
function renderDetailsTable(details) {
    const tbody = elements.detailsTableBody;
    tbody.innerHTML = '';

    details.forEach((item, index) => {
        const row = document.createElement('tr');

        // 文本内容
        const textCell = document.createElement('td');
        textCell.textContent = item.text || '';
        textCell.title = item.text || '';

        // 置信度
        const confCell = document.createElement('td');
        if (item.confidence !== null && item.confidence !== undefined) {
            const confPercent = (item.confidence * 100).toFixed(1);
            confCell.innerHTML = `
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${confPercent}%"></div>
                    <span>${confPercent}%</span>
                </div>
            `;
        } else {
            confCell.textContent = 'N/A';
        }

        // 位置
        const bboxCell = document.createElement('td');
        if (item.bbox && item.bbox.length === 4) {
            const [x1, y1, x2, y2] = item.bbox;
            bboxCell.textContent = `[${Math.round(x1)},${Math.round(y1)}] - [${Math.round(x2)},${Math.round(y2)}]`;
        } else {
            bboxCell.textContent = '未知';
        }

        row.appendChild(textCell);
        row.appendChild(confCell);
        row.appendChild(bboxCell);
        tbody.appendChild(row);
    });
}

// 复制文本
async function copyText() {
    if (!state.recognitionResult) return;

    try {
        await navigator.clipboard.writeText(state.recognitionResult.text);
        showToast('文本已复制到剪贴板', 'success');
    } catch (error) {
        showToast('复制失败：请手动复制', 'error');
    }
}

// 下载TXT文件
async function downloadTxt() {
    if (!state.recognitionResult) return;

    try {
        const response = await fetch(state.recognitionResult.files.txt);
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);

        const a = document.createElement('a');
        a.href = url;
        a.download = `ocr_result_${Date.now()}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showToast('文件已下载', 'success');
    } catch (error) {
        showToast('下载失败', 'error');
    }
}

// 打印文档
function printDocument() {
    if (!state.recognitionResult) return;

    // 创建一个打印专用的窗口
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
        showToast('无法打开打印窗口，请检查浏览器设置', 'error');
        return;
    }

    const content = state.recognitionResult.text;
    const timestamp = new Date().toLocaleString('zh-CN');

    printWindow.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>OCR识别结果 - 打印</title>
            <style>
                body {
                    font-family: 'Inter', -apple-system, sans-serif;
                    padding: 2rem;
                    line-height: 1.8;
                    max-width: 800px;
                    margin: 0 auto;
                }
                .header {
                    border-bottom: 2px solid #333;
                    padding-bottom: 1rem;
                    margin-bottom: 2rem;
                }
                .header h1 {
                    margin: 0 0 0.5rem 0;
                    font-size: 1.5rem;
                }
                .meta {
                    color: #666;
                    font-size: 0.875rem;
                }
                .content {
                    white-space: pre-wrap;
                    word-wrap: break-word;
                    font-family: 'Monaco', 'Menlo', monospace;
                    font-size: 11pt;
                    line-height: 1.6;
                }
                .footer {
                    margin-top: 3rem;
                    padding-top: 1rem;
                    border-top: 1px solid #ddd;
                    font-size: 0.813rem;
                    color: #999;
                    text-align: center;
                }
                @media print {
                    body { padding: 1rem; }
                }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>OCR文字识别结果</h1>
                <div class="meta">
                    生成时间: ${timestamp} | 字符数: ${content.length}
                </div>
            </div>
            <div class="content">${escapeHtml(content)}</div>
            <div class="footer">
                PP-OCR在线打印系统 v1.0
            </div>
            <script>
                window.onload = () => {
                    window.print();
                    setTimeout(() => window.close(), 500);
                };
            </script>
        </body>
        </html>
    `);
    printWindow.document.close();
}

// HTML转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 显示/隐藏加载遮罩
function showLoading(show, text = '处理中...') {
    elements.loadingText.textContent = text;
    elements.loadingOverlay.style.display = show ? 'flex' : 'none';
}

// 显示Toast消息
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    let icon = '';
    switch (type) {
        case 'success': icon = '✅'; break;
        case 'error': icon = '❌'; break;
        case 'warning': icon = '⚠️'; break;
        default: icon = 'ℹ️';
    }

    toast.innerHTML = `
        <button class="toast-close" onclick="this.parentElement.remove()">×</button>
        <div style="display:flex; align-items:center; gap:0.5rem;">
            <span>${icon}</span>
            <span>${message}</span>
        </div>
    `;

    elements.toastContainer.appendChild(toast);

    // 3秒后自动消失
    setTimeout(() => {
        if (toast.parentElement) {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(100%)';
            setTimeout(() => toast.remove(), 300);
        }
    }, 3000);
}

// 页面离开时清理资源
window.addEventListener('beforeunload', () => {
    if (state.previewUrl) {
        URL.revokeObjectURL(state.previewUrl);
    }
});
