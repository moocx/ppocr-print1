# PP-OCR在线打印系统

一个基于 **PP-OCRv5** 的简单在线文字识别和打印系统，支持图片上传、高精度OCR识别、结果展示和一键打印。

## ✨ 特性

- 📤 **图片上传**：支持拖拽上传，支持 PNG、JPG、JPEG、BMP、GIF、TIFF、WebP 格式
- 🔤 **高精度OCR**：使用 PP-OCRv5 模型，支持中、英、日、韩等多种语言
- 📊 **实时可视化**：实时显示识别结果和标注图片
- 🖨️ **打印导出**：支持直接打印、下载TXT、导出JSON
- 🌐 **响应式界面**：美观的Web界面，支持移动端
- 🚀 **零依赖启动**：提供简化版本，无需安装Flask

## 🚀 快速开始

### 1️⃣ 环境检查

```bash
cd /home/admin/.openclaw/workspace/projects/ppocr-print-system
./check.sh
```

### 2️⃣ 安装依赖（按需）

```bash
# 如果检查显示缺少依赖
pip install -r requirements.txt
```

### 3️⃣ 启动服务

```bash
# 使用简化版本（无需Flask，推荐）
python app_simple.py

# 或使用启动脚本
./start.sh
```

### 4️⃣ 访问系统

打开浏览器：http://localhost:5000

## 📁 项目结构

```
ppocr-print-system/
├── app_simple.py       # 主程序（简化版，无需Flask）
├── app.py             # Flask版本
├── check.sh           # 环境检查脚本
├── start.sh           # 自动启动脚本
├── test.sh            # 测试脚本
├── requirements.txt   # 依赖列表
├── QUICKSTART.md      # 快速开始指南
├── DEPLOY.md          # 详细部署文档
│
├── templates/         # HTML模板
│   └── index.html
│
├── static/            # 静态资源
│   ├── css/style.css
│   └── js/main.js
│
├── uploads/           # 上传文件目录（自动创建）
├── outputs/           # 识别结果
│   ├── texts/
│   └── visualizations/
└── logs/              # 日志目录（自动创建）
```

## 💻 技术栈

- **后端**: Python 3.8+
- **OCR引擎**: PaddlePaddle PP-OCRv5
- **Web框架**: 可选 Flask 3.x 或 内置 http.server
- **前端**: HTML5 + CSS3 + JavaScript (原生)
- **依赖**: paddlepaddle, paddleocr, pillow

## 📖 详细文档

| 文档 | 说明 |
|------|------|
| [QUICKSTART.md](QUICKSTART.md) | 快速开始指南（3步启动） |
| [DEPLOY.md](DEPLOY.md) | 完整部署文档（生产环境、Docker、systemd） |
| [SKILL.md](../skills/paddle-ocr/SKILL.md) | PaddleOCR技能详细使用说明 |

## 🔌 API接口

### POST /api/ocr
上传图片并识别

```bash
curl -X POST -F "image=@image.png" http://localhost:5000/api/ocr
```

响应：
```json
{
  "success": true,
  "text": "识别的全文",
  "details": [
    {"text": "文本块", "confidence": 0.95, "bbox": [x1,y1,x2,y2]}
  ],
  "files": {
    "json": "/api/download/xxx.json",
    "txt": "/api/download/xxx.txt"
  },
  "visualization_url": "/static/outputs/visualizations/xxx.png"
}
```

### GET /health
健康检查

```bash
curl http://localhost:5000/health
```

### GET /api/download/<filename>
下载识别结果文件

## 🛠️ 开发说明

### 修改OCR配置

编辑 `app_simple.py` 中的初始化参数：

```python
ocr_engine = PaddleOCRWrapper(
    lang='ch',                    # 语言：en/ch/chinese_cht/korean等
    ocr_version='PP-OCRv5',      # 模型版本
    device='cpu',                # 设备：cpu 或 gpu:0
    enable_hpi=False             # 高性能推理（GPU）
)
```

### 自定义样式

修改 `static/css/style.css` 调整界面样式。

### 扩展API

在 `app_simple.py` 的 `PPOCRHandler` 类中添加新的处理方法。

## ⚙️ 配置选项

通过环境变量配置（查看 `.env.example`）：

| 变量 | 说明 | 默认 |
|------|------|------|
| `PORT` | 服务端口 | 5000 |
| `FLASK_HOST` | 监听地址 | 0.0.0.0 |
| `OCR_LANG` | 识别语言 | ch |
| `OCR_VERSION` | 模型版本 | PP-OCRv5 |
| `OCR_DEVICE` | 计算设备 | cpu |

## 🐛 常见问题

**Q: 提示 "ModuleNotFoundError: No module named 'paddle'"**
A: 安装PaddlePaddle：`pip install paddlepaddle==2.4.2`

**Q: Python版本过低（3.6）**
A: 需要升级到Python 3.8+，或者使用系统当前版本可能部分功能受限

**Q: 识别速度慢**
A: 使用GPU加速：安装 `paddlepaddle-gpu` 并设置 `device='gpu:0'`

**Q: 端口被占用**
A: 更换端口：`PORT=8080 python3 app_simple.py`

**Q: 想用生产级服务器**
A: 参考 `DEPLOY.md` 使用Gunicorn或systemd部署

## 📝 开发日志

- **2026-03-14**: 创建项目初始版本
  - 实现基础OCR识别功能
  - 提供Web界面
  - 支持打印和导出

## 📄 许可证

MIT License

---

**开始使用**: 运行 `./check.sh && python3 app_simple.py` 🎉
