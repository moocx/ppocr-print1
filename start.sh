#!/bin/bash
# PP-OCR在线打印系统启动脚本

echo "🚀 启动 PP-OCR在线打印系统..."
echo ""

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python3，请先安装Python 3.8+"
    exit 1
fi

# 检查依赖是否安装
echo "📦 检查依赖..."
python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  依赖未安装，正在安装..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ 依赖安装失败，请手动安装：pip install -r requirements.txt"
        exit 1
    fi
    echo "✅ 依赖安装完成"
fi

# 检查PaddlePaddle
python3 -c "import paddle" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  PaddlePaddle未安装，正在安装CPU版本..."
    pip install paddlepaddle==3.0.0
    if [ $? -ne 0 ]; then
        echo "❌ PaddlePaddle安装失败，请手动安装：pip install paddlepaddle==3.0.0"
        exit 1
    fi
fi

# 检查PaddleOCR
python3 -c "from paddleocr import PaddleOCR" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  PaddleOCR未安装，正在安装..."
    pip install paddleocr==3.0.0
    if [ $? -ne 0 ]; then
        echo "❌ PaddleOCR安装失败，请手动安装：pip install paddleocr==3.0.0"
        exit 1
    fi
fi

# 创建必要的目录
echo "📁 创建目录..."
mkdir -p uploads outputs/texts outputs/visualizations

# 启动服务器
echo ""
echo "✅ 系统就绪！"
echo "📍 启动服务器..."
echo "   地址: http://localhost:5000"
echo "   端口: ${PORT:-5000}"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

PORT=${PORT:-5000}
python3 app.py --host=0.0.0.0 --port=$PORT
