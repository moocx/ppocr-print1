#!/usr/bin/env python3
"""
PP-OCR在线打印系统 - 简化版
使用Python标准库，无需Flask，兼容性更好
"""

import os
import sys
import uuid
import json
import cgi
import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from html import escape

# 添加skills路径
sys.path.insert(0, '/home/admin/.openclaw/workspace/skills')

try:
    from paddle_ocr.scripts.ocr import PaddleOCRWrapper
    OCR_AVAILABLE = True
except ImportError as e:
    print(f"警告: 无法导入PaddleOCRWrapper: {e}")
    OCR_AVAILABLE = False

# 配置
UPLOAD_DIR = 'uploads'
OUTPUT_DIR = 'outputs'
TEXTS_DIR = os.path.join(OUTPUT_DIR, 'texts')
VIS_DIR = os.path.join(OUTPUT_DIR, 'visualizations')
STATIC_DIR = 'static'

# 创建目录
for d in [UPLOAD_DIR, TEXTS_DIR, VIS_DIR, STATIC_DIR]:
    os.makedirs(d, exist_ok=True)

# 初始化OCR
ocr_engine = None
if OCR_AVAILABLE:
    try:
        ocr_engine = PaddleOCRWrapper(lang='ch', ocr_version='PP-OCRv5', device='cpu')
        print("✅ OCR引擎已初始化")
    except Exception as e:
        print(f"❌ OCR引擎初始化失败: {e}")
        OCR_AVAILABLE = False

# 最大上传大小（16MB）
MAX_CONTENT_LENGTH = 16 * 1024 * 1024

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff', '.webp'}


def allowed_file(filename):
    """检查文件扩展名"""
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def generate_unique_filename(original_filename):
    """生成唯一文件名"""
    ext = os.path.splitext(original_filename)[1].lower() if '.' in original_filename else '.bin'
    return f"{uuid.uuid4().hex}{ext}"


