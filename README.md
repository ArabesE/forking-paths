# 小径分岔的花园

[GitHub Pages 网页版](https://arabese.github.io/forking-paths/)

The public edition is a genuine Ren’Py WebAssembly export. GitHub Pages serves the static browser edition from the root of the `gh-pages` branch. The same link serves desktop, tablet and phone browsers with WebGL 2 and WebAssembly. Keyboard, pointer and touch are supported. Bookmarks are local to the browser and can be transferred through its web save tools. This private repository holds the editable adaptation of the title story by Jorge Luis Borges, translated by Wang Yongnian. The original supplied volume stays with the source files. New readers see progressive text at 45 characters per second.

## Open or build

Use Ren’Py **8.6.2.26112614** with its matching [web support](https://www.renpy.org/dl/8.6.2/renpy-8.6.2-web.zip). Set `RENPY_SDK` to the unpacked SDK. Open `garden/` in the Ren’Py launcher to edit or rehearse scenes. To build the site from source, follow [the build instructions](garden/tools/BUILD.md). To serve the checked-in publication locally, run `python3 -m http.server 8080 --directory web/dist` and open `http://localhost:8080` in a WebGL 2 browser.

| Path | Contents |
| --- | --- |
| [garden/game](garden/game/) | Editable script, reading screens, translations, artwork, fonts and sound |
| [garden/source](garden/source/) | Supplied edition, extraction, notes and source coverage |
| [garden/assets](garden/assets/) | Image masters, provenance and the asset registry |
| [garden/direction](garden/direction/), [design](garden/design/), [state](garden/state/) | Direction, tasks, dependencies and continuation notes |
| [garden/tools](garden/tools/), [qa](garden/qa/) | Production tools, verification evidence and release gates |
| [web/dist](web/dist/), [garden/release](garden/release/) | Published site files and the corresponding web package |

[Current review status](garden/qa/release-status.json) · [Continuation](garden/state/continuation.md)
