"""Exercise the Chinese reading route on a completed local Ren'Py web export."""
import argparse
import hashlib
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
FOCUS = "[config.screen_width, config.screen_height, [(f.widget._tts_all(False), f.x, f.y, f.w, f.h) for f in renpy.display.focus.focus_list if f.x is not None]]"


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class Reader:
    def __init__(self, page, output, receipt):
        self.page = page
        self.output = output
        self.receipt = receipt

    def inspect(self, expression):
        return self.page.evaluate('(expression) => renpy_get(expression)', expression)

    def current(self):
        return self.inspect('renpy.game.context().translate_identifier')

    def tap(self, label, settle=300):
        for attempt in range(36):
            width, height, controls = self.inspect(FOCUS)
            match = next((row for row in controls if row[0].strip() == label), None)
            if match is None:
                match = next((row for row in controls if row[0].strip().startswith(label) or label in re.split(r'[:：]', row[0].strip())), None)
            if match is None:
                match = next((row for row in controls if label in row[0] and len(row[0]) < 45), None)
            if match is not None:
                break
            self.page.wait_for_timeout(125)
        else:
            raise AssertionError(f'Visible control {label!r} missing at {self.current()!r}: {controls}')
        viewport = self.page.viewport_size
        ratio = min(viewport['width'] / width, viewport['height'] / height)
        _, x, y, w, h = match
        cx = (viewport['width'] - width * ratio) / 2 + (x + w / 2) * ratio
        cy = (viewport['height'] - height * ratio) / 2 + (y + h / 2) * ratio
        self.receipt['actions'].append([label, round(cx, 2), round(cy, 2), round(w * ratio, 2), round(h * ratio, 2)])
        self.page.touchscreen.tap(cx, cy)
        self.page.wait_for_timeout(settle)

    def capture(self, name):
        self.page.screenshot(path=str(self.output / f'{name}.png'))
        self.receipt['screens'][name] = {'id': self.current(), 'controls': self.inspect(FOCUS), 'viewport': self.page.viewport_size, 'projection': self.inspect('[renpy.display.draw.virtual_size, renpy.display.draw.physical_size, renpy.display.draw.physical_box]')}

    def sheet(self, name):
        return self.inspect(f"renpy.get_screen({name!r}) is not None")

    def read_to(self, desired):
        for attempt in range(250):
            observed = self.current()
            if observed:
                visited = self.receipt['visited']
                if not visited or visited[-1] != observed:
                    visited.append(observed)
                if observed == desired:
                    return
                self.tap('下一段', 100)
            else:
                self.page.wait_for_timeout(125)
        raise AssertionError(f'Failed to reach {desired!r} from {self.current()!r}')

    def leave_history_or_settings(self, expected):
        self.tap('返回', 450)
        if not self.inspect("renpy.get_screen('say') is not None"):
            self.tap('返回', 450)
        assert self.current() == expected

    def rotate(self, width, height):
        self.page.set_viewport_size({'width': width, 'height': height})
        self.page.wait_for_function('async ([w,h]) => ((await renpy_get("config.screen_height")) > 1280) === (h > w) && canvas.width === w && canvas.height === h', arg=[width, height], timeout=20000)
        self.page.wait_for_timeout(400)


