import argparse, functools, threading, shutil
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
parser = argparse.ArgumentParser(description='Exercise the exported Sites entry and keyboard controls.')
parser.add_argument('dist', type=Path)
parser.add_argument('evidence', type=Path)
parser.add_argument('--chromium', default=shutil.which('chromium'))
args = parser.parse_args()
root = args.evidence
root.mkdir(parents=True, exist_ok=True)
server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(args.dist)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%s/'%server.server_port
with sync_playwright() as p:
    for supported in [False,True]:
        flags=['--use-angle=swiftshader','--enable-webgl','--enable-unsafe-swiftshader'] if supported else ['--disable-webgl']
        browser=p.chromium.launch(executable_path=args.chromium,args=flags)
        page=browser.new_page(viewport={'width':844 if supported else 390,'height':390 if supported else 844})
        errors=[]
        requests=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.on('request',lambda req:requests.append(req.url.rsplit('/',1)[-1]))
        page.goto(url,wait_until='domcontentloaded')
        if supported:
            page.screenshot(path=str(root/'loading.png'))
            page.wait_for_selector('#presplash',state='detached',timeout=240000)
            button=page.get_by_role('button',name='网页存档工具')
            page.keyboard.press('Shift+F10')
            page.wait_for_selector('#ContextMenu a:focus')
            assert button.get_attribute('aria-expanded')=='true'
            page.keyboard.press('Tab')
            assert page.evaluate('document.activeElement.textContent')=='导出存档'
            page.keyboard.press('Escape')
            assert page.evaluate("document.activeElement.id")=='ContextButton' and button.get_attribute('aria-expanded')=='false'
        else:
            page.get_by_text('浏览器未能开启 WebGL 2 图形显示。',exact=False).wait_for()
            page.screenshot(path=str(root/'graphics-unavailable.png'))
            assert 'renpy.wasm' not in requests
            assert page.evaluate('document.activeElement.id')=='folio-entry-retry'
        print(supported,errors,flush=True)
        assert not errors, errors
        browser.close()
server.shutdown()
