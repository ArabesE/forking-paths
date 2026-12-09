# The text remains live at every size, including on the title and in the archive.
init -2 python:
    gui.init(1280, folio_phone_height() if folio_is_phone else 720)

define config.name = "小径分岔的花园"
define config.version = "1.0"
define config.save_directory = "ForkingPaths-1916-zh"
define config.language = "schinese"
define config.history_length = 400
define config.autosave_frequency = 10
define config.thumbnail_width = 232
define config.thumbnail_height = 130
define config.window = "auto"
define config.enter_transition = None
define config.exit_transition = None
define config.intra_transition = None
define config.after_load_transition = None
define config.default_text_cps = 45
define config.default_afm_time = 18
define _game_menu_screen = "folio_pocket_menu" if folio_is_phone else "preferences"

define folio_serif = "fonts/NotoSerifSC.otf"
define folio_sans = "fonts/NotoSansSC.otf"
define folio_ink = "#101b1c"
define folio_paper = "#ede5d4"
define folio_accent = "#d6ac78"
define folio_muted = "#b8c0af"
define gui.text_font = folio_serif
define gui.interface_text_font = folio_sans
define gui.name_text_font = folio_sans
default persistent.folio_large = False
default folio_section = "手记"
default folio_register = ""

init python:
    folio_fullscreen_available = True
    folio_voice_available = True
    if renpy.emscripten:
        import emscripten
        folio_fullscreen_available = bool(emscripten.run_script_int("document.fullscreenEnabled === true"))
        folio_voice_available = bool(emscripten.run_script_int("'speechSynthesis' in window"))

    # Attach only material available when this particular history entry was read.
    def folio_index_marginalia(entry):
        entry.folio_note = folio_note
        entry.folio_compare = folio_compare

    config.history_callbacks.append(folio_index_marginalia)

style default:
    font folio_sans
    language "unicode"
    color folio_paper
    size 22

style folio_button is button:
    background None
    hover_background Solid("#30403c")
    selected_background Solid("#334038")
    padding (13, 7)
    focus_mask None

style folio_button_text is button_text:
    font folio_sans
    size 20
    color folio_paper
    hover_color "#fff9ea"
    selected_color "#ffcf89"
    insensitive_color "#7f8985"

style folio_small_button is folio_button:
    padding (12, 7)

style folio_small_button_text is folio_button_text:
    size 18
    color folio_muted

style folio_title_button is folio_button:
    padding (10, 8)
    xsize 200

style folio_title_button_text is folio_button_text:
    font folio_serif
    size 26

style folio_head is text:
    font folio_serif
    size 42

style folio_caption is text:
    color folio_accent
    size 17

style folio_verticalbar is vscrollbar:
    xsize 5
    base_bar Solid("#34433e")
    thumb Solid("#a99b7b")
    unscrollable "hide"

screen folio_backdrop():
    add Solid(folio_ink)
    if renpy.loadable("art/folio.webp"):
        add "art/folio.webp"

screen main_menu():
    tag menu
    use folio_backdrop
    add Solid("#0c181be8") xysize (563,720)
    add Solid("#b59668") xpos 562 xysize (1,720)
    add Solid("#b59668") xpos 80 ypos 116 xysize (46,2)
    text "豪尔赫·路易斯·博尔赫斯" xpos 80 ypos 135 font folio_sans size 20 color folio_muted
    text "小径分岔" xpos 75 ypos 182 font folio_serif size 77
    text "的花园" xpos 153 ypos 277 font folio_serif size 77
    add Solid("#747c6f") xpos 80 ypos 429 xysize (391,1)
    vbox:
        xpos 69 ypos 455 spacing 6
        if renpy.newest_slot(r"[^_]"):
            textbutton "接续前读" style "folio_title_button" action Continue()
            textbutton "从头阅读" style "folio_button" action Start()
        else:
            textbutton "开始阅读" style "folio_title_button" action Start()
        hbox:
            spacing 5
            textbutton "读档" style "folio_button" action ShowMenu("load")
            textbutton "设置" style "folio_button" action ShowMenu("preferences")
            textbutton "题记" style "folio_button" action ShowMenu("about")
    if not renpy.emscripten:
        textbutton "退出" xpos 69 ypos 647 style "folio_small_button" action Quit(confirm=True)

