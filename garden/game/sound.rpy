# Both microphones hear one performance. Start both perspectives in sync on
# the road, then move the listening position without stopping the record.
default garden_record_active = False
default garden_record_wait_from = None

init python:
    renpy.music.register_channel("record_garden", mixer="music", loop=True, stop_on_mute=False)
    renpy.music.register_channel("record_study", mixer="music", loop=True, stop_on_mute=False)

    config.main_menu_stop_channels.extend(["record_garden", "record_study"])

    def garden_fade_lane_on_music():
        # A queued Web track can already report its seek offset while it
        # decodes. Wait for movement on the disc's actual playback clock.
        start = store.garden_record_wait_from
        if start is not None:
            position = renpy.music.get_pos(channel="record_garden")
            if position is not None and abs(position - start) > .01:
                store.garden_record_wait_from = None
                renpy.music.stop(channel="music", fadeout=1.4)

    config.periodic_callbacks.append(garden_fade_lane_on_music)

    def garden_record_start(position=0.0):
        store.garden_record_active = True
        position = round(position % 48.0, 3) % 48.0
        store.garden_record_wait_from = position
        for channel, file, gain in [
                ("record_garden", "audio/disc_far.ogg", 1.0),
                ("record_study", "audio/disc_near.ogg", 0.0)]:
            renpy.music.set_volume(gain, channel=channel)
            if position:
                file = "<from %.3f loop 0>%s" % (position, file)
            renpy.music.play(file, channel=channel, loop=True, fadein=1.5,
                             synchro_start=True)

    def garden_record_approach():
        # Bookmarks saved by the previous single-channel implementation
        # may already be inside the gate. Retain their current phrase.
        if not store.garden_record_active:
            garden_record_start(renpy.music.get_pos(channel="music") or 0.0)
        renpy.music.set_volume(0.0, delay=.9, channel="record_garden")
        renpy.music.set_volume(1.0, delay=.9, channel="record_study")

    def garden_record_leave():
        store.garden_record_active = False
        store.garden_record_wait_from = None
        renpy.music.stop(channel="record_garden", fadeout=1.5)
        renpy.music.stop(channel="record_study", fadeout=1.5)
