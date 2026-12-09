# The first disturbance

Both 20.5-second takes come from a playable Ren’Py study of p27_05, p28_00 and p28_01. The room loop is already running when the shared final sentence appears. In the first take it continues alone. In the second, an interior echo grows from the same synthesis model used for the gramophone. There are two lines in different registers, with different note durations. They resolve an octave apart. The comparison examines whether that entrance marks the first disturbance or overstates Yu's account.

- `room.mp4` contains room sound alone.
- `afterimage.mp4` adds the proposed non-diegetic cue.
- Both present the sentence about bodily disturbance three seconds into the clip. The second sentence follows the actual advance recorded in that take. The levels match the output from the game. The files have no added fades or loudness normalization.
- The three still frames came from the same isolated Ren’Py passage with whole-page display enabled. They are held to the PCM take's actual advance marks. These are edited listening studies of the earlier book-page composition. The full release uses updated visual staging.

The alternate was written and synthesized specifically for this comparison. Render it with `python qa/audio/web/score-comparison/render_afterimage.py /path/to/output`. The script uses the existing record's plucked-string generator, its post-attack grain and synthetic air field. It uses no third-party samples. The two tracks were captured from Ren’Py 8.6.2 with SDL's disk driver, at 48 kHz stereo floating point. A private copy started before the refrain with the 12-second position of the room loop. The scored variant started the additional cue at p28_00 on a separate channel assigned to the music mixer. The unscored variant made the same transition with that channel idle. Sample offsets and the excerpt hashes are in `takes.json`.

The purpose is a perceptual decision on narrative emphasis. The actual cue, mix and shots are available to hear and read. A listening verdict on either treatment is still open.
