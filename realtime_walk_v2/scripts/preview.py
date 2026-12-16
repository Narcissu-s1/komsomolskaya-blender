"""在本机预览网页漫游，退出时关闭服务。"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser


class StationHandler(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
            return
        try:
            super().do_GET()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            self.close_connection = True


if __name__ == '__main__':
    folder = Path(__file__).resolve().parents[1] / 'dist_web'
    if not (folder / 'index.html').is_file():
        raise SystemExit('未找到 dist_web/index.html，请确认已下载完整的 realtime_walk_v2 目录。')
    handler = partial(StationHandler, directory=str(folder))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(f'共青团站 V2 {url}，按 Ctrl+C 或关闭本窗口结束预览。', flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