class PPOCRHandler(BaseHTTPRequestHandler):
    """HTTP请求处理器"""

    protocol_version = 'HTTP/1.1'

    def do_GET(self):
        """处理GET请求"""
        path = self.path.split('?')[0]

        # 健康检查
        if path == '/health':
            self.send_json_response({
                'status': 'healthy',
                'ocr_available': OCR_AVAILABLE and ocr_engine is not None,
                'timestamp': datetime.datetime.now().isoformat()
            })
            return

        # 下载文件
        if path.startswith('/api/download/'):
            filename = path.split('/')[-1]
            file_type = parse_qs(urlparse(self.path).query).get('file_type', ['txt'])[0]

            if file_type == 'json':
                filepath = os.path.join(TEXTS_DIR, filename)
            else:
                filepath = os.path.join(TEXTS_DIR, filename)

            if os.path.exists(filepath):
                self.send_file(filepath, f'text/{file_type}')
            else:
                self.send_error(404, 'File not found')
            return

        # 静态文件
        if path.startswith('/static/'):
            filepath = path[1:]  # 去掉前导斜杠
            if os.path.exists(filepath):
                mime = self.guess_mime_type(filepath)
                self.send_file(filepath, mime)
            else:
                self.send_error(404, 'Static file not found')
            return

        # 默认返回主页
        self.serve_index()

    def do_POST(self):
        """处理POST请求"""
        path = self.path

        # 处理内容长度
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > MAX_CONTENT_LENGTH:
            self.send_error(413, 'File too large')
            return

        # OCR识别接口
        if path == '/api/ocr':
            self.handle_ocr_request(content_length)
            return

        # 打印接口
        if path == '/api/print':
            self.handle_print_request()
            return

        self.send_error(404, 'Not found')

    def handle_ocr_request(self, content_length):
        """处理OCR请求"""
        if not OCR_AVAILABLE or ocr_engine is None:
            self.send_json_response({
                'success': False,
                'error': 'OCR服务未就绪'
            }, status=503)
            return

        try:
            # 解析multipart表单
            content_type = self.headers.get('Content-Type', '')
            if 'multipart/form-data' not in content_type:
                self.send_json_response({'success': False, 'error': '需要multipart/form-data'}, status=400)
                return

            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST'}
            )

            if 'image' not in form:
                self.send_json_response({'success': False, 'error': '未上传图片'}, status=400)
                return

            file_item = form['image']
            if not file_item.filename:
                self.send_json_response({'success': False, 'error': '未选择文件'}, status=400)
                return

            if not allowed_file(file_item.filename):
                self.send_json_response({
                    'success': False,
                    'error': f'不支持的文件格式。支持: {", ".join(ALLOWED_EXTENSIONS)}'
                }, status=400)
                return

            # 保存上传文件
            original_filename = os.path.basename(file_item.filename)
            unique_filename = generate_unique_filename(original_filename)
            upload_path = os.path.join(UPLOAD_DIR, unique_filename)

            with open(upload_path, 'wb') as f:
                f.write(file_item.file.read())

            # 执行OCR
            result = ocr_engine.recognize(
                input_path=upload_path,
                save_visualization=True,
                output_dir=VIS_DIR
            )

            # 准备响应
            all_text = ' '.join(result.get('text', []))
            output_base = uuid.uuid4().hex

            # 保存结果
            json_path = os.path.join(TEXTS_DIR, f"{output_base}.json")
            txt_path = os.path.join(TEXTS_DIR, f"{output_base}.txt")

            result.save_to_json(json_path)
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(all_text)

            # 可视化图片路径
            vis_filename = os.path.basename(result.img_path) if hasattr(result, 'img_path') else None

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
                    'json': f'/api/download/{os.path.basename(json_path)}?file_type=json',
                    'txt': f'/api/download/{os.path.basename(txt_path)}?file_type=txt'
                },
                'visualization_url': f'/static/outputs/visualizations/{vis_filename}' if vis_filename else None,
                'original_filename': original_filename
            }

            self.send_json_response(response)

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)

    def handle_print_request(self):
        """处理打印请求"""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data.decode('utf-8'))
            text = data.get('text', '')
            title = data.get('title', 'OCR识别结果')

            response = {
                'success': True,
                'print_data': {
                    'content': text,
                    'title': title,
                    'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'pages': 1
                }
            }
            self.send_json_response(response)
        except Exception as e:
            self.send_json_response({'success': False, 'error': str(e)}, status=400)

    def serve_index(self):
        """发送主页"""
        html = self.get_index_html()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html)))
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))

    def get_index_html(self):
        """读取主页模板"""
        template_path = 'templates/index.html'
        if os.path.exists(template_path):
            with open(template_path, 'r', encoding='utf-8') as f:
                return f.read()
        else:
            # 返回一个简单的错误页面
            return f'''
            <!DOCTYPE html>
            <html>
            <head><title>PP-OCR系统</title></head>
            <body>
                <h1>PP-OCR在线打印系统</h1>
                <p>错误: 找不到模板文件 {template_path}</p>
            </body>
            </html>
            '''

    def send_json_response(self, data, status=200):
        """发送JSON响应"""
        json_data = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(json_data)))
        self.end_headers()
        self.wfile.write(json_data)

    def send_file(self, filepath, mime_type):
        """发送文件"""
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, str(e))

    def guess_mime_type(self, filepath):
        """猜测MIME类型"""
        ext = os.path.splitext(filepath)[1].lower()
        mime_map = {
            '.html': 'text/html',
            '.css': 'text/css',
            '.js': 'application/javascript',
            '.json': 'application/json',
            '.txt': 'text/plain',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.svg': 'image/svg+xml'
        }
        return mime_map.get(ext, 'application/octet-stream')

    def log_message(self, format, *args):
        """自定义日志格式"""
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] {format % args}")


def run_server(host='0.0.0.0', port=5000):
    """启动服务器"""
    server = HTTPServer((host, port), PPOCRHandler)

    print("\n" + "="*50)
    print("🚀 PP-OCR在线打印系统启动")
    print("="*50)
    print(f"📍 地址: http://{host}:{port}")
    print(f"🔧 OCR引擎: {'✅ 就绪' if OCR_AVAILABLE and ocr_engine else '❌ 未就绪'}")
    print(f"📁 上传目录: {UPLOAD_DIR}")
    print(f"📁 输出目录: {OUTPUT_DIR}")
    print("\n按 Ctrl+C 停止服务")
    print("="*50 + "\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 服务器已停止")
        server.server_close()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='PP-OCR在线打印系统')
    parser.add_argument('--host', default='0.0.0.0', help='监听地址')
    parser.add_argument('--port', type=int, default=5000, help='端口号')
    args = parser.parse_args()

    run_server(host=args.host, port=args.port)
