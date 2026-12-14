#!/usr/bin/env python3
"""Export every game screen to screens/png/ by drawing web/screens/ in headless Chrome.

    python3 screens/export.py                 # all four games and the idle screens
    python3 screens/export.py pitch words     # only these
    python3 screens/export.py --sheets DIR    # also write a contact sheet per game into DIR
    python3 screens/export.py --sheets DIR --t 5   # draw at t = 5 s into DIR only, for review

Serves the repository on 127.0.0.1, opens screens/export.html in one headless Chrome, which
draws each screen at t = 0 and posts the PNGs back here, then closes Chrome.
"""

import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'screens', 'png')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

args = sys.argv[1:]
sheets_dir = None
at_t = None
if '--t' in args:
    i = args.index('--t')
    at_t = args[i + 1]
    del args[i:i + 2]
if '--sheets' in args:
    i = args.index('--sheets')
    sheets_dir = os.path.abspath(args[i + 1])
    del args[i:i + 2]
games = args

done = threading.Event()
state = {'error': None, 'count': 0}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        if u.path == '/save':
            rel = q['path'][0]
            if rel.startswith('../sheets/'):
                if not sheets_dir:
                    return self._ok()
                dest = os.path.join(sheets_dir, rel[len('../sheets/'):])
            else:
                dest = os.path.normpath(os.path.join(OUT, rel))
                if not dest.startswith(OUT + os.sep):
                    self.send_error(400)
                    return
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(body)
            state['count'] += 1
            return self._ok()
        if u.path == '/done':
            state['error'] = q.get('error', [None])[0]
            self._ok()
            done.set()
            return
        self.send_error(404)

    def _ok(self):
        self.send_response(200)
        self.end_headers()


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    query = []
    if games:
        query.append('games=' + ','.join(games))
    if sheets_dir:
        query.append('sheets=1')
    if at_t is not None:
        if not sheets_dir:
            sys.exit('--t needs --sheets DIR: frames at other times are for review, not screens/png/')
        query.append('t=' + at_t)
    url = f'http://127.0.0.1:{port}/screens/export.html' + ('?' + '&'.join(query) if query else '')
    profile = tempfile.mkdtemp(prefix='gametable-chrome-')
    proc = subprocess.Popen(
        [CHROME, '--headless=new', f'--user-data-dir={profile}', '--no-first-run',
         '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
         '--window-size=800,600', url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ok = done.wait(timeout=600)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        srv.shutdown()
        shutil.rmtree(profile, ignore_errors=True)
    if not ok:
        sys.exit('timed out waiting for the export page')
    if state['error']:
        sys.exit('export page failed:\n' + state['error'])
    print(f"wrote {state['count']} images under {os.path.relpath(OUT, ROOT)}/")


if __name__ == '__main__':
    main()
