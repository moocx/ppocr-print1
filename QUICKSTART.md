# PP-OCR在线打印系统 - 快速开始

## 项目概述

这是一个基于PP-OCRv5的简单在线文字识别和打印系统，提供：
- 📤 图片上传（拖拽/点击）
- 🔤 高精度OCR识别（支持中英日韩等）
- 📊 实时可视化展示
- 🖨️ 一键打印/导出
- 🌐 完整的Web界面

## 系统要求

- **Python**: 3.8+ 推荐（支持3.6+）
- **操作系统**: Linux / macOS / Windows
- **内存**: ≥ 2GB（首次运行会下载模型约100MB）
- **磁盘**: ≥ 500MB 可用空间

## 快速部署（3步）

### 1️⃣ 进入项目目录

```bash
cd /home/admin/.openclaw/workspace/projects/ppocr-print-system
```

### 2️⃣ 运行环境检查

```bash
./check.sh
```

### 3️⃣ 安装依赖（如果检查未通过）

```bash
# 安装到用户目录
python3 -m pip install --user -r requirements.txt
```

### 4️⃣ 启动服务器

```bash
# 方式1：使用启动脚本（推荐）
./start.sh

# 方式2：直接运行
python3 app_simple.py

# 指定端口
PORT=8080 python3 app_simple.py
```

### 5️⃣ 访问系统

打开浏览器访问：http://localhost:5000

## 项目结构

```
ppocr-print-system/
├── app.py              # Flask版本（需要Flask）
├── app_simple.py       # 简化版本（仅标准库）
├── start.sh            # 启动脚本（自动检查依赖）
├── check.sh            # 环境检查脚本
├── test.sh             # 测试脚本
├── requirements.txt    # Python依赖
├── README.md           # 详细文档
├── DEPLOY.md           # 部署指南
│
├── templates/          # 页面模板
│   └── index.html      # 主界面
│
├── static/             # 静态资源
│   ├── css/
│   │   └── style.css   # 样式
│   └── js/
│       └── main.js     # 前端逻辑
│
├── uploads/            # 上传图片（自动创建）
├── outputs/            # 识别结果
│   ├── texts/         # 文本文件
│   └── visualizations/ # 标注图片
└── logs/              # 日志（自动创建）
```

## 选择启动文件

- **app_simple.py** - 推荐！仅使用Python标准库，无需安装Flask
- **app.py** - Flask版本，功能更丰富，需要安装Flask

如果Flask无法安装或Python版本较低（3.6），请使用 `app_simple.py`

## 常用命令

```bash
# 环境检查
./check.sh

# 启动服务器
python3 app_simple.py --host=0.0.0.0 --port=5000

# 测试服务
curl http://localhost:5000/health

# 查看日志
tail -f logs/app.log 2>/dev/null || echo "日志将在首次请求后生成"
```

## Docker部署（可选）

创建 `Dockerfile`：

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 5000
CMD ["python", "app_simple.py", "--host=0.0.0.0", "--port=5000"]
```

构建运行：
```bash
docker build -t ppocr-print .
docker run -p 5000:5000 ppocr-print
```

## 故障排除

### 问题1：ModuleNotFoundError: No module named 'flask'
**解决**: 使用 `app_simple.py` 而不是 `app.py`
```bash
python3 app_simple.py
```

### 问题2：ModuleNotFoundError: No module named 'paddle'
**解决**: 安装PaddlePaddle
```bash
# CPU版本
pip install paddlepaddle==2.4.2

# GPU版本（NVIDIA）
pip install paddlepaddle-gpu==2.4.2 -f https://www.paddlepaddle.org.cn/whl/linux/mkl/avx/stable.html
```

### 问题3：ModuleNotFoundError: No module named 'paddleocr'
**解决**: 安装PaddleOCR
```bash
pip install paddleocr==2.6.1.3
```

### 问题4：CUDA out of memory
**解决**: 使用移动端模型（修改app_simple.py）：
```python
ocr_engine = PaddleOCRWrapper(
    device='cpu',  # 使用CPU
    text_detection_model_name='PP-OCRv5_mobile_det',
    text_recognition_model_name='PP-OCRv5_mobile_rec'
)
```

### 问题5：端口5000被占用
**解决**: 更换端口
```bash
PORT=8080 python3 app_simple.py
```

## 生产部署

### 使用 systemd 服务（Linux）

```bash
sudo tee /etc/systemd/system/ppocr.service > /dev/null <<EOF
[Unit]
Description=PP-OCR Print System
After=network.target

[Service]
Type=simple
User=YOUR_USER
WorkingDirectory=/home/admin/.openclaw/workspace/projects/ppocr-print-system
ExecStart=/usr/bin/python3 /home/admin/.openclaw/workspace/projects/ppocr-print-system/app_simple.py --host=127.0.0.1 --port=5000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable ppocr
sudo systemctl start ppocr
sudo systemctl status ppocr
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 功能测试

### 自动测试
```bash
./test.sh
```

### 手动测试
```bash
# 1. 启动服务器
python3 app_simple.py &

# 2. 健康检查
curl http://localhost:5000/health

# 3. OCR接口测试（需要图片）
curl -X POST -F "image=@test.png" http://localhost:5000/api/ocr

# 4. 停止服务器
pkill -f "app_simple.py"
```

## 示例图片

项目不包含测试图片，您可以使用任意包含文字的图片进行测试：
- 截图
- 扫描文档
- 照片

推荐分辨率：≥ 300dpi，清晰无模糊

## 下一步

- 📖 阅读 [DEPLOY.md](DEPLOY.md) 了解详细部署选项
- 📚 阅读 [README.md](README.md) 了解功能特性
- 🔧 根据需要修改配置文件
- 🎨 自定义前端样式（修改 static/css/style.css）

## 需要帮助？

检查以下资源：
1. `DEPLOY.md` - 完整的部署选项和FAQ
2. `README.md` - 功能说明和API文档
3. 运行 `./check.sh` 诊断环境问题
4. 查看日志文件获取错误信息

---

**祝使用愉快！** 🚀
