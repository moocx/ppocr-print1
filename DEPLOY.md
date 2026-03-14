# 快速部署指南

## 一、环境准备

### 1.1 检查Python
```bash
python3 --version
# 需要 Python 3.8 或更高版本
```

### 1.2 检查系统依赖（Linux）
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip python3-venv

# CentOS/RHEL
sudo yum install -y python3 python3-pip
```

## 二、安装依赖

### 选项A：使用启动脚本（推荐）
```bash
cd /home/admin/.openclaw/workspace/projects/ppocr-print-system
./start.sh
```

启动脚本会自动：
- ✅ 检查Python环境
- ✅ 安装Flask、Pillow
- ✅ 安装PaddlePaddle
- ✅ 安装PaddleOCR
- ✅ 创建必要目录
- ✅ 启动服务器

### 选项B：手动安装

```bash
# 1. 创建虚拟环境（可选）
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 如果上述失败，分步安装：
pip install flask==3.0.3
pip install pillow==10.3.0
pip install paddlepaddle==3.0.0
pip install paddleocr==3.0.0
```

## 三、运行系统

### 3.1 开发模式
```bash
cd /home/admin/.openclaw/workspace/projects/ppocr-print-system
python3 app.py
```
或指定端口：
```bash
PORT=8080 python3 app.py
```

### 3.2 生产模式（使用Gunicorn）
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### 3.3 使用systemd服务（推荐生产环境）
创建 `/etc/systemd/system/ppocr-print.service`：

```ini
[Unit]
Description=PP-OCR Print System
After=network.target

[Service]
Type=simple
User=admin
WorkingDirectory=/home/admin/.openclaw/workspace/projects/ppocr-print-system
ExecStart=/usr/bin/python3 /home/admin/.openclaw/workspace/projects/ppocr-print-system/app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启用并启动：
```bash
sudo systemctl daemon-reload
sudo systemctl enable ppocr-print
sudo systemctl start ppocr-print
sudo systemctl status ppocr-print
```

## 四、访问系统

1. 打开浏览器
2. 访问：http://localhost:5000（或服务器IP:5000）
3. 上传图片并开始识别

## 五、性能优化

### 5.1 GPU加速（仅NVIDIA GPU）
```bash
# 安装GPU版本
pip uninstall paddlepaddle -y
pip install paddlepaddle-gpu==3.0.0 -f https://www.paddlepaddle.org.cn/whl/linux/mkl/avx/stable.html

# 修改app.py中的设备设置为：
# ocr_engine = PaddleOCRWrapper(device='gpu:0', ...)
```

### 5.2 调整线程数
```bash
# 修改app.py最后的app.run()
app.run(host=host, port=port, debug=debug, threaded=True, processes=4)
```

### 5.3 缓存优化
- 首次运行会下载PP-OCR模型（约100MB）
- 模型会自动缓存到 `~/.paddleocr` 目录
- 后续启动无需重新下载

## 六、常见问题

### Q1: ModuleNotFoundError: No module named 'paddle'
**解决方案**: 重新安装PaddlePaddle
```bash
pip install paddlepaddle==3.0.0 --upgrade
```

### Q2: 识别速度慢
**解决方案**:
- 使用GPU加速（如果可用）
- 降低图片分辨率后再上传
- 启用高性能模式：`PaddleOCRWrapper(enable_hpi=True)`

### Q3: 内存不足
**解决方案**:
- 减小批量处理大小
- 使用移动端模型：`PP-OCRv5_mobile_det` / `PP-OCRv5_mobile_rec`
- 添加交换空间

### Q4: 无法访问（连接拒绝）
**解决方案**:
- 检查防火墙：`sudo ufw allow 5000`
- 检查是否绑定到正确IP
- 查看日志：`journalctl -u ppocr-print -f`

## 七、测试系统

```bash
# 1. 健康检查
curl http://localhost:5000/health

# 2. 测试OCR接口
curl -X POST -F "image=@/path/to/test.png" http://localhost:5000/api/ocr

# 3. 查看日志
tail -f logs/app.log  # 如果启用了日志
```

## 八、扩展功能

如果需要添加更多功能，可修改：

- **app.py** - 后端逻辑，添加新API
- **templates/index.html** - 前端页面布局
- **static/js/main.js** - 前端交互逻辑
- **static/css/style.css** - 样式定制

## 九、卸载

```bash
# 停止服务
sudo systemctl stop ppocr-print
sudo systemctl disable ppocr-print

# 删除文件
rm -rf /home/admin/.openclaw/workspace/projects/ppocr-print-system
```

## 十、技术支持

如有问题，请检查：
1. Python版本 ≥ 3.8
2. 所有依赖已正确安装
3. 端口5000未被占用
4. 有足够的磁盘空间（模型约100MB）

---

**系统已就绪！开始使用吧！** 🎉
