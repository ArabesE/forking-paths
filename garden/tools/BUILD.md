# Rebuild and check the desktop package

Use the complete editable project and the unmodified Novel Visual Studio CLI. The published SDK archive, vendor checksum URL and exact hash are recorded in `direction/engine-provenance.json`. Use Linux x86_64 and unpack the verified Ren'Py 8.6.2 SDK. Save any development edits before recording acceptance runs.

Set `RENPY_SDK` to its absolute directory and `VN_PROJECT_TOOL` to the absolute path of `vn_project.py`. Run `bash tools/build.sh` from the repository. This runs official Ren'Py lint, in-engine tests, and launcher distribution through the plugin's SDK-bound command recorder. The output is a Linux tarball in `release/`. Each receipt and raw log is kept under `qa/tool-runs/`. Never substitute a changed script or similarly named mock command.

The build needs Python 3, Linux user-space graphics libraries and the matching SDK. On a headless Linux machine with OpenGL software rendering, set `SDL_VIDEODRIVER=offscreen`, `SDL_AUDIODRIVER=dummy`, and `RENPY_PATH_TO_SAVES` to an absolute temporary directory. This runs the real renderer and permits input-bound engine tests. A dummy sound driver cannot provide listening evidence.

For a fresh-extraction suite with a digest-bound receipt, run `python3 tools/verify_package.py release/ForkingPaths-1.0-linux-x86_64.tar.bz2 --evidence qa/package` using Python 3.12+.

Extract the Linux package into a fresh directory. Run `./ForkingPaths.sh` from the extracted package on a graphical Linux desktop. The player package includes the engine and needs no SDK. For smoke tests on the extracted package, run `./ForkingPaths.sh . test --overwrite-screenshots`. Use a fresh save directory when testing first launch. Rerun with the same save directory to check persistence across restarts.

Rebuilds use the media already in the project. Any source or media change requires the relevant plugin invalidation, reinspection and renewed acceptance receipts. Byte identity of separate compressed builds is not guaranteed.
