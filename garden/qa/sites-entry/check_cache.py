from pathlib import Path
import argparse, functools, threading, tempfile, shutil
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
parser = argparse.ArgumentParser(description='Check warm-cache updates and offline reads in isolation.')
parser.add_argument('dist', type=Path)
parser.add_argument('--chromium', default=shutil.which('chromium'))
args = parser.parse_args()
scratch = tempfile.TemporaryDirectory()
root = Path(scratch.name)
shutil.copy2(args.dist / 'service-worker.js', root / 'service-worker.js')
class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control','no-cache')
        super().end_headers()
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
(root/'cache-probe.html').write_text('<title>Cache probe</title>')
(root/'cache-probe.txt').write_text('version A')
with sync_playwright() as r:
    b=r.chromium.launch(executable_path=args.chromium)
    p=b.new_page()
    p.goto(url+'cache-probe.html')
    p.evaluate("async () => {await navigator.serviceWorker.register('service-worker.js'); await navigator.serviceWorker.ready;}")
    p.wait_for_function('navigator.serviceWorker.controller!==null')
    p.evaluate("navigator.serviceWorker.controller.postMessage(['loadCache'])")
    p.wait_for_timeout(150)
    assert p.evaluate("fetch('cache-probe.txt').then(r=>r.text())")=='version A'
    p.wait_for_function("caches.match('cache-probe.txt').then(Boolean)")
    import os,time
    (root/'cache-probe.txt').write_text('updated version B')
    os.utime(root/'cache-probe.txt',(time.time()+5,time.time()+5))
    result=p.evaluate("fetch('cache-probe.txt').then(r=>r.text())")
    print('After a deployment, warmed service-worker cache served:',result,flush=True)
    assert result=='updated version B'
    p.context.set_offline(True)
    offline=p.evaluate("fetch('cache-probe.txt').then(r=>r.text())")
    assert offline=='updated version B'
    print('Offline after update:',offline,flush=True)
    b.close()
server.shutdown()
