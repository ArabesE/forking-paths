# 小径分岔的花园

[Play the Chinese web edition](https://forking-paths-reading.psalm46.chatgpt.site/)

This repository contains the editable Ren’Py adaptation of the title story by Jorge Luis Borges, in Wang Yongnian’s Chinese translation. The current source and web edition default to progressive text at 45 characters per second. The archived desktop packages predate that preference change.

## Open the editable game

Open `garden/` in the Ren’Py launcher, or use the same SDK as the published build on Linux:

```sh
export RENPY_SDK=/absolute/path/to/renpy-8.6.2-sdk
"$RENPY_SDK/renpy.sh" garden
```

| Path | Contents |
| --- | --- |
| [garden/game](garden/game/) | Editable story, interface, translations, tests, artwork, fonts and sound |
| [garden/source](garden/source/) | Supplied edition, extraction, notes and source coverage |
| [garden/assets](garden/assets/) | Image masters, provenance and asset registry |
| [garden/direction](garden/direction/), [design](garden/design/), [state](garden/state/) | Creative decisions, tasks and dependencies |
| [garden/tools](garden/tools/), [qa](garden/qa/) | Production tools, build instructions, test receipts and review evidence |
| [web/dist](web/dist/) | Static site exactly as deployed, including the Ren’Py WebAssembly runtime |
| [builds](builds/), [garden/release](garden/release/) | Windows and web ZIPs, Linux package, notices and release notes |

## Rebuild and check

Use Ren’Py **8.6.2.26112614**. The SDK checksum and download location are recorded in [engine provenance](garden/direction/engine-provenance.json). The browser build also requires the matching [official web support ZIP](https://www.renpy.org/dl/8.6.2/renpy-8.6.2-web.zip), unpacked into the SDK directory, and Python FontTools with its `pyftsubset` command.

```sh
python3 garden/tools/verify_edition.py
python3 garden/tools/check_transcript.py
bash garden/tools/build.sh
"$RENPY_SDK/renpy.sh" "$RENPY_SDK/launcher" distribute garden --package win --no-update --destination /tmp/forking-paths-windows
bash web/build.sh /tmp/forking-paths-web
```

The web command writes the site and ZIP to an empty directory. To play the checked-in export locally, run `python3 -m http.server 8080 --directory web/dist` and open `http://localhost:8080` in a WebGL 2 browser.

[Desktop build and test details](garden/tools/BUILD.md) · [Candidate review status](garden/qa/release-status.json) · [Web default-setting check](garden/qa/controls/web-default-text.json)
