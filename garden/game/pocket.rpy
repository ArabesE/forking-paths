# Web phones keep the same script, native history, mixer and bookmark namespace.
# The virtual width stays equal to the artwork width in both orientations.
init -3 python:
    def folio_phone_height():
        if not renpy.emscripten:
            return 2296 if renpy.variant("portrait") else 720
        import emscripten
        portrait = emscripten.run_script_int("window.innerHeight > window.innerWidth")
        if not portrait:
            return 720
        ratio = emscripten.run_script_int("Math.round(window.innerHeight / window.innerWidth * 1280 / 80) * 80")
        return max(1840, min(ratio, 3040))

    folio_is_phone = renpy.variant("phone")
    if renpy.emscripten and not folio_is_phone:
        import emscripten
        folio_is_phone = bool(emscripten.run_script_int(
            "matchMedia('(pointer: coarse)').matches && Math.min(innerWidth, innerHeight) < 720"
        ))
    if folio_is_phone:
        config.variants.insert(0, "folio_phone")

init python:
    def folio_tall():
        return config.screen_height > 1280

    def folio_phone_scale():
        if not renpy.emscripten:
            return 1.72 if folio_tall() else 1.0
        import emscripten
        # Match CSS touch size on narrow phones as well as larger handsets.
        extent = emscripten.run_script_int("Math.round(Math.min(innerWidth, innerHeight))")
        if folio_tall():
            return max(1.58, min(2.10, 670.0 / max(1, extent)))
        return max(1.0, min(1.15, 370.0 / max(1, extent)))

    folio_ui_scale = folio_phone_scale() if folio_is_phone else 1.0

    def pocket_size(value):
        return int(value * folio_ui_scale)

    def folio_position_plate():
        # Scene art and the overprinted letter occupy the same 1280 x 720 plate.
        # The short landscape illustration strip follows the figures' eye and hand
        # level. Portrait displays the complete plate above the text.
        offset = 720 - config.screen_height if folio_tall() else -95
        config.layer_transforms["master"] = [Transform(yoffset=offset)]

    def folio_check_orientation():
        global folio_ui_scale
        target = folio_phone_height()
        if target == config.screen_height:
            scale = folio_phone_scale()
            if abs(folio_ui_scale - scale) > 0.025:
                folio_ui_scale = scale
                renpy.restart_interaction()
            return
        config.screen_height = target
        folio_ui_scale = folio_phone_scale()
        folio_position_plate()
        # The WebGL renderer caches its virtual size at initialization. Updating
        # only config.screen_height reflows screens but leaves input and GL projection
        # in the former aspect ratio. Rebind the existing renderer before redrawing.
        renpy.display.interface.set_mode()
        # SDL recreates its backing canvas at the virtual dimensions. Its normal
        # resize handler must then restore the actual CSS viewport and pixel ratio.
        import emscripten
        emscripten.run_script("window.dispatchEvent(new Event('resize'))")
        renpy.display_reset()
        renpy.restart_interaction()

    if folio_is_phone:
        folio_position_plate()
        if renpy.emscripten:
            config.periodic_callbacks.append(folio_check_orientation)

screen pocket_button(caption, act, width=None, primary=False):
    textbutton caption:
        action act
        style "folio_button"
        xminimum (width or pocket_size(132))
        yminimum pocket_size(86)
        padding (pocket_size(17), 0)
        text_size pocket_size(29)
        text_yalign 0.5 text_xalign 0.5
        text_color ("#152021" if primary else folio_paper)
        background (Solid(folio_accent) if primary else Solid("#24332f"))
        hover_background (Solid("#e5c69d") if primary else Solid("#4a5950"))
        selected_background Solid("#534a38")

screen main_menu():
    variant "folio_phone"
    tag menu
    $ tall = folio_tall()
    $ h = config.screen_height
    add Solid(folio_ink)
    $ cover = 525 if h < 2350 else 680
    $ compact = tall and h < 2350
    add "art/folio.webp" xpos 0 ypos 0
    if tall:
        add Solid("#142020") ypos cover xsize 1280 ysize (h-cover)
        add Solid(folio_accent) xpos 75 ypos (cover+65) xysize (90,4)
    else:
        add Solid("#101b1ce8") xysize (690,720)
    vbox:
        xpos (75 if tall else 64) ypos (cover+117 if tall else 82) spacing pocket_size(10)
        text "豪尔赫·路易斯·博尔赫斯" font folio_sans size pocket_size(26) color folio_muted
        if tall:
            text "小径分岔" font folio_serif size (107 if compact else 145)
            text "的花园" font folio_serif size (107 if compact else 145) xoffset 140
            add Solid("#85816a") xsize 770 ysize 2
        else:
            text "小径分岔的花园" font folio_serif size 66
    vbox:
        xpos (75 if tall else 64) ypos (h-128 if tall else 288) yanchor (1.0 if tall else 0.0) spacing pocket_size(10)
        if renpy.newest_slot(r"[^_]"):
            use pocket_button("接续前读", Continue(), pocket_size(272), True)
            use pocket_button("从头阅读", Start(), pocket_size(272))
        else:
            use pocket_button("开始阅读", Start(), pocket_size(272), True)
        null height pocket_size(8)
        hbox:
            spacing pocket_size(12)
            use pocket_button("读档", ShowMenu("load"))
            use pocket_button("设置", ShowMenu("preferences"))
            use pocket_button("题记", ShowMenu("about"))

