# Build and test the Sites edition

The game runs in the official Ren’Py 8.6.2.26112614 WebAssembly runtime. The authoritative editable game is `garden/game`. Player-facing distribution uses the files under `web/dist` on the project’s ChatGPT Site. A fresh browser needs WebGL 2, WebAssembly and sufficient storage to save locally.

Use Linux, Bash, Python 3.11 or later, FontTools and the official matching Ren’Py SDK and Web support. Download links and vendor verification are in `garden/direction/engine-provenance.json`. Unpack the Web support archive into the SDK so `web/renpy.wasm` sits alongside the launcher’s `web` support files. Install Playwright’s Python API and Chromium for browser checks. A system Chromium can be selected explicitly with `--chromium /path/to/chromium`.

From the repository root, build into a new empty directory outside `garden`:

```sh
export RENPY_SDK=/absolute/path/to/renpy-8.6.2-sdk
bash web/build.sh /tmp/forking-paths-web-export
```

The builder copies the project into a temporary directory and runs the plugin’s `record-run` with the real SDK launcher for lint, the native test suite and `web_build`. This isolates compiler output, native save mirrors and the test profile. Durable snapshots and raw command receipts are copied back to `garden/qa`. The defaults use SDL offscreen graphics and dummy audio. These tests exercise the game and its channel state. Listening uses separate evidence.

Existing v2 bookmarks reference statement addresses from the published program. Before compiling, the builder restores the official Ren’Py `old-game/story.rpyc` comparison file from `garden/tools/compat/v2-story.rpyc.gz`. This is a byte-exact copy of `game/story.rpyc` from the public v2 `game.zip`. The build checks its SHA-256 (`6dcd080ee45d00769d93f5d465447ac14e53ed24f279d579c757a0aabbcd8f84`). The source ZIP retrieved from the live Site had SHA-256 `b8ba266899d9cd8beadd0b4fcc90210bfa454df58cfca6387165187f3a153bae`. Keep this migration input with the editable project. The SDK merges the existing statement addresses into the newly compiled narrative. The deployable game contains the new script. Actual v2 bookmarks are checked in addition to compilation and fresh saves. [Ren’Py save compatibility and old-game](https://www.renpy.org/doc/html/build.html#old-game)

The exporter preserves the WASM, JS and data runtime bytes, subsets the two licensed fonts to the scripted corpus, localizes the host page and installs the project loading and save controls. It verifies source/media inclusion against the editable game and generates a content-addressed PWA catalog. The output contains the deployment directory `dist/`, an internal QA archive and `export.json` with the payload hashes, raw SDK game archive hash and all three matching plugin receipt IDs. The archive is an internal reproduction artifact. Deploy the **contents of `dist/`** using this project’s Sites descriptor. Keep `web/.openai` with the Sites workspace, outside the directory served to readers.

Exercise the actual packaged browser program before deploying:

```sh
python3 garden/tools/verify_package.py /tmp/forking-paths-web-export/dist \
  --evidence /tmp/forking-paths-browser-evidence
```

The verifier serves the exact directory on loopback and drives desktop pointer/keyboard and emulated touch through Chromium. It records physical browser events, real Ren’Py state via the official read-only Web bridge, screenshots, emitted errors and the deployment content digest. It opens both annotations, changes reading preferences, saves, refreshes and recovers the exact annotated paragraph. Desktop and portrait runs also traverse every numbered reading beat, inspect the two-version sheet, reach the colophon and reopen the later bookmark after reloading. Tablet and landscape runs cover first reading and the early bookmark cycle. Device emulation does not establish physical-device or human review. For an investigative run, select one profile with `--profiles phone-portrait`; `--full` selects profiles that traverse the entire story.

Rebuild after changes to tracked project inputs. Compare the new `export.json` identity with the browser receipt, retest affected reader tasks, and keep previous receipts with their original identity. Release review records the published Site revision and separately verifies its hosted entry. A browser’s IndexedDB belongs to its origin. Keep the deployment URL unchanged for existing readers, who can also use the Web save import/export controls.
