#!/bin/bash
# PP-OCR在线打印系统 - 环境检查与自动配置

echo "🔍 PP-OCR在线打印系统 - 环境检查"
echo "========================================"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 检查项结果
CHECKS_PASSED=0
CHECKS_FAILED=0

check_pass() {
    echo -e "${GREEN}✓${NC} $1"
    ((CHECKS_PASSED++))
}

check_fail() {
    echo -e "${RED}✗${NC} $1"
    ((CHECKS_FAILED++))
}

check_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# 1. 检查Python版本
echo "1️⃣  Python环境"
python3 --version 2>&1 | grep -Eo 'Python [0-9]+\.[0-9]+' || {
    check_fail "未找到Python3"
    PYTHON_VERSION=""
    continue
}
PYTHON_VERSION=$(python3 --version 2>&1 | grep -Eo '[0-9]+\.[0-9]+' | head -1)
check_pass "Python版本: $PYTHON_VERSION"

# 检查Python版本是否满足要求（建议3.8+）
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
    check_pass "Python版本满足要求 (≥3.8)"
elif [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 6 ]; then
    check_warn "Python版本为3.6，功能可能受限，建议升级到3.8+"
else
    check_fail "Python版本过低，需要3.6+，建议3.8+"
fi

# 2. 检查pip
echo ""
echo "2️⃣  Python包管理"
if python3 -m pip --version > /dev/null 2>&1; then
    PIP_VERSION=$(python3 -m pip --version | grep -Eo '[0-9]+\.[0-9]+' | head -1)
    check_pass "pip可用 (版本 $PIP_VERSION)"
else
    check_fail "pip不可用"
fi

# 3. 检查关键依赖
echo ""
echo "3️⃣  依赖包检查"

# Flask
if python3 -c "import flask" 2>/dev/null; then
    FLASK_VER=$(python3 -c "import flask; print(flask.__version__)")
    check_pass "Flask $FLASK_VER"
else
    check_fail "Flask未安装"
fi

# Pillow
if python3 -c "from PIL import Image" 2>/dev/null; then
    PILLOW_VER=$(python3 -c "from PIL import Image; print(Image.__version__ if hasattr(Image, '__version__') else '未知')")
    [ "$PILLOW_VER" = "未知" ] && PILLOW_VER=$(python3 -c "import PIL; print(PIL.__version__)")
    check_pass "Pillow $PILLOW_VER"
else
    check_fail "Pillow未安装"
fi

# PaddlePaddle
echo ""
echo "4️⃣  PaddlePaddle生态"
if python3 -c "import paddle" 2>/dev/null; then
    PADDLE_VER=$(python3 -c "import paddle; print(paddle.__version__)")
    check_pass "PaddlePaddle $PADDLE_VER"

    # GPU支持检查
    if python3 -c "import paddle; paddle.device.is_compiled_with_cuda()" 2>/dev/null | grep -q "True"; then
        check_pass "GPU加速可用"
    else
        check_warn "GPU加速不可用（CPU模式）"
    fi
else
    check_fail "PaddlePaddle未安装"
fi

# PaddleOCR
if python3 -c "from paddleocr import PaddleOCR" 2>/dev/null; then
    check_pass "PaddleOCR已安装"
else
    check_fail "PaddleOCR未安装"
fi

# 4. 检查项目文件
echo ""
echo "5️⃣  项目文件检查"
cd "$(dirname "$0")" 2>/dev/null || cd /home/admin/.openclaw/workspace/projects/ppocr-print-system

REQUIRED_FILES=(
    "app_simple.py"
    "templates/index.html"
    "static/css/style.css"
    "static/js/main.js"
    "requirements.txt"
    "start.sh"
    "README.md"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$file" ]; then
        check_pass "$file"
    else
        check_fail "$file"
    fi
done

# 检查目录
for dir in "uploads" "outputs/texts" "outputs/visualizations"; do
    if [ -d "$dir" ]; then
        check_pass "目录: $dir"
    else
        check_fail "目录: $dir (将自动创建)"
    fi
done

# 5. 检查OpenClaw skill集成
echo ""
echo "6️⃣  OpenClaw集成检查"
if [ -d "/home/admin/.openclaw/workspace/skills/paddle-ocr" ]; then
    check_pass "paddle-ocr skill已安装"
else
    check_fail "paddle-ocr skill未安装"
fi

# 6. 端口检查
echo ""
echo "7️⃣  端口检查"
PORT=${1:-5000}
if command -v netstat &> /dev/null; then
    if netstat -tuln | grep -q ":$PORT "; then
        check_warn "端口 $PORT 已被占用"
    else
        check_pass "端口 $PORT 可用"
    fi
elif command -v ss &> /dev/null; then
    if ss -tuln | grep -q ":$PORT "; then
        check_warn "端口 $PORT 已被占用"
    else
        check_pass "端口 $PORT 可用"
    fi
else
    check_warn "无法检查端口占用情况"
fi

# 总结
echo ""
echo "========================================"
echo "检查总结"
echo "========================================"
echo -e "通过: ${GREEN}$CHECKS_PASSED${NC}"
echo -e "失败: ${RED}$CHECKS_FAILED${NC}"
echo ""

if [ $CHECKS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✅ 系统就绪，可以启动服务器！${NC}"
    echo ""
    echo "启动命令:"
    echo "  ./start.sh"
    echo ""
    echo "或手动启动:"
    echo "  python3 app_simple.py"
    echo ""
    exit 0
else
    echo -e "${RED}❌ 发现问题，请根据上述提示修复：${NC}"
    echo ""
    echo "快速修复:"
    echo "  1. 安装依赖: pip install -r requirements.txt"
    echo "  2. 如果Python版本过低，建议升级到3.8+"
    echo "  3. 检查端口占用"
    echo ""
    exit 1
fi
