"""本地静态服务器（仅测试期运行，交付物不含任何服务器部署）。"""
import contextlib
import http.server
import socketserver
import threading


@contextlib.contextmanager
def serve_site(root, port=8322):
    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer(("127.0.0.1", port), lambda *a, **kw: handler(*a, directory=root, **kw)) as httpd:
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        yield f"http://127.0.0.1:{port}"
        httpd.shutdown()
        t.join(timeout=5)  # 等 serve_forever 退出后再关 socket，避免 select 撞已关句柄
        httpd.server_close()
