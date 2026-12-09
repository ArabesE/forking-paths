# Public web reading and saved-game compatibility

## Reader tasks and comparison

Oracle and Bone's published bedroom revision uses the environment to make an ordinary room specific. The first save in this study is Yu's locked room, where the shape of the iron bed and the position of the veiled six-o'clock sun should return with the sentence when a reader resumes. The thumbnail should be distinguishable from the dedication or the subsequent inventory shot. In the actual v2 title and bookmark photographs, the first picture opens directly to the novel's title, and the occupied card reproduces the bed and window among five empty cards. The generic card name “证词” alone would identify many other locations. The thumbnail helps with this scene. Multiple adjacent saves in the same room are harder to distinguish. Compare the original reference study in [design/research.md](../../../design/research.md).

The other benchmark is the stable reading field seen in the published *Scarlet Hollow* screenshots. Our test places a menu, a reload and a fresh title navigation between two views of one sentence. A match requires the same body, the same position in the story and usable next/back controls. An attractive thumbnail on its own would prove none of these. The source note and comparison overlays, all 136 leaves and literary questions have separate native editorial evidence in the neighboring review directory.

## Public version 2

The test used https://forking-paths-reading.psalm46.chatgpt.site/

The isolated test browser was Chromium 156.0.8078.79 on Linux, running in a fresh local profile at 1280 × 800, Simplified Chinese locale, with WebGL 2 software rendering (SwiftShader). It issued ordinary GETs to the public origin, including HTTP 200 for the entry and game.zip. No authentication, existing storage or environment account was provided. The first title became available 11.18 seconds after DOM content was loaded on this run. That measurement depends on the test connection. These are agent-operated keyboard tasks, without a physical touch device or a human participant.

- Entered the title using Down, Enter. Pressed Space through the dedication and framing material to p04_04, the iron bed.
- Page Up returned to p04_03. Page Down brought back p04_04. Escape opened reading preferences. Used arrow keys and Enter to choose Save and write the previously empty first-page slot 02. The new card showed the room, “证词” and its save time.
- Reloaded the whole web page, waited for the actual title, then used Down, Enter on “接续前读”. The live Ren'Py dialogue identifier was p04_04 again. Screenshots show the room before and after the reload. Partial text in the first capture is the active 45-character-per-second reveal.
- A second browser provided a useful adverse case. The shared Cloud Browser loaded the v2 site (HTTP 200, no reported failed requests) and displayed the English exception “Could not set video mode. Ren'Py requires OpenGL ES 3.0, which this device may not support.” The frame remained at the decorative presplash with an English crash paragraph. There was no in-page recovery control. Browser issue e0daad71-65a0-4418-b112-1aac1f9edf8e. The working test profile and the incompatible browser are separate environments.

The JSON lines record presses and actual game screen/focus/translation observations. The browser test used the engine's read-only inspection bridge to identify live controls and verify position. All navigation and writes to bookmarks were through the normal game UI. The stable comparator for the second test is the dialogue identifier plus the visible scene. This was an accelerated control exercise. It does not establish read-through timing, a listening judgment or a human usability verdict.

A second manual save reached p39_02 through ordinary Space inputs and used the previously empty first-page slot 03. The v2 screen still showed Albert upright at the cabinet under the sentence reporting his fall. Slot 02 and 03 both read “证词” but carry different thumbnails. The downloaded 6,982,044-byte v2 game.zip matched the checked-out web/dist file by SHA-256, b8ba266899d9cd8beadd0b4fcc90210bfa454df58cfca6387165187f3a153bae.

## A released-game interface comparison

