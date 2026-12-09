# Sound direction

The first sound described in the testimony is already past: Yu has put the receiver down. The historian, the missing pages, the caller's voice and Yu's impossible wish to be heard in Berlin belong to written testimony. Starting in silence keeps the missing voice missing. Read-aloud narration would also assign a single performed certainty to Yu's self-corrections and the editor's contradiction. The main menu, testimony opening and final disclosure use no music. The conversation is unvoiced; the text retains the Chinese spoken by a foreigner without imitating an accent.

The carriage introduces the first sustained physical sound. The track has a paired wheel contact under a continuous carriage-floor resonance. It loops on a 37.6-second period. Wind on the lane replaces the rhythm and makes the otherwise improbable sense of relief possible. The lane field is diffuse stereo, with irregular foliage contacts and no ticking. When Yu hears the music through the leaves, an original five-phrase plucked-string melody rises out of a similar air field. The same opening gesture keeps finding a different ending; it is legible as a tune before Yu names its source. A short-band source, surface grain and filtered reflected sound locate it first at a distance, then on Albert's gramophone. It does not quote or reconstruct a historical recording. There are no additional instruments to telegraph what the name means.

The 48-second near and far recordings have the same sample clock and performance. Ren’Py starts the two recording perspectives together on entering the lane sentence. One remains at zero gain. At the turntable the two channel gains cross over 0.9 seconds while the record keeps spinning. The shared music mixer mutes both channels while their clocks continue. During the manuscript conversation, the accompaniment reduces to interior air, foliage behind glass and a soft escapement to Albert's right. Its long quiet passages give readers time to compare the two recensions. Return to stillness when the invisible company gathers. The terminal paragraph discloses what a report can communicate and what a report cannot. An emphatic shot, bombardment or requiem would pre-empt Yu's voice. The last line and credits hold this silence until the reader leaves.

## Implementation

All five stereo Ogg Vorbis files are original renders, with no external samples, performances or found music. Edit the phrase table, resonators, sound fields or mix in `tools/build_audio.py`. Regenerate with `python tools/build_audio.py` from a system with Python 3, NumPy, SciPy and FFmpeg/libvorbis. All derive from fixed seeds and 32 kHz PCM masters. The generated files are suitable for private redistribution as part of this project. The registered authoring source supports revisions without rerunning an external generator.

| Filename in game/audio | Scene and first interaction | Locate the entry by Yu's testimony | Design instruction |
|---|---|---|---|
| room_rail.ogg | s_rail / p05_09 | 列车终于开动 | Fade up on departure, fade out at the unwitnessed stop. |
| air_lane.ogg | s_lane / p07_02 | 走上那条僻静的路 | Fade in on entering the quiet road. |
| disc_far.ogg | s_lane / p08_08 | 一阵清越的乐声 | Introduce the distant record on entering its own sentence. |
| disc_near.ogg | s_study / p17_01 | 留声机上的唱片还在旋转 | Crossfade between two running, phase-aligned perspectives over 0.9 seconds. |
| room_study.ogg | s_study / p19_02 | 我的不可挽回的决定可以等待 | Settle into room tone, well below the record's level. |
| silence | s_times / p37_00 | 我又感到刚才说过的躁动 | Fade out before the irreversible action. Preserve the silence through the credits. |

The cues follow reader advance. No timed choice or acoustic recognition is required. The source describes the environmental change and musical recognition on the page. All looping cues share the music mixer. Names and internal cue IDs remain absent from the public readout. Implementation and listening verification are tracked separately in QA.

The stop between rail and lane occurs on p06_06. Rollback over the visible turntable restores the far recording. Loading the study restores its room loop; its periodic bed need not return to a tick-exact time. No cue encodes the concealed place name. The study performance is an original synthetic evocation of a record playing in the next room. The book does not identify a tune, player or instrument, so the game does not attribute its melody to a historical musician.

## The two manuscripts and the second presence

At p27_05 two different military accounts resolve into the same words. At p28_00 Yu locates the disturbance inside his body. He does not yet see anyone. A martial cue, literal battle effects or a stinger would give that disturbance an external cause that Yu cannot supply. The chosen room arrangement leaves space at the first occurrence so that the disappearance of the room at p37_00 can articulate the second.

A continuous 136-page reader capture spent roughly 325 seconds between the withdrawal of the record and the loss of the room. The length makes simple fatigue a genuine question. The isolated A/B in `qa/audio/web/score-comparison/` tests a restrained alternative at the first disturbance. Two time-shifted lines use decays of the record’s original plucked strings. They converge an octave apart and disappear within the reader-held scene. The crossing train, the lane and the leaf-filtered music receive defined sound sources. The reported telephone, the bodily disturbance and the killing remain decisions about what Yu can testify to. The alternate is available to evaluate while reading. Its placement in the production script remains open to direct listening.

The pickup transport defect, its two actual browser traces and the score audition are documented in `qa/audio/web/`. Playback in a Chromium touch viewport exercises a web audio graph. Physical speakers, headphones and human response require listening on those devices.