def follow_route(reader):
    reader.capture('title')
    reader.tap('开始阅读', 1200)
    reader.read_to('p02_00')
    reader.page.wait_for_timeout(650)
    reader.capture('dedication')
    reader.tap('原注', 500)
    reader.capture('note')
    reader.tap('合上注页', 450)
    assert reader.current() == 'p02_00'
    reader.capture('back-from-note')
    reader.read_to('p03_00')
    reader.page.wait_for_timeout(1800)
    reader.capture('history-report')
    reader.tap('菜单')
    reader.tap('阅读设置')
    reader.tap('整页')
    reader.tap('大字')
    assert reader.inspect('preferences.text_cps == 0 and persistent.folio_large')
    reader.leave_history_or_settings('p03_00')
    reader.read_to('p04_07')
    reader.capture('enlarged-room')
    reader.read_to('p27_05')
    reader.page.wait_for_timeout(600)
    expected_title = reader.inspect('save_name')
    assert expected_title.startswith('英雄们就这样战斗'), expected_title
    reader.tap('菜单', 500)
    reader.tap('存档', 500)
    reader.tap('书签 01', 700)
    assert reader.inspect("'1-1' in renpy.list_slots()")
    reader.capture('bookmark-refrain')
    reader.receipt['bookmark_title'] = expected_title
    reader.leave_history_or_settings('p27_05')
    reader.read_to('p28_00')
    reader.page.wait_for_timeout(200)
    reader.capture('manuscript-target')
    reader.tap('对读', 600)
    if not reader.sheet('folio_compare_sheet'):
        reader.capture('first-manuscript-touch-miss')
        reader.receipt['first_manuscript_touch_id'] = reader.current()
        if reader.current() != 'p28_00':
            reader.tap('菜单', 500)
            reader.tap('读档', 500)
            reader.tap('书签 01', 650)
            if reader.sheet('confirm'):
                reader.tap('确定', 650)
            assert reader.current() == 'p27_05'
            first_pass = list(reader.receipt['visited'])
            reader.read_to('p28_00')
            reader.receipt['replayed_ids'] = reader.receipt['visited'][len(first_pass):]
            reader.receipt['visited'] = first_pass
        reader.page.wait_for_timeout(600)
        reader.capture('manuscript-target-settled')
        reader.tap('对读', 600)
    assert reader.sheet('folio_compare_sheet'), reader.current()
    reader.capture('parallel')
    reader.rotate(844, 390)
    assert reader.sheet('folio_compare_sheet')
    reader.capture('parallel-landscape')
    reader.rotate(390, 844)
    assert reader.sheet('folio_compare_sheet')
    reader.capture('parallel-portrait-restored')
    reader.tap('合上手稿', 500)
    assert reader.current() == 'p28_00'
    reader.capture('back-from-parallel')
    reader.read_to('p36_00')
    reader.capture('answer')
    reader.tap('菜单')
    reader.tap('回顾', 450)
    reader.capture('history-anchors')
    reader.tap('编者注', 450)
    reader.capture('history-editor-note')
    reader.tap('合上注页')
    reader.tap('对读', 450)
    reader.capture('history-compare')
    reader.tap('合上手稿')
    reader.leave_history_or_settings('p36_00')
    reader.capture('history-return')
    reader.read_to('p39_02')
    reader.page.wait_for_timeout(500)
    reader.capture('drawer-cut')
    reader.read_to('p40_02')
    reader.capture('report')
    reader.read_to('p40_04')
    reader.capture('last')
    reader.tap('下一段', 600)
    assert reader.inspect("renpy.get_screen('colophon') is not None")
    reader.capture('credits')
    reader.tap('合卷', 650)
    assert reader.inspect("renpy.get_screen('main_menu') is not None")
    reader.capture('end-title')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('distribution', type=Path)
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    tracked = ('index.html', 'folio-boot.js', 'game.zip', 'renpy.wasm', 'renpy-pre.js')
    receipt = {'inputs': {name: hashlib.sha256((args.distribution / name).read_bytes()).hexdigest() for name in tracked}, 'viewport': [390, 844], 'touch': True, 'physical_device': False, 'passed': False, 'actions': [], 'screens': {}, 'visited': [], 'page_errors': []}
    route = re.findall(r' id (p\d+_\d+)', (PROJECT / 'game/story.rpy').read_text(encoding='utf-8'))
    origin = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietServer, directory=str(args.distribution.resolve())))
    Thread(target=origin.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--use-angle=swiftshader', '--enable-webgl', '--enable-unsafe-swiftshader', '--disable-dev-shm-usage'])
            receipt['browser'] = browser.version
            page = browser.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=1)
            page.on('pageerror', lambda error: receipt['page_errors'].append(str(error)))
            try:
                page.goto(f'http://127.0.0.1:{origin.server_port}/', wait_until='domcontentloaded', timeout=65000)
                page.wait_for_function("!document.querySelector('#presplash')", timeout=150000)
                page.wait_for_timeout(950)
                follow_route(Reader(page, args.evidence, receipt))
                assert receipt['visited'] == route, 'Traversal differed from the native script order.'
                assert not receipt['page_errors'], receipt['page_errors']
                receipt['passed'] = True
            finally:
                browser.close()
    finally:
        origin.shutdown()
        (args.evidence / 'observations.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
