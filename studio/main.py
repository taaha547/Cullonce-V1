"""Local browser UI using only the already-provisioned private interpreter."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import hmac
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import io
import json
import secrets
import subprocess
import threading
import urllib.request
from urllib.parse import urlparse, parse_qs, quote
import webbrowser
from service import Studio


def serve(port=0, browser=True, receipt=None):
    studio = Studio(Path(__file__).resolve().parents[1] / '.projects' / 'last-project.txt')
    preview_slots = threading.BoundedSemaphore(2)
    token = secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, content='application/json'):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', content)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob:; frame-ancestors 'none'; connect-src 'self'")
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            return hmac.compare_digest(self.headers.get('X-Studio-Token', ''), token)

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == '/':
                return self.send(200, Path(__file__).with_name('index.html').read_bytes(), 'text/html; charset=utf-8')
            if parsed.path == '/workflow.js':
                return self.send(200,Path(__file__).with_name('workflow.js').read_bytes(),'application/javascript; charset=utf-8')
            if not self.allowed():
                return self.send(401, {'error': 'Private application token required'})
            try:
                if parsed.path == '/api/state':
                    since=parse_qs(parsed.query).get('since',[None])[0]
                    return self.send(200, studio.snapshot(int(since) if since is not None else None))
                if parsed.path == '/api/person-preview':
                    person_id = int(parse_qs(parsed.query)['id'][0])
                    host = studio.host
                    if not host:
                        raise ValueError('Portraits become available when the project finishes opening.')
                    request = urllib.request.Request(f'{host.url}/person_thumbnail/{person_id}',
                                                     headers={'Authorization': 'Bearer ' + host.token})
                    with urllib.request.urlopen(request, timeout=15) as response:
                        return self.send(200, response.read(), response.headers.get('Content-Type', 'image/jpeg'))
                if parsed.path == '/api/preview':
                    path = parse_qs(parsed.query)['path'][0]
                    if not studio.project or not studio.project.contains(path):
                        raise ValueError('Unknown photograph')
                    full = parse_qs(parsed.query).get('full') == ['1']
                    host = studio.host
                    if host:
                        endpoint = '/image?path=' if full else '/thumbnail?size=480&path='
                        req = urllib.request.Request(host.url + endpoint + quote(path, safe=''),
                                                     headers={'Authorization': 'Bearer ' + host.token})
                        try:
                            with urllib.request.urlopen(req, timeout=15) as response:
                                return self.send(200, response.read(), response.headers.get('Content-Type', 'image/jpeg'))
                        except OSError:
                            pass
                    if Path(path).suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.gif','.tif','.tiff'}:
                        raise ValueError('Preview unavailable for this format until the engine can read it.')
                    from PIL import Image, ImageOps
                    with preview_slots, Image.open(path) as original:
                        size = 2048 if full else 480
                        original.thumbnail((size, size))
                        preview = ImageOps.exif_transpose(original).convert('RGB')
                        buffer = io.BytesIO()
                        preview.save(buffer, format='JPEG', quality=86)
                    return self.send(200, buffer.getvalue(), 'image/jpeg')
                self.send(404, {'error': 'Unknown route'})
            except Exception as error:
                self.send(400, {'error': str(error)})

        def do_POST(self):
            if not self.allowed():
                return self.send(401, {'error': 'Private application token required'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if length > 65536:
                    raise ValueError('Request too large')
                args = json.loads(self.rfile.read(length) or '{}')
                action = self.path.removeprefix('/api/')
                if action == 'pick_folder':
                    if studio.status['busy']:
                        raise ValueError('Finish or cancel the current operation first.')
                    titles = {'photos':'Choose a folder of photographs','project':'Open a Photography Studio project','destination':'Choose where to export selected photos','new':'Choose where to create your new project folder'}
                    title = titles[args['purpose']]
                    script = ("Add-Type -AssemblyName System.Windows.Forms; "
                              "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
                              "$dialog=New-Object Windows.Forms.FolderBrowserDialog; "
                              f"$dialog.Description='{title}'; "
                              "if($dialog.ShowDialog() -eq 'OK'){[Console]::Write($dialog.SelectedPath)}")
                    picker = subprocess.run(['powershell.exe','-NoProfile','-STA','-Command',script],
                                            capture_output=True,encoding='utf-8',check=True,
                                            creationflags=subprocess.CREATE_NO_WINDOW)
                    return self.send(200, {'directory':picker.stdout})
                if action == 'new_project':
                    parent=Path(args['directory']).resolve()
                    if not parent.is_dir():
                        raise ValueError('Choose an available parent folder.')
                    from datetime import datetime
                    directory=parent/('Photo project '+datetime.now().strftime('%Y-%m-%d %H-%M-%S-%f'))
                    studio.submit('open',{'directory':str(directory),'create':True})
                    return self.send(202,{'accepted':True})
                if action == 'cancel':
                    if not studio.status['busy'] or studio.status.get('action') not in {'analyse','add_photos','export'}:
                        raise ValueError('There is no active analysis or export to cancel.')
                    studio.cancelled.set()
                    studio.status.update(job_state='cancelling',message='Cancelling… saving completed work.')
                elif action == 'shutdown':
                    studio.close()
                    threading.Thread(target=server.shutdown, daemon=True).start()
                elif action in {'open', 'add_photos', 'import_photos', 'analyse', 'refresh', 'select', 'decision', 'export', 'preference', 'train',
                                'collection','rename_collection','history','review','pair_files','camera_offset','relink','recover','restore_project'}:
                    studio.submit('open_workspace' if action == 'open' and not args.get('create') else action, args)
                else:
                    raise ValueError('Unknown action')
                self.send(202, {'accepted': True})
            except Exception as error:
                self.send(400, {'error': str(error)})
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    url = f'http://127.0.0.1:{server.server_port}/#{token}'
    if receipt:
        Path(receipt).write_text(json.dumps({'url': url, 'pid': __import__('os').getpid()}))
    print('Photography Studio is running locally. Use Exit in the application to stop it.', flush=True)
    if browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        studio.close()
        server.server_close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--receipt')
    args = parser.parse_args()
    serve(browser=not args.no_browser, receipt=args.receipt)