screen say(who, what):
    variant "folio_phone"
    $ tall = folio_tall()
    $ h = config.screen_height
    $ paper = folio_section in ("扉页","史料") or folio_register == "news"
    $ is_leaf = folio_section == "扉页"
    $ pad = 62 if tall else 50
    $ bar = pocket_size(99)
    $ landscape_top = (285 if persistent.folio_large else 322) - int(max(0, folio_ui_scale - 1) * 230)
    $ top = (680 if tall else (118 if paper else landscape_top)) if folio_register != "last" else 0
    $ page_size = pocket_size(39 if persistent.folio_large else 34)
    $ ink = "#2c322b" if paper else "#f3ecdc"
    $ caption = "#62583f" if paper else folio_accent

    window:
        id "window"
        xpos 0 ypos top xsize 1280 ysize (h-top)
        background Solid("#e8dfcc" if paper else "#142020f9")
        padding (0,0)
        fixed:
            if folio_register != "last":
                add Solid("#a59473") xsize 1280 ysize 2
                text (who or folio_section) id "who":
                    xpos pad ypos pocket_size(18)
                    font folio_sans size pocket_size(24) color caption
                if folio_register == "news":
                    add Solid("#89826e") xpos pad ypos pocket_size(64) xsize (1280-2*pad) ysize 2
            if is_leaf or folio_register == "last":
                text what id "what":
                    xcenter 640 ycenter ((h-top-bar)//2) xmaximum (1280-2*pad)
                    font folio_serif size (pocket_size(55) if is_leaf and not folio_note else page_size)
                    color ink textalign 0.5 language "japanese-normal"
            else:
                text what id "what":
                    xpos pad ypos pocket_size(74) xsize (1280-2*pad)
                    font folio_serif size page_size color ink
                    line_spacing pocket_size(3) layout "greedy" language "japanese-normal"

    add Solid(folio_ink) ypos (h-bar) xsize 1280 ysize bar
    add Solid("#7c806d") ypos (h-bar) xsize 1280 ysize 2
    hbox:
        xpos (28 if tall else 42) ypos (h-bar+pocket_size(6)) spacing pocket_size(8)
        use pocket_button("菜单", ShowMenu("folio_pocket_menu"))
        if folio_note:
            use pocket_button("原注", Show("folio_note_sheet", note_id=folio_note))
        elif folio_compare:
            use pocket_button("对读", Show("folio_compare_sheet"))
        else:
            use pocket_button("回退", Rollback())
    hbox:
        xalign 1.0 xoffset (-28 if tall else -42) ypos (h-bar+pocket_size(6))
        use pocket_button("下一段　›", Return(True), pocket_size(194), True)

screen pocket_header(title, back=Return()):
    add Solid(folio_ink)
    text title xpos pocket_size(116) ypos pocket_size(24) font folio_serif size pocket_size(42)
    hbox:
        xalign 1.0 xoffset -45 ypos pocket_size(15)
        use pocket_button("返回", back)
    add Solid("#6c7564") xpos 55 ypos pocket_size(106) xsize 1170 ysize 2

screen folio_pocket_menu():
    tag menu
    use pocket_header("阅读菜单")
    vbox:
        xpos 55 ypos pocket_size(138) spacing pocket_size(17)
        $ columns, rows = (2,4) if folio_tall() else (4,2)
        grid columns rows:
            spacing pocket_size(13)
            for label, act in [("回顾",ShowMenu("history")),("存档",ShowMenu("save")),("读档",ShowMenu("load")),("阅读设置",ShowMenu("preferences")),("自动翻页",[Preference("auto-forward","toggle"),Return()]),("快进已读",Skip()),("操作说明",ShowMenu("help")),("书名页",MainMenu())]:
                use pocket_button(label,act,(565 if folio_tall() else 279))

screen pocket_option(caption, options):
    if folio_tall():
        text caption size pocket_size(25) color folio_muted
    hbox:
        spacing pocket_size(10)
        if not folio_tall():
            fixed:
                xysize (240,78)
                text caption size 26 yalign 0.5 color folio_muted
        for caption, action in options:
            use pocket_button(caption, action)

screen preferences():
    variant "folio_phone"
    tag menu
    use pocket_header("阅读设置")
    viewport:
        xpos 55 ypos pocket_size(124) xsize 1170 ysize (config.screen_height-pocket_size(135))
        draggable True mousewheel True
        vbox:
            spacing pocket_size(10)
            use pocket_option("正文字号",[("标准",SetField(persistent,"folio_large",False)),("大字",SetField(persistent,"folio_large",True))])
            use pocket_option("文字呈现",[("整页",Preference("text speed",0)),("逐字",Preference("text speed",45))])
            use pocket_option("自动翻页",[("较慢",Preference("auto-forward time",26)),("适中",Preference("auto-forward time",18)),("较快",Preference("auto-forward time",10))])
            use pocket_option("场景过渡",[("渐变",Preference("transitions","all")),("直接切换",Preference("transitions","none"))])
            if folio_voice_available:
                use pocket_option("系统朗读",[("关闭",Preference("self voicing","disable")),("开启",Preference("self voicing","enable"))])
            for mix, caption in [("music","音乐与环境声"),("main","总音量")]:
                hbox:
                    spacing 18
                    fixed:
                        xysize ((380 if folio_tall() else 240),pocket_size(78))
                        text caption yalign 0.5 size pocket_size(25) color folio_muted
                    bar:
                        value MixerValue(mix)
                        xsize (410 if folio_tall() else 395) ysize pocket_size(30) yalign 0.5
                        left_bar Solid("#cda77b") right_bar Solid("#394842") thumb Solid("#ece2ca",xysize=(pocket_size(12),pocket_size(30)))
                    use pocket_button(("恢复" if preferences.get_mute(mix) else "静音"), Preference("mixer " + mix + " mute","toggle"))
            use pocket_button("操作说明",ShowMenu("help"))

screen help():
    variant "folio_phone"
    tag menu
    use pocket_header("操作说明")
    vbox:
        xpos 55 ypos pocket_size(147) xsize 1120 spacing pocket_size(22)
        for detail in ["轻点正文，显示本段余下的字。再点一次，继续阅读。","点「菜单」可以存读档、回顾和调整字号。回顾页可以上下滑动。","遇到原注或两种写法，点页脚的「原注」或「对读」。合上后回到原句。"]:
            text detail font folio_serif size pocket_size(31) line_spacing 4

screen history():
    variant "folio_phone"
    tag menu
    predict False
    use pocket_header("回顾")
    $ notes = {getattr(entry, "folio_note", 0) for entry in _history_list}
    $ versions = any(getattr(entry, "folio_compare", False) for entry in _history_list)
    $ margins = bool(notes & {1,2}) or versions
    if margins:
        hbox:
            xpos 55 ypos pocket_size(122) spacing pocket_size(10)
            if 1 in notes:
                use pocket_button("题献注",Show("folio_note_sheet",note_id=1))
            if 2 in notes:
                use pocket_button("编者注",Show("folio_note_sheet",note_id=2))
            if versions:
                use pocket_button("对读",Show("folio_compare_sheet"))
    $ top = pocket_size(226 if margins else 132)
    viewport:
        xpos 55 ypos top xsize 1170 ysize (config.screen_height-top-25)
        draggable True mousewheel True yinitial 1.0
        vbox:
            spacing pocket_size(18) xsize 1130
            if not _history_list:
                text "尚无阅读记录。" size pocket_size(30)
            for entry in _history_list:
                if entry.who:
                    text renpy.filter_text_tags(entry.who,allow=[]) substitute False size pocket_size(24) color folio_accent
                text renpy.filter_text_tags(entry.what,allow=["b","i","u"]) substitute False font folio_serif size pocket_size(36 if persistent.folio_large else 31) language "japanese-normal"
                add Solid("#39443c") xsize 1130 ysize 1

screen save():
    variant "folio_phone"
    tag menu
    default tab = "1"
    use pocket_slots(True,tab)

screen load():
    variant "folio_phone"
    tag menu
    default tab = "1"
    use pocket_slots(False,tab)

screen pocket_slots(writing,tab):
    use pocket_header("存档" if writing else "读档")
    hbox:
        xpos 55 ypos pocket_size(123) spacing pocket_size(9)
        for page in ["1","2","3"] + ([] if writing else ["auto"]):
            use pocket_button(("自动" if page=="auto" else "册 "+page),SetScreenVariable("tab",page))
    viewport:
        xpos 55 ypos pocket_size(217) xsize 1170 ysize (config.screen_height-pocket_size(228))
        draggable True mousewheel True
        $ columns, rows = (1,6) if folio_tall() else (3,2)
        grid columns rows:
            spacing pocket_size(12)
            for slot in range(1,7):
                $ used = FileLoadable(slot,page=tab)
                $ stamp = FileTime(slot,format="%m.%d  %H:%M",page=tab)
                button:
                    action (FileSave(slot,page=tab) if writing else FileLoad(slot,page=tab))
                    xysize ((1135 if folio_tall() else 368),pocket_size(151))
                    background Solid("#253532") hover_background Solid("#3c4d43") insensitive_background Solid("#1b2827")
                    padding (pocket_size(18),pocket_size(10))
                    hbox:
                        spacing pocket_size(16)
                        if folio_tall() and used:
                            add FileScreenshot(slot,page=tab) xysize (258,145) yalign 0.5
                        vbox:
                            spacing 1
                            text ("书签 %02d" % slot) size pocket_size(24) color folio_accent
                            text ((FileSaveName(slot,page=tab) or "阅读记录") if used else "空位") size pocket_size(28)
                            if used:
                                text stamp size pocket_size(22) color folio_muted

screen pocket_note(title, body, close):
    add Solid("#071112e5")
    frame:
        align (0.5,0.5) xsize 1160 padding (45,32) background Solid(folio_paper)
        vbox:
            spacing pocket_size(14)
            text title size pocket_size(26) color "#67533e"
            add Solid("#ae9f84") xsize 1070 ysize 2
            text body font folio_serif size pocket_size(36 if persistent.folio_large else 32) color folio_ink language "japanese-normal"
            use pocket_button("合上注页",close)

screen folio_note_sheet(note_id):
    variant "folio_phone"
    modal True
    zorder 195
    key "game_menu" action Hide("folio_note_sheet")
    use pocket_note(("题献　·　注一" if note_id==1 else "证词　·　注二"),(folio_note_one if note_id==1 else folio_note_two),Hide("folio_note_sheet"))

screen folio_compare_sheet():
    variant "folio_phone"
    modal True
    zorder 195
    key "game_menu" action Hide("folio_compare_sheet")
    add Solid(folio_paper)
    text "同一章的两种写法" xpos pocket_size(116) ypos pocket_size(21) size pocket_size(40) font folio_serif color folio_ink
    hbox:
        xalign 1.0 xoffset -40 ypos pocket_size(12)
        use pocket_button("合上手稿", Hide("folio_compare_sheet"))
    add Solid("#a8997e") xpos 49 ypos pocket_size(104) xsize 1175 ysize 2
    viewport:
        xpos 50 ypos pocket_size(127) xsize 1170 ysize (config.screen_height-pocket_size(143))
        draggable True mousewheel True
        vbox:
            spacing pocket_size(16) xsize 1170
            if folio_tall():
                use pocket_passage("其一　荒山",folio_army_hill,1140)
                use pocket_passage("其二　宫殿",folio_army_feast,1140)
            else:
                hbox:
                    spacing 34
                    use pocket_passage("其一　荒山",folio_army_hill,559)
                    use pocket_passage("其二　宫殿",folio_army_feast,559)
            add Solid("#b2a287") xsize 1155 ysize 2
            use pocket_passage("两种写法共同的末句",folio_army_refrain,1140)

screen pocket_passage(title, passage, width):
    vbox:
        xsize width spacing pocket_size(5)
        text title size pocket_size(24) color "#725538"
        text passage font folio_serif size pocket_size(34 if persistent.folio_large else 30) color folio_ink language "japanese-normal"

screen about():
    variant "folio_phone"
    tag menu
    use pocket_header("题记")
    use pocket_credits(False)

screen colophon():
    variant "folio_phone"
    modal True
    add Solid(folio_ink)
    use pocket_credits(True)

screen pocket_credits(ending):
    vbox:
        xpos 66 ypos (pocket_size(206) if folio_tall() else (100 if ending else 142))
        spacing pocket_size(10)
        text "小径分岔的花园" size pocket_size(49) font folio_serif
        text "豪尔赫·路易斯·博尔赫斯　著" size pocket_size(30)
        null height pocket_size(6)
        text "王永年　译　／　上海译文出版社　2015 年 6 月版" size pocket_size(27) color folio_muted
        text "Novel Visual Studio　·　Ren’Py" size pocket_size(27) color folio_muted
        text "思源宋体与思源黑体　／　Noto CJK" size pocket_size(25) color folio_muted
        if ending:
            null height pocket_size(16)
            use pocket_button("合卷　›",Return())

screen confirm(message, yes_action, no_action):
    variant "folio_phone"
    modal True
    zorder 200
    add Solid("#091313d9")
    frame:
        align (0.5,0.5) xsize 1100 padding (48,36) background Solid("#273631")
        vbox:
            spacing pocket_size(24)
            text _(message) font folio_serif size pocket_size(33)
            hbox:
                spacing pocket_size(20)
                use pocket_button("取消",no_action)
                use pocket_button("确定",yes_action)
    key "game_menu" action no_action
