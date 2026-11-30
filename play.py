"""One local entry point for the Caro and Xiangqi games: python3 play.py --open."""
import argparse
import json
import sys
import webbrowser
from http import HTTPStatus
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))

from tictactoe.web import ASSETS as CARO_ASSETS, game_response, hard_agent
from xiangqi.web import Handler as XiangqiHandler, Server as XiangqiServer

class ClubHandler(XiangqiHandler):
    cookie_name = 'boardclub-xiangqi'
    cookie_path = '/co-tuong/'

    def do_GET(self):
        if not self.valid_host():
            return self.reply(403, {'error': 'Địa chỉ không hợp lệ.'})
        path = urlsplit(self.path).path
        if path in ('/caro', '/co-tuong'):
            self.send_response(HTTPStatus.TEMPORARY_REDIRECT)
            self.send_header('Location', path + '/')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if path.startswith('/co-tuong/'):
            self.path = path[len('/co-tuong'):]
            return super().do_GET()
        if path.startswith('/caro/'):
            asset = CARO_ASSETS.get(path[len('/caro'):])
            if asset:
                name, kind = asset
                return self.reply(200, files('tictactoe').joinpath('web_assets', name).read_bytes(), kind)
        assets = {'/': ('index.html', 'text/html; charset=utf-8'),
                  '/club.css': ('club.css', 'text/css; charset=utf-8'),
                  '/club.js': ('club.js', 'text/javascript; charset=utf-8')}
        if path in assets:
            name, kind = assets[path]
            return self.reply(200, (ROOT / 'portal' / name).read_bytes(), kind)
        self.reply(404, {'error': 'Không tìm thấy trang.'})

    def do_POST(self):
        if self.path.startswith('/co-tuong/api/'):
            self.path = self.path[len('/co-tuong'):]
            return super().do_POST()
        origin = self.headers.get('Origin')
        if not self.valid_host() or (origin and origin != 'http://' + self.headers.get('Host', '')):
            return self.reply(403, {'error': 'Yêu cầu không hợp lệ.'})
        if self.path != '/caro/api/game':
            return self.reply(404, {'error': 'Không tìm thấy.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if self.headers.get_content_type() != 'application/json' or not 0 < length <= 8192:
                raise ValueError('Yêu cầu phải chứa JSON hợp lệ.')
            payload = json.loads(self.rfile.read(length))
            result = game_response(payload, hard=self.server.caro_hard)
            self.reply(200, result)
        except (ValueError, UnicodeDecodeError) as error:
            self.reply(400, {'error': str(error)})

    def log_request(self, code='-', size='-'):
        if code not in (200, 304):
            super().log_request(code, size)


class ClubServer(XiangqiServer):
    def __init__(self, address):
        super().__init__(address)
        self.RequestHandlerClass = ClubHandler
        self.caro_hard = hard_agent(ROOT / 'configs/game.toml')


def main():
    parser = argparse.ArgumentParser(description='Bàn Cờ AI · Caro và Cờ tướng')
    parser.add_argument('--port', type=int, default=8780)
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args()
    with ClubServer(('127.0.0.1', args.port)) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(f'Bàn Cờ AI: {url} · Ctrl+C để dừng.', flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
