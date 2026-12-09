import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from fontTools.ttLib import TTFont

root=Path(sys.argv[1]).resolve()
game=Path(__file__).resolve().parents[1] / 'garden' / 'game'
html=root/'index.html'
text=html.read_text().replace('lang="en-us"','lang="zh-CN"').replace('src="web-presplash.jpg"','src="game/art/folio.webp"')
for old,new in [('Import Saves','导入存档'),('Export Saves','导出存档'),('Download Log','下载日志'),("Powered by Ren'Py","使用 Ren’Py 制作")]:
    text=text.replace(old,new)
html.write_text(text)
js=root/'renpy-pre.js'
js.write_text(js.read_text().replace('Downloading engine...', '正在载入引擎…').replace('Downloading game data...', '正在载入《小径分岔的花园》…'))
manifest=root/'manifest.json'
p=json.loads(manifest.read_text())
p['lang']='zh-CN'
manifest.write_text(json.dumps(p,ensure_ascii=False))
with ZipFile(root/'game.zip') as gamezip:
    assert gamezip.testzip() is None
    for name in ['story.rpy','folio.rpy','tl/schinese/common.rpy']:
        assert gamezip.read('game/'+name)==(game/name).read_bytes()
    for name in ['audio','art']:
        for asset in (game/name).iterdir():
            assert asset.read_bytes()==(root/'game'/name/asset.name).read_bytes()
    assert all('/saves/' not in item for item in gamezip.namelist())
    import io
    chars=set(Path(sys.argv[2]).read_text())
    for name in ['NotoSerifSC.otf','NotoSansSC.otf']:
        original=TTFont(game/'fonts'/name).getBestCmap()
        small=TTFont(io.BytesIO(gamezip.read('game/fonts/'+name))).getBestCmap()
        assert all(ord(c) in small for c in chars if ord(c) in original)
files=[file for file in sorted(root.rglob('*')) if file.is_file()]
with ZipFile(sys.argv[3],'w',compression=ZIP_DEFLATED,compresslevel=6) as archive:
    for file in files:
        archive.write(file,file.relative_to(root))
print('Verified full script, interface, all original scene and sound assets, and glyph coverage. Files:',len(files))