screen say(who, what):
    style_prefix "say"
    $ pane_top = 372 if persistent.folio_large else 455
    if folio_section in ("扉页", "史料"):
        window:
            id "window"
            background None
            xysize (1280,720)
            padding (0,0)
            fixed:
                add Solid("#0b111489") xpos 79 ypos 70 xysize (929,540)
                add Solid("#b9ae96") xpos 72 ypos 65 xysize (929,540)
                add Solid("#eadfca") xpos 68 ypos 59 xysize (929,540)
                add Solid("#9b8461") xpos 119 ypos 118 xysize (49,2)
                text folio_section xpos 185 ypos 101 font folio_sans size 20 color "#695943"
                if folio_section == "扉页":
                    text what id "what":
                        xcenter 532 ycenter 322 xmaximum 840
                        font folio_serif size ((41 if persistent.folio_large else 33) if folio_note else 64)
                        color "#293530" textalign 0.5
                else:
                    text what id "what":
                        xpos 120 ypos (433 if what == "证言记录缺了前两页。" else 186) xsize 810
                        font folio_serif size (36 if persistent.folio_large else 30)
                        color "#293530" line_spacing 4 layout "greedy" language "japanese-normal"
                if folio_note:
                    textbutton "查看原注" xpos 746 ypos 503 style "folio_button" background Solid(folio_ink) action Show("folio_note_sheet", note_id=folio_note)
        add Solid("#142020fa") ypos 665 xysize (1280,55)
    elif folio_register == "news":
        window:
            id "window"
            xpos 164 ypos 272 xysize (952,350)
            background Solid("#e1d8c2") padding (48,32)
            fixed:
                add Solid("#524d42") ysize 3 xsize 856
                add Solid("#807966") ypos 9 ysize 1 xsize 856
                text "证词" xpos 2 ypos 24 color "#5e594c" size 18
                text what id "what":
                    xpos 0 ypos 74 xsize 852 font folio_serif size (36 if persistent.folio_large else 31)
                    line_spacing 4 color "#282d26" language "japanese-normal"
        add Solid(folio_ink) ypos 655 xysize (1280,65)
    elif folio_register == "last":
        window:
            id "window"
            xysize (1280,720) padding (0,0) background Solid("#101b1c")
            fixed:
                text what id "what":
                    xalign 0.5 yalign 0.48 xmaximum 1000 text_align 0.5
                    font folio_serif size (40 if persistent.folio_large else 33) color folio_paper
    else:
        window:
            id "window"
            background Solid("#142020f9")
            xpos 0 ypos pane_top xsize 1280 ysize (720-pane_top)
            padding (0,0)
            fixed:
                add Solid("#9e8d6e") xysize (1280,1)
                add Solid(folio_accent) xpos 75 ypos 26 xysize (22,2)
                if who:
                    text who id "who" xpos 114 ypos 12 font folio_sans size 18 color folio_accent
                else:
                    text folio_section xpos 114 ypos 12 font folio_sans size 18 color folio_accent
                hbox:
                    xalign 1.0 xoffset -63 ypos 3
                    if folio_note:
                        textbutton "查看原注" style "folio_button" action Show("folio_note_sheet", note_id=folio_note)
                    if folio_compare:
                        textbutton "对读两种写法" style "folio_button" action Show("folio_compare_sheet")
                text what id "what":
                    xpos 75 ypos 57 xsize 1130
                    font folio_serif size (36 if persistent.folio_large else 30)
                    line_spacing 4
                    layout "greedy"
                    language "japanese-normal"
                    color "#f3ecdc"
    add Solid("#74827468") xpos 75 ypos 665 xysize (1130,1)
    hbox:
        xpos 61 ypos 673 spacing 3
        textbutton "回退" style "folio_small_button" action Rollback()
        textbutton "回顾" style "folio_small_button" action ShowMenu("history")
        textbutton "存档" style "folio_small_button" action ShowMenu("save")
        textbutton "读档" style "folio_small_button" action ShowMenu("load")
        textbutton "自动" style "folio_small_button" action Preference("auto-forward", "toggle")
        textbutton "快进" style "folio_small_button" action Skip()
        textbutton "设置" style "folio_small_button" action ShowMenu("preferences")
    textbutton "下一段　›" xalign 1.0 xoffset -61 ypos 673 style "folio_small_button" action Return(True)

