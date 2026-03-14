#!/bin/bash
# PP-OCR在线打印系统 - 测试脚本

echo "🧪 PP-OCR在线打印系统 - 功能测试"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试计数器
TESTS_PASSED=0
TESTS_FAILED=0

# 测试函数
test_step() {
    echo -n "测试: $1 ... "
    if eval "$2" > /dev/null 2>&1; then
        echo -e "${GREEN}✓ 通过${NC}"
        ((TESTS_PASSED++))
        return 0
    else
        echo -e "${RED}✗ 失败${NC}"
        ((TESTS_FAILED++))
        return 1
    fi
}

# 1. 检查Python
echo "=== 环境检查 ==="
test_step "Python版本" "python3 --version | grep -E 'Python 3\.[89]|Python 3\.1[0-9]'"

# 2. 检查目录结构
echo ""
echo "=== 目录结构检查 ==="
test_step "项目根目录存在" "test -d /home/admin/.openclaw/workspace/projects/ppocr-print-system"
test_step "app.py存在" "test -f /home/admin/.openclaw/workspace/projects/ppocr-print-system/app.py"
test_step "templates目录存在" "test -d /home/admin/.openclaw/workspace/projects/ppocr-print-system/templates"
test_step "static目录存在" "test -d /home/admin/.openclaw/workspace/projects/ppocr-print-system/static"
test_step "uploads目录存在" "test -d /home/admin/.openclaw/workspace/projects/ppocr-print-system/uploads"

# 3. 检查关键文件
echo ""
echo "=== 关键文件检查 ==="
test_step "index.html模板存在" "test -f /home/admin/.openclaw/workspace/projects/ppocr-print-system/templates/index.html"
test_step "CSS样式文件存在" "test -f /home/admin/.openclaw/workspace/projects/ppocr-print-system/static/css/style.css"
test_step "JavaScript文件存在" "test -f /home/admin/.openclaw/workspace/projects/ppocr-print-system/static/js/main.js"
test_step "依赖文件存在" "test -f /home/admin/.openclaw/workspace/projects/ppocr-print-system/requirements.txt"
test_step "启动脚本存在" "test -f /home/admin/.openclaw/workspace/projects/ppocr-print-system/start.sh"

# 4. 检查依赖安装
echo ""
echo "=== 依赖包检查 ==="
test_step "Flask已安装" "python3 -c 'import flask' 2>/dev/null"
test_step "Pillow已安装" "python3 -c 'from PIL import Image' 2>/dev/null"
test_step "PaddlePaddle已安装" "python3 -c 'import paddle' 2>/dev/null"
test_step "PaddleOCR已安装" "python3 -c 'from paddleocr import PaddleOCR' 2>/dev/null"

# 5. 检查paddle-ocr技能
echo ""
echo "=== OpenClaw集成检查 ==="
test_step "paddle-ocr技能已安装" "test -d /home/admin/.openclaw/workspace/skills/paddle-ocr"
test_step "PaddleOCRWrapper可用" "python3 -c 'from skills.paddle_ocr.scripts.ocr import PaddleOCRWrapper; print(\"OK\")' 2>/dev/null | grep -q OK"

# 6. 启动测试
echo ""
echo "=== 启动测试 ==="
read -p "是否启动服务器进行完整测试？(y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "正在启动服务器..."
    cd /home/admin/.openclaw/workspace/projects/ppocr-print-system

    # 在后台启动服务器
    PORT=5001 python3 app.py > /tmp/ppocr_test.log 2>&1 &
    SERVER_PID=$!
    echo "服务器PID: $SERVER_PID"

    # 等待启动
    sleep 5

    # 测试健康检查端点
    echo -n "测试健康检查端点 ... "
    if curl -s http://localhost:5001/health > /dev/null; then
        echo -e "${GREEN}✓ 通过${NC}"
        ((TESTS_PASSED++))
    else
        echo -e "${RED}✗ 失败${NC}"
        ((TESTS_FAILED++))
    fi

    # 测试OCR接口（需要测试图片）
    echo -n "测试OCR接口 ... "
    if [ -f "/home/admin/.openclaw/workspace/projects/ppocr-print-system/test_image.png" ]; then
        if curl -s -X POST -F "image=@/home/admin/.openclaw/workspace/projects/ppocr-print-system/test_image.png" \
            http://localhost:5001/api/ocr | grep -q "success"; then
            echo -e "${GREEN}✓ 通过${NC}"
            ((TESTS_PASSED++))
        else
            echo -e "${RED}✗ 失败${NC}"
            ((TESTS_FAILED++))
        fi
    else
        echo -e "${YELLOW}⚠ 跳过（无测试图片）${NC}"
    fi

    # 停止服务器
    kill $SERVER_PID 2>/dev/null
    wait $SERVER_PID 2>/dev/null
    echo "服务器已停止"
fi

# 输出总结
echo ""
echo "================================"
echo "测试总结"
echo "================================"
echo -e "通过: ${GREEN}$TESTS_PASSED${NC}"
echo -e "失败: ${RED}$TESTS_FAILED${NC}"
echo "总计: $((TESTS_PASSED + TESTS_FAILED))"

if [ $TESTS_FAILED -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ 所有测试通过！系统已就绪。${NC}"
    echo ""
    echo "启动命令："
    echo "  cd /home/admin/.openclaw/workspace/projects/ppocr-print-system"
    echo "  ./start.sh"
    echo ""
    echo "或手动启动："
    echo "  python3 app.py"
    echo ""
    echo "然后访问："
    echo "  http://localhost:5000"
    exit 0
else
    echo ""
    echo -e "${RED}❌ 部分测试失败，请检查上述错误。${NC}"
    exit 1
fi
