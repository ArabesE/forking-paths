"""Integrate the Chinese loading and save interface into the official web export."""
from pathlib import Path
import json
import shutil


def finish_web_shell(output_dist):
    dist = Path(output_dist)
    assets = Path(__file__).with_name("web_shell_assets")
    for filename in ("folio-boot.css", "folio-boot.js"):
        shutil.copyfile(assets / filename, dist / filename)

    html = dist / "index.html"
    markup = html.read_text(encoding="utf-8")
    if 'src="folio-boot.js"' not in markup:
        def replace(old, new):
            nonlocal markup
            if markup.count(old) != 1:
                raise ValueError(f"Unexpected Ren'Py HTML template near {old!r}")
            markup = markup.replace(old, new)

        replace("</head>", '<link rel="stylesheet" href="folio-boot.css">\n</head>')
        replace("<body>", '<body class="folio-loading">')
        replace('<a id="ContextButton">&#8801;</a><br />',
                '<button id="ContextButton" type="button" aria-label="网页存档工具" '
                'title="网页存档工具（Shift+F10）" aria-keyshortcuts="Shift+F10" aria-controls="ContextMenu" aria-expanded="false">≡</button>')
        replace('  <div id="ContextContainer">', (assets / "entry.html").read_text(encoding="utf-8") +
                '\n  <div id="ContextContainer">')
        replace('      </span>', '')
        replace('<script src="renpy-pre.js"></script>', '')
        replace('<script async type="text/javascript" src="renpy.js"></script>', '<script src="folio-boot.js"></script>')
        html.write_text(markup, encoding="utf-8")

    manifest = dist / "manifest.json"
    settings = json.loads(manifest.read_text(encoding="utf-8"))
    settings.update(lang="zh-CN", orientation="any", background_color="#101b1c", theme_color="#101b1c")
    manifest.write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    if 'src="game/art/folio.webp"' in markup:
        (dist / "web-presplash.jpg").unlink(missing_ok=True)

    # FetchEvent request headers can be immutable. Mutating a validator on the
    # original request used the offline fallback even on a live connection.
    worker = dist / "service-worker.js"
    sw = worker.read_text(encoding="utf-8")
    old = sw.find("        if (cachedResponse) {")
    end = sw.find("        const response = await fetch(request);", old)
    if old >= 0 and end > old:
        sw = (sw[:old] + "        const response = cachedResponse\n"
              "            ? await fetch(request, { cache: 'no-cache' })\n"
              "            : await fetch(request);" + sw[end + len("        const response = await fetch(request);"):])
        sw = sw.replace("if (addToCache && response.status == 200)",
                        "if ((addToCache || cachedResponse) && response.status == 200)")
        worker.write_text(sw, encoding="utf-8")
    elif "await fetch(request, { cache: 'no-cache' })" not in sw:
        raise ValueError("Unexpected Ren'Py service-worker cache strategy.")

    pre = dist / "renpy-pre.js"
    js = pre.read_text(encoding="utf-8")
    if 'window.folioLoading' not in js:
        patches = {
            'function printMessage(s) {': 'function printMessage(s) {\n        window.folioLoading.message(s);',
            'function reportError(s, e) {': 'function reportError(s, e) {\n        window.folioLoading.error(s);',
            'lastProgressTime = now;': 'lastProgressTime = now;\n        window.folioLoading.progress(done, total);',
            'presplash.remove();': 'presplash.remove();\n        window.folioLoading.ready();',
            'Saves imported successfully.': '存档已导入。',
            'Saves imported - restart game to apply.': '存档已导入。重新打开游戏即可读取。',
            'Saves exported successfully.': '存档已导出。',
            "Couldn't import the savegames: ": '无法导入存档：',
            'Warning: cannot import savegames: write error: ': '无法写入导入的存档：',
            'The game may not be able to save properly.': '浏览器未能保存阅读进度。可从网页存档工具导出备份。',
            'Preloading game files into browser cache...': '正在缓存作品…',
        }
        for old, new in patches.items():
            if js.count(old) != 1:
                raise ValueError(f"Unexpected Ren'Py web runtime near {old!r}")
            js = js.replace(old, new)
        pre.write_text(js, encoding="utf-8")