screen folio_page(title):
    add Solid(folio_ink)
    add Solid("#182626") xysize (270,720)
    add Solid("#566459") xpos 270 xysize (1,720)
    text "小径分岔的花园" xpos 42 ypos 55 size 24 font folio_serif
    add Solid("#a79575") xpos 43 ypos 110 xysize (42,2)
    vbox:
        xpos 29 ypos 158 spacing 10
        if not main_menu:
            textbutton "回顾" style "folio_button" action ShowMenu("history")
            textbutton "存档" style "folio_button" action ShowMenu("save")
        textbutton "读档" style "folio_button" action ShowMenu("load")
        textbutton "阅读设置" style "folio_button" action ShowMenu("preferences")
        textbutton "操作说明" style "folio_button" action ShowMenu("help")
        textbutton "题记" style "folio_button" action ShowMenu("about")
        if not main_menu:
            textbutton "回到书名页" style "folio_button" action MainMenu()
    textbutton ("返回书名页" if main_menu else "返回阅读") xpos 29 ypos 630 style "folio_button" action Return()
    text title xpos 329 ypos 45 style "folio_head"
    add Solid("#536157") xpos 330 ypos 124 xysize (880,1)
    fixed:
        xpos 330 ypos 154 xsize 880 ysize 525
        transclude

screen preferences():
    tag menu
    use folio_page("阅读设置"):
        vbox:
            spacing 12
            use folio_option("正文字号", [("标准", SetField(persistent, "folio_large", False)), ("大字", SetField(persistent, "folio_large", True))])
            use folio_option("文字呈现", [("整页", Preference("text speed", 0)), ("逐字", Preference("text speed", 45))])
            use folio_option("自动翻页", [("较慢", Preference("auto-forward time", 26)), ("适中", Preference("auto-forward time", 18)), ("较快", Preference("auto-forward time", 10))])
            use folio_option("场景过渡", [("渐变", Preference("transitions", "all")), ("直接切换", Preference("transitions", "none"))])
            if folio_fullscreen_available:
                use folio_option("显示", [(("页内" if renpy.emscripten else "窗口模式"), Preference("display", "window")), ("全屏", Preference("display", "fullscreen"))])
            if folio_voice_available:
                use folio_option("系统朗读", [("关闭", Preference("self voicing", "disable")), ("开启", Preference("self voicing", "enable"))])
            null height 2
            use folio_volume("音乐与环境声", "music")
            use folio_volume("总音量", "main")

screen folio_option(caption, items):
    hbox:
        ysize 39
        fixed:
            xysize (163,39)
            text caption size 21 color folio_muted yalign 0.5
        for item, act in items:
            textbutton item style "folio_button" action act

screen folio_volume(caption, mixer):
    hbox:
        spacing 20 ysize 35
        fixed:
            xysize (143,35)
            text caption size 21 color folio_muted yalign 0.5
        bar:
            value MixerValue(mixer)
            xsize 320 ysize 16 yalign 0.5
            left_bar Solid("#cda77b") right_bar Solid("#394842")
            thumb Solid("#ece2ca", xysize=(8,16))
        textbutton ("恢复" if preferences.get_mute(mixer) else "静音") id ("folio_mute_" + mixer) style "folio_small_button" action Preference("mixer " + mixer + " mute", "toggle")

screen history():
    tag menu
    predict False
    use folio_page("回顾"):
        if not _history_list:
            text "尚无阅读记录。" color folio_muted
        else:
            $ notes = {getattr(entry, "folio_note", 0) for entry in _history_list}
            $ versions = any(getattr(entry, "folio_compare", False) for entry in _history_list)
            $ has_margins = bool(notes & {1,2}) or versions
            vbox:
                spacing 14
                if has_margins:
                    hbox:
                        spacing 12
                        if 1 in notes:
                            textbutton "题献注" style "folio_button" action Show("folio_note_sheet", note_id=1)
                        if 2 in notes:
                            textbutton "原编者注" style "folio_button" action Show("folio_note_sheet", note_id=2)
                        if versions:
                            textbutton "对读两种写法" style "folio_button" action Show("folio_compare_sheet")
                hbox:
                    spacing 15
                    viewport id "past":
                        mousewheel True draggable True pagekeys True arrowkeys True
                        yinitial 1.0 xsize 847 ysize (448 if has_margins else 512)
                        vbox:
                            spacing 20 xsize 816
                            for passage in _history_list:
                                if passage.who:
                                    text renpy.filter_text_tags(passage.who, allow=[]) style "folio_caption" substitute False
                                text renpy.filter_text_tags(passage.what, allow=["b", "i", "u"]) substitute False font folio_serif size (32 if persistent.folio_large else 26) line_spacing 4
                                add Solid("#35433f") xysize (816,1)
                    vbar value YScrollValue("past") style "folio_verticalbar"

