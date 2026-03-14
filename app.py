#!/usr/bin/env python3
"""
PP-OCR在线打印系统
基于Flask的简单Web应用，提供图片上传、OCR识别和打印功能
"""

import os
import uuid
import json
from datetime import datetime
from flask import Flask, request, render_template, send_file, jsonify, url_for, send_from_directory
from werkzeug.utils import secure_filename
from PIL import Image
import sys
import logging

# 添加skills路径到系统路径
sys.path.insert(0, '/home/admin/.openclaw/workspace/skills')

try:
    from paddle_ocr.scripts.ocr import PaddleOCRWrapper
    OCR_AVAILABLE = True
except ImportError as e:
    print(f"警告: 无法导入PaddleOCRWrapper: {e}")
    print("请确保已正确安装paddle-ocr技能")
    OCR_AVAILABLE = False

# 配置
app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'gif', 'tiff', 'webp'}

# 创建必要的目录
for folder in [app.config['UPLOAD_FOLDER'], 'outputs/texts', 'outputs/visualizations', 'static']:
    os.makedirs(folder, exist_ok=True)

# 初始化OCR引擎
ocr_engine = None
if OCR_AVAILABLE:
    try:
        ocr_engine = PaddleOCRWrapper(
            lang='ch',  # 默认中文，可配置
            ocr_version='PP-OCRv5',
            device='cpu'  # 可根据配置改为gpu:0
        )
        print("✅ PaddleOCR引擎已初始化")
    except Exception as e:
        print(f"❌ OCR引擎初始化失败: {e}")
        OCR_AVAILABLE = False

# 日志配置
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_unique_filename(original_filename):
    """生成唯一的文件名"""
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'bin'
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    return unique_name


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/health')
def health():
    """健康检查接口"""
    status = {
        'status': 'healthy',
        'ocr_available': OCR_AVAILABLE and ocr_engine is not None,
        'timestamp': datetime.now().isoformat()
    }
    return jsonify(status)


@app.route('/api/ocr', methods=['POST'])
def ocr_recognize():
    """OCR识别接口"""
    if not OCR_AVAILABLE or ocr_engine is None:
        return jsonify({
            'success': False,
            'error': 'OCR服务未就绪，请检查依赖安装'
        }), 503

    # 检查是否有文件
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': '未上传图片文件'}), 400

    file = request.files['image']

    # 检查文件名
    if file.filename == '':
        return jsonify({'success': False, 'error': '未选择文件'}), 400

    # 检查文件类型
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': f'不支持的文件格式，请上传：{", ".join(ALLOWED_EXTENSIONS)}'
        }), 400

    try:
        # 生成唯一文件名
        original_filename = secure_filename(file.filename)
        unique_filename = generate_unique_filename(original_filename)
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)

        # 保存上传文件
        file.save(upload_path)
        logger.info(f"文件已保存: {upload_path}")

        # 执行OCR识别
        result = ocr_engine.recognize(
            input_path=upload_path,
            save_visualization=True,
            output_dir='outputs/visualizations'
        )

        # 提取所有文本
        all_text = ' '.join(result.get('text', []))

        # 生成输出文件名
        output_base = uuid.uuid4().hex
        json_filename = f"{output_base}.json"
        txt_filename = f"{output_base}.txt"

        # 保存详细结果到JSON
        json_path = os.path.join('outputs/texts', json_filename)
        result.save_to_json(json_path)

        # 保存纯文本到TXT
        txt_path = os.path.join('outputs/texts', txt_filename)
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(all_text)

        # 可视化图片路径
        vis_filename = os.path.basename(result.img_path) if hasattr(result, 'img_path') else None
        vis_url = url_for('static', filename=f'outputs/visualizations/{vis_filename}') if vis_filename else None

        # 构建响应
        response = {
            'success': True,
            'text': all_text,
            'details': [
                {
                    'text': txt,
                    'confidence': float(score) if score is not None else None,
                    'bbox': box.tolist() if hasattr(box, 'tolist') else box
                }
                for txt, score, box in zip(result.text, result.scores, result.boxes)
            ],
            'files': {
                'json': url_for('download_file', filename=json_filename, file_type='json'),
                'txt': url_for('download_file', filename=txt_filename, file_type='txt')
            },
            'visualization_url': vis_url,
            'original_filename': original_filename
        }

        logger.info(f"OCR识别完成，识别到 {len(result.text)} 个文本区域")
        return jsonify(response)

    except Exception as e:
        logger.error(f"OCR处理失败: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': f'处理失败: {str(e)}'
        }), 500


@app.route('/api/download/<filename>')
def download_file(filename):
    """下载识别结果文件"""
    file_type = request.args.get('file_type', 'txt')
    directory = os.path.join('outputs/texts')
    return send_from_directory(directory, filename, as_attachment=True)


@app.route('/static/<path:filename>')
def serve_static(filename):
    """提供静态文件服务"""
    return send_from_directory('static', filename)


@app.route('/api/print', methods=['POST'])
def print_text():
    """打印文本接口（返回可用于打印的数据）"""
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'success': False, 'error': '缺少text参数'}), 400

    # 构造打印数据
    print_data = {
        'content': data['text'],
        'title': data.get('title', 'OCR识别结果'),
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'pages': 1
    }

    return jsonify({
        'success': True,
        'print_data': print_data,
        'message': '打印数据已准备，请使用浏览器打印功能'
    })


@app.errorhandler(413)
def request_entity_too_large(error):
    """处理文件过大错误"""
    return jsonify({
        'success': False,
        'error': '文件太大，最大支持16MB'
    }), 413


@app.errorhandler(404)
def not_found(error):
    """404处理"""
    return jsonify({'success': False, 'error': '资源不存在'}), 404


if __name__ == '__main__':
    # 开发环境配置
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))

    print(f"\n🚀 PP-OCR在线打印系统启动中...")
    print(f"📍 地址: http://{host}:{port}")
    print(f"🔧 调试模式: {'开启' if debug else '关闭'}")
    print(f"✅ OCR引擎: {'就绪' if OCR_AVAILABLE and ocr_engine else '未就绪'}")
    print(f"\n按 Ctrl+C 停止服务\n")

    app.run(host=host, port=port, debug=debug, threaded=True)