Christine Love's *Digital: A Love Story* (version 1.1) puts a letter inside its fictional desktop. In the author's image the window identifies its sender, the instruction to use a modem and its download attachment. A piece of the inbox remains visible behind the window. I also inspected its shipped script.rpy and workbench.rpy. An in-world introductory message explains that the disk controls Save/Load. The released loadsave function presents dated files with explicit load actions and distinguishes automatic entries. This is direct inspection of the publisher's image and freely released program sources. No *Digital* executable was played during this comparison. [Author's release and screenshot](https://scoutshonour.com/digital/) · [Linux release archive](https://www.scoutshonour.com/lilyofthevalley/digital-1.1.tar.bz2)

The lesson for the Chinese edition is specific. Reading a note or comparing the soldiers' marches should leave a reader able to recognize the sentence underneath. Saving and re-entering should be equally legible even after a long absence. The book's observed image, scroll position, saved line and next input form the check. A new desktop metaphor or a narrative tutorial on files would make little sense in Yu's testimony.

## Running the compatibility check

With a dedicated Chromium profile containing the two v2 saves, run the following from the garden directory. Replace the profile and output paths. Run against the live site to test the natural service-worker and storage lifecycle. For an unpublished export, add `--candidate-dir /path/to/dist`. In that mode the test copies the dedicated profile’s saved-game IndexedDB into a new local browser profile, intercepts requests with files from the export, blocks service workers, and compares the received game.zip to the intended digest before any restore. It checks the saved state and image against the new code before public delivery. It cannot establish live service-worker replacement behavior.

```sh
python3 qa/independent/sites-public/check_bookmarks.py \
  https://forking-paths-reading.psalm46.chatgpt.site/ \
  /path/to/v2-profile /path/to/evidence
```

Each restoration uses the normal in-game title and load screen. The check follows the current paragraph forward by one ordinary Space input (or a second input to finish a typewriter reveal). It captures each restored scene at full size. For v3, pass `--expect-revision` to assert that the restored completed clause shows the new lacquer close-up and that the next paragraph relinquishes it. Inspect both screenshots to verify the empty room that follows. The two v2 slots contain only synthetic QA progress. They belong to this isolated browser profile.

The durable fixture v2-manual-bookmarks.zip contains the two unmodified manual slot files from the game's own export. Other saves, persistent preferences and profile data were excluded. The original same-profile test did not import this fixture. On a different test machine, the game's web menu can import it into an empty dedicated profile to exercise cross-device recovery separately.

## Neighboring saves in the same study

Two different pages with the same picture and save time were hard to distinguish in v2. The revision uses Ren'Py's existing save_name and FileSaveName records. Once a segment is visible, its bookmark displays up to nine source characters and an ellipsis, or the complete short incipit when it fits. During an unfinished reveal the place name is safe to show. The original 136 fully displayed source passages yield 136 distinct short names under this rule. The existing slots keep their own stored names.

A native Ren'Py 8.6.2 test took two ordinary manual saves in Albert's study, p34_01 and p34_02, with large dialogue enabled. Their occupied cards read “自始至终删掉一个词…” and “我核对了几百页手稿…”. Reading either card returned to its asserted source identifier. Two independent sessions repeated that same test with the phone landscape and portrait variants. All four assertions passed in each layout. The reviewed save and load screens show the two single-line names with their timestamps on the next line. The landscape phone cards have no thumbnail, giving the distinct names particular value. Desktop and portrait each showed the same study image in both slots. The capture dimensions were 1280 × 720 for desktop and landscape, and 1280 × 2296 for portrait. These are three real Ren'Py renders using forced variants in Linux. Browser/device coverage is recorded separately.

See title-test.rpy.txt and the titles-desktop, titles-landscape and titles-portrait directories for the exact test, runtime logs, source digests and frames. The bookmark code digest is b457369b176a90ed3c14d328c2faf5916af470abc5af165de03fe620c784ef25.

An additional native test ran at eight characters per second. The study name remained visible as the first paragraph began revealing. When the text completed, the source incipit appeared with the expected length limit and with its emphasis tags removed. Four assertions passed. See title-reveal-test.rpy.txt and title-reveal/result.log.

## Upgrade rehearsals

The first offline candidate attempt inherited an installed v2 service worker. The returned game ZIP had the published v2 digest. Its screenshot and scene-state observations belong to v2. The receipts in v3-rehearsal document the invalid comparison. The corrected harness copies only the real old IndexedDB into a fresh browser profile for an offline rehearsal and checks the downloaded game ZIP's digest before inspecting either bookmark.

With the intended pre-release bytes loaded, former manual slot 03 returned to the opening of the second cabinet encounter, p39_00, two lines before the saved p39_02. The prop was consistent with the wrong line. Its unmodified full frame and package evidence are in v3-staging-verified. The next independent package again restored the early slot to the beginning of Yu's telephone testimony, p04_00, instead of the bed at p04_04. This defect concerns the statement at which Ren'Py resumed. A screenshot of the old gunshot line with the new artwork would not repair the displaced reading position.

A third cover case was saved on the still-live v2 site after returning from the late bookmark to Yu's short chess reply by Page Up. It used the empty page-one slot 04 and did not replace either earlier save. Its v2 card says “书房”. See v2-speaker/chess-v2.jpg and v2-speaker/observations.jsonl. With that profile, the optional --with-speaker check includes its live voice label as well as its sentence and next input.

## Final handoff

The final compatibility export's aggregate digest is 6ba711b24ae39123dd8a6a3b26be98ba07ad0bb6a833d4dae97b65dca94a161f and its game.zip digest is bf04f37c99a8cc4e3a3d2f81644827eed2294da64419b4a6b2d7e81eda49c9d5. The public-origin legacy-profile replay remains open at the user's request to stop. The dedicated original profile is /tmp/garden-v2v3-public-profile. Resume with check_bookmarks.py, the public URL, this profile and a new output directory. Supply --expect-revision --expected-game-sha256 bf04f37c99a8cc4e3a3d2f81644827eed2294da64419b4a6b2d7e81eda49c9d5. The two core slots are 02 and 03. Adding --with-speaker also loads 04.
