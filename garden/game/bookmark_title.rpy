init python:
    def folio_bookmark_title(event, what=None, end=None, interact=True, **kwargs):
        if not interact or not what:
            return
        if event == "begin":
            # The section name remains safe if a reader stops during a reveal.
            store.save_name = store.folio_section
        elif event == "slow_done":
            # Use only the revealed segment, including on the two-part cabinet cue.
            visible = renpy.filter_text_tags(what[:end], allow=[]).strip(" \n“”‘’")
            if visible:
                if len(visible) > 10:
                    visible = visible[:9].rstrip("，。；：、？！“”‘’") + "…"
                store.save_name = visible

    config.all_character_callbacks.append(folio_bookmark_title)
