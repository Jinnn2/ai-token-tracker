import http.server
import socketserver
import json
import os
import sys
import webbrowser
import threading
import time
import csv
import io
import urllib.parse
import importlib
import datetime

# Ensure UTF-8 output in Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

import parser

PORT = 8765
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_STATS_CACHE = {}
_STATS_CACHE_TIME = {}
CACHE_TTL = 0.5 # 0.5s TTL for real-time live data streaming
_PARSE_LOCK = threading.Lock()

class TokenTrackerHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def address_string(self):
        # Crucial on Windows: Disable slow reverse DNS lookup that causes 2+ second delays
        return self.client_address[0]

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        if path == '/api/ping':
            self.handle_ping()
        elif path == '/api/stats' or path == '/api/refresh':
            self.handle_api_stats(query)
        elif path == '/api/summary':
            self.handle_api_summary()
        elif path == '/api/export/csv':
            self.handle_export_csv(query)
        elif path == '/api/export/json':
            self.handle_export_json()
        elif path == '/' or path == '/index.html':
            self.serve_file(os.path.join(BASE_DIR, 'index.html'), 'text/html; charset=utf-8')
        elif path == '/style.css':
            self.serve_file(os.path.join(BASE_DIR, 'style.css'), 'text/css; charset=utf-8')
        elif path == '/app.js':
            self.serve_file(os.path.join(BASE_DIR, 'app.js'), 'application/javascript; charset=utf-8')
        else:
            super().do_GET()

    def handle_ping(self):
        payload = json.dumps({'status': 'ok', 'time': time.time()}).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def serve_file(self, filepath, content_type):
        if not os.path.exists(filepath):
            self.send_error(404, "File Not Found")
            return
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Internal Error: {str(e)}")

    def handle_api_stats(self, query=None):
        global _STATS_CACHE, _STATS_CACHE_TIME
        try:
            usd_to_cny = 7.25
            platform = 'all'
            force = False
            if query:
                if 'usd_to_cny' in query:
                    try:
                        usd_to_cny = float(query['usd_to_cny'][0])
                    except ValueError:
                        pass
                if 'platform' in query:
                    platform = query['platform'][0]
                if 'force' in query:
                    force = True

            cache_key = f"{platform}_{usd_to_cny}"
            now = time.time()

            if not force and cache_key in _STATS_CACHE and (now - _STATS_CACHE_TIME.get(cache_key, 0) < CACHE_TTL):
                payload = _STATS_CACHE[cache_key]
            else:
                with _PARSE_LOCK:
                    now2_skip = False
                    if force:
                        importlib.reload(parser)
                    else:
                        now2 = time.time()
                        if cache_key in _STATS_CACHE and (now2 - _STATS_CACHE_TIME.get(cache_key, 0) < CACHE_TTL):
                            payload = _STATS_CACHE[cache_key]
                            now2_skip = True
                    if not now2_skip:
                        data = parser.parse_all_token_data(platform=platform, usd_to_cny=usd_to_cny, force=force)
                        payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
                        _STATS_CACHE[cache_key] = payload
                        _STATS_CACHE_TIME[cache_key] = time.time()

            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            try:
                err_payload = json.dumps({'error': str(e)}).encode('utf-8')
                self.send_response(500)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(err_payload)))
                self.end_headers()
                self.wfile.write(err_payload)
            except Exception:
                pass

    def handle_api_summary(self):
        """Compact totals (today / last 7 days / all time) for the desktop widget."""
        try:
            with _PARSE_LOCK:
                data = parser.parse_all_token_data(platform='all', usd_to_cny=7.25)
            today = datetime.date.today()
            week_start = (today - datetime.timedelta(days=6)).isoformat()

            def totals(days):
                return {
                    'tokens': sum(d['total_tokens'] for d in days),
                    'cost_usd': round(sum(d['total_cost_usd'] for d in days), 4),
                    'cost_cny': round(sum(d['total_cost_cny'] for d in days), 2),
                    'requests': sum(d['requests'] for d in days)
                }

            s = data['summary']
            result = {
                'today': totals([d for d in data['daily'] if d['date'] == today.isoformat()]),
                'd7': totals([d for d in data['daily'] if d['date'] >= week_start]),
                'all': {
                    'tokens': s['total_tokens'],
                    'cost_usd': s['total_cost_usd'],
                    'cost_cny': s['total_cost_cny'],
                    'requests': s['total_requests']
                },
                'updated_at': data.get('updated_at')
            }
            payload = json.dumps(result, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            self.send_error(500, str(e))

    def handle_export_json(self):
        try:
            data = parser.parse_all_token_data(platform='all')
            payload = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
            filename = f"ai_token_tracker_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception as e:
            self.send_error(500, str(e))

    def handle_export_csv(self, query):
        try:
            usd_to_cny = 7.25
            platform = 'all'
            export_type = 'requests'
            if query:
                if 'usd_to_cny' in query:
                    try:
                        usd_to_cny = float(query['usd_to_cny'][0])
                    except ValueError:
                        pass
                if 'platform' in query:
                    platform = query['platform'][0]
                if 'type' in query:
                    export_type = query['type'][0]

            data = parser.parse_all_token_data(platform=platform, usd_to_cny=usd_to_cny)
            
            output = io.StringIO()
            # Write BOM for Excel UTF-8 support
            output.write('\ufeff')
            writer = csv.writer(output)

            if export_type == 'requests':
                writer.writerow(['平台', '会话ID', '会话标题', '请求序号', '时间', '模型', '未缓存输入Token', '缓存读取Token', '思维链Token', '输出Token', '总Token数', '单次费用(USD $)', '单次费用(CNY ¥)', '缓存节省(USD $)'])
                for conv in data['conversations']:
                    for req in conv.get('requests', []):
                        writer.writerow([
                            req.get('platform', conv.get('platform', 'unknown')),
                            conv['conv_id'],
                            conv['title'],
                            req.get('idx', 'N/A'),
                            req.get('datetime', 'N/A'),
                            req.get('model', 'unknown'),
                            req.get('input_tokens', 0),
                            req.get('cached_tokens', 0),
                            req.get('thoughts_tokens', 0),
                            req.get('output_tokens', 0),
                            req.get('total_tokens', 0),
                            f"${req.get('total_cost_usd', 0.0):.6f}",
                            f"¥{req.get('total_cost_cny', 0.0):.4f}",
                            f"${req.get('savings_usd', 0.0):.6f}"
                        ])
                filename = f"antigravity_requests_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            else:
                writer.writerow(['会话ID', '会话标题', '工作区/代码库', '使用模型', '总请求次数', '未缓存输入Token', '缓存读取Token', '思维链Token', '输出Token', '总Token数', '预估费用(USD $)', '预估费用(CNY ¥)', '缓存节省(USD $)', '首次调用时间', '最后活跃时间'])
                for conv in data['conversations']:
                    writer.writerow([
                        conv['conv_id'],
                        conv['title'],
                        conv['workspace'] or conv['repo'] or '默认',
                        ", ".join(conv['models']),
                        conv['total_requests'],
                        conv['input_tokens'],
                        conv['cached_tokens'],
                        conv['thoughts_tokens'],
                        conv['output_tokens'],
                        conv['total_tokens'],
                        f"${conv['total_cost_usd']:.4f}",
                        f"¥{conv['total_cost_cny']:.2f}",
                        f"${conv['savings_usd']:.4f}",
                        conv.get('first_time', 'N/A'),
                        conv.get('last_time', 'N/A')
                    ])
                filename = f"antigravity_conversations_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

            payload = output.getvalue().encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/csv; charset=utf-8')
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception as e:
            self.send_error(500, str(e))

class ReusableTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    # On Windows SO_REUSEADDR lets a second server bind the same port and silently
    # shadow the first, so only enable it elsewhere
    allow_reuse_address = sys.platform != 'win32'

def find_available_port(start_port=8765, max_attempts=20):
    for port in range(start_port, start_port + max_attempts):
        try:
            with ReusableTCPServer(("", port), TokenTrackerHandler) as httpd:
                return port
        except OSError:
            continue
    return start_port

def start_server(open_browser=True, port=None):
    if port is None:
        port = find_available_port(PORT)

    server_address = ("", port)
    url = f"http://localhost:{port}"

    print(f"=======================================================")
    print(f"  Antigravity Token 统计与监控面板已启动")
    print(f"  本地服务地址: {url}")
    print(f"  按 Ctrl + C 可停止服务")
    print(f"=======================================================")

    if open_browser:
        def _open():
            time.sleep(0.5)
            webbrowser.open(url)
        threading.Thread(target=_open, daemon=True).start()

    # Prewarm cache in background thread with lock so server socket listens immediately
    def _prewarm():
        try:
            with _PARSE_LOCK:
                p_data = parser.parse_all_token_data(platform='all', usd_to_cny=7.25)
                _STATS_CACHE['all_7.25'] = json.dumps(p_data, ensure_ascii=False).encode('utf-8')
                _STATS_CACHE_TIME['all_7.25'] = time.time()
        except Exception:
            pass
    threading.Thread(target=_prewarm, daemon=True).start()

    with ReusableTCPServer(server_address, TokenTrackerHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n正在停止服务...")
            httpd.shutdown()

if __name__ == '__main__':
    no_browser = '--no-browser' in sys.argv
    port_arg = None
    for arg in sys.argv:
        if arg.startswith('--port='):
            try:
                port_arg = int(arg.split('=')[1])
            except ValueError:
                pass
    start_server(open_browser=not no_browser, port=port_arg)
