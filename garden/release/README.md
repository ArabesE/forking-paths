# 《小径分岔的花园》

## 在 Linux 上开始阅读

解压 `ForkingPaths-1.0-linux-x86_64.tar.bz2`，进入解压后的目录，在图形桌面运行 `./ForkingPaths.sh`。发行包内含 Ren’Py。选择「开始阅读」，用空格、回车或鼠标推进。遇到「查看原注」或「对读两种写法」可以展开，再合上回到原句。下栏可回顾、存档、读档或调整字号。整页与逐字显示都可在「设置」里选择。

当前交付为内部审阅候选版。工程里有五条已合成的音轨，并保留了实际游戏的混音录音。听感验收仍待完成。通读后可按 `qa/audio/试听说明.md` 比较小路远处与书房近处的同一段唱片，检查长时间阅读时的音量、循环与结束静默，再把观察记进制作工程。

## Scope and authority

This private adaptation covers the seventh story in the supplied Shanghai Translation Publishing House collection (2015), by Jorge Luis Borges, translated by Wang Yongnian. The source transcript includes the dedication, editorial frame, testimony, original emphasis and both notes. There is one ending. The artwork, reading surface and paired-manuscript interaction stage one signed account. The editable project contains the supplied book and production masters for the requesting reader.

Inside the editable ZIP, open the top-level `ForkingPaths-editable` folder as a Ren'Py project. `game/story.rpy` owns the narrative and its scene order. `game/folio.rpy` owns the reading interface. `script/scenes.json` indexes the native scenes. Source units, editorial checks and coverage are in `source/`. Art masters live under `assets/masters/`; the runtime images and audio are in `game/art/` and `game/audio/`. The editable score is `tools/build_audio.py`. The project records asset provenance in `assets/registry.json`.

## Verification and recovery

The detached transcript check matched all 42 XHTML blocks, including their emphasis spans, to the 136 reading beats and two note bodies in the native script. Its output is in `qa/native-transcript-comparison.txt`. Ren'Py reproduced the large-type note layouts and the paired-manuscript sheet shown in `qa/editor-frames/`. These checks cover the text and those inspected screens.

The target desktop is Linux x86_64. `qa/audio/review.md` documents the audio transport checks and the outstanding listening review. The review host could render and capture the sound but could not hear it. The actual recordings are in `qa/audio/`. This candidate has not been frozen as a verified final release. A fresh unpacking of the shipped tarball matched the 29 editable game files byte for byte, and three launches exercised first entry, reading, both manuscript views, the ending and restored bookmarks. See `qa/package/package-test.json` for the exact digest, launcher and test commands, and `qa/package/release-inspection.md` for the inspected results. `qa/tool-runs/` contains the original engine receipts. Reports and registered reviews under `qa/` distinguish source comparison, direct inspection, runtime interaction and human feedback. The archive preserves historical records in addition to the current ones. The current plugin gate determines their freshness. Human playtesting requires an actual human review record.

The full editable ZIP includes the exact tested player tarball at `release/ForkingPaths-1.0-linux-x86_64.tar.bz2`, along with the receipts bound to its digest. Readers who only want to play can download that tarball on its own. To inspect the candidate from the project root, run:

```sh
python3 tools/studio/vn_project.py status --project .
python3 tools/studio/vn_project.py gate --project . --stage release
```

Use `qa/defects.json` and `state/tasks.json` to locate unresolved work. A frozen delivery also needs its package alongside the manifest under `release/`. With the matching tarball in place, use `python3 tools/studio/vn_project.py verify-freeze --project .` on a frozen release. The project CLI and its companion modules are bundled under `tools/studio/`.

## Build from the editable project

Use the unmodified Ren'Py **8.6.2.26112614** SDK on Linux x86_64. The official archive URL and vendor checksum are in `direction/engine-provenance.json`. Use Python 3.12 or later for the packaging and verification utilities. These commands assume the current directory contains `project.json` and `RENPY_SDK` points to the unpacked SDK:

```sh
python3 tools/check_transcript.py
bash tools/build.sh
python3 tools/verify_package.py release/ForkingPaths-1.0-linux-x86_64.tar.bz2 --evidence qa/package
```

A graphical desktop can run the editable project with `"$RENPY_SDK/renpy.sh" .`. See `tools/BUILD.md` for the headless test environment. A headless test using a dummy audio driver cannot verify sound by ear. Rebuilds reuse the actual packaged media. Use Novel Visual Studio's invalidation and review workflow when content changes.

To export the editable archive after saving the current evidence, run `python3 tools/archive_project.py`. The ZIP is written next to the project directory. The exporter reads each archived file back and checks its SHA-256 against the corresponding project file. It includes the original QA evidence, scripts, fonts and source materials. The verified Linux player build is included in its original project-relative location. Local save profiles and compiled caches are excluded.