screen save():
    tag menu
    default tab = "1"
    use folio_slots(True,tab)

screen load():
    tag menu
    default tab = "1"
    use folio_slots(False,tab)

screen folio_slots(writing,tab):
    use folio_page("存档" if writing else "读档"):
        vbox:
            spacing 19
            hbox:
                spacing 5
                for number in ["1","2","3"]:
                    textbutton ("书签 " + number) style "folio_button" action SetScreenVariable("tab",number)
                if not writing:
                    textbutton "自动记录" style "folio_button" action SetScreenVariable("tab","auto")
            grid 2 3:
                spacing 12
                for slot in range(1,7):
                    $ used = FileLoadable(slot, page=tab)
                    $ stamp = FileTime(slot, format="%Y.%m.%d   %H:%M", page=tab)
                    button:
                        action (FileSave(slot,page=tab) if writing else FileLoad(slot,page=tab))
                        background Solid("#202e2c") hover_background Solid("#394944") insensitive_background Solid("#1b2827")
                        xysize (428,116) padding (10,10)
                        hbox:
                            spacing 15
                            if used:
                                add FileScreenshot(slot,page=tab) xysize (154,87) yalign 0.5
                            else:
                                add Solid("#293937") xysize (154,87) yalign 0.5
                            vbox:
                                yalign 0.5 spacing 7
                                text ("书签 %02d" % slot) size 18 color folio_accent
                                if used:
                                    text (FileSaveName(slot,page=tab) or "阅读记录") size 20
                                    text stamp size 16 color folio_muted
                                else:
                                    text "空位" color folio_muted size 20

screen help():
    tag menu
    use folio_page("操作说明"):
        vbox:
            spacing 15
            for shortcut, effect in [("左键　／　空格　／　回车", "读下一段"),("滚轮向上　／　Page Up","回退一段"),("滚轮向下　／　Page Down","重读已回退的段落"),("右键　／　Esc","打开菜单或返回阅读"),("Tab","开始或停止快进已读内容"),("H","隐藏或显示读页"),("方向键　＋　回车","选择并使用控件")]:
                hbox:
                    text shortcut size 22 xsize 415 color folio_muted
                    text effect size 22
            null height 12
            text "页边的原注与对读页可以随时合上。合上后回到原句。" xsize 800 font folio_serif size 24

screen about():
    tag menu
    use folio_page("题记"):
        use folio_credits

screen folio_credits():
    vbox:
        spacing 16
        text "小径分岔的花园" size 43 font folio_serif
        text "豪尔赫·路易斯·博尔赫斯　著" size 23
        null height 8
        text "中文底本" style "folio_caption"
        text "王永年　译　／　上海译文出版社　2015 年 6 月版" size 22
        text "视觉小说制作" style "folio_caption"
        text "Novel Visual Studio　·　Ren’Py" size 22
        text "字体" style "folio_caption"
        text "思源宋体与思源黑体　／　Noto CJK" size 22

screen colophon():
    modal True
    add Solid(folio_ink)
    add Solid("#ad986e") xpos 187 ypos 119 xysize (1,462)
    vbox:
        xpos 245 ypos 116 spacing 38
        use folio_credits
        textbutton "合卷　›" style "folio_button" action Return()

screen confirm(message, yes_action, no_action):
    modal True
    zorder 200
    add Solid("#091313cd")
    frame:
        align (0.5,0.5) xsize 650 background Solid("#22322f") padding (45,40)
        vbox:
            spacing 28
            text _(message) size 25 font folio_serif
            hbox:
                spacing 20
                textbutton "取消" style "folio_button" action no_action
                textbutton "确定" style "folio_button" action yes_action
    key "game_menu" action no_action

screen skip_indicator():
    text "快进已读内容" xpos 45 ypos 30 color folio_paper outlines [(1,"#182423",0,0)] size 18

screen notify(message):
    zorder 100
    frame:
        xpos 45 ypos 30 background Solid(folio_ink) padding (16,9)
        text message size 18
    timer 2.5 action Hide("notify")
