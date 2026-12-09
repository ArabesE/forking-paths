(() => {
    const entry = document.getElementById("folio-entry");
    const message = document.getElementById("folio-entry-state");
    const progress = document.getElementById("folio-entry-progress");
    const retry = document.getElementById("folio-entry-retry");
    const toggle = document.getElementById("ContextButton");
    const menu = document.getElementById("ContextMenu");
    const container = document.getElementById("ContextContainer");
    const canvas = document.getElementById("canvas");
    let graphicsError = false;
    let failed = false;

    function fail(text) {
        failed = true;
        document.body.classList.add("folio-error");
        entry.hidden = false;
        message.textContent = text;
        progress.hidden = true;
        retry.hidden = false;
        retry.focus();
    }

    function noGraphics() {
        fail("浏览器未能开启 WebGL 2 图形显示。请用新版 Safari、Chrome 或 Firefox 打开这个链接，并确认图形加速可用。");
    }

    window.folioLoading = {
        message(text) {
            if (/Could not set video mode|Failed to create WebGL context/i.test(text)) graphicsError = true;
            if (entry.hidden || failed) return;
            if (/引擎|Downloading engine/.test(text)) message.textContent = "正在载入引擎…";
            else if (/载入《|Downloading game/.test(text)) message.textContent = "正在载入文字与画面…";
            else if (/Unpacking|Loading script/i.test(text)) message.textContent = "正在展开书页…";
        },
        progress(done, total) {
            if (entry.hidden || failed || !total) return;
            progress.max = total;
            progress.value = done;
        },
        error(reason) {
            if (failed) return;
            if (graphicsError) return noGraphics();
            if (/load game|download game/i.test(reason)) return fail("作品文件未能下载。请检查网络连接后重新载入。");
            fail("游戏未能继续运行。请重新载入页面，再从存档接续。");
        },
        ready() {
            if (failed) return;
            document.body.classList.remove("folio-loading");
            entry.hidden = true;
        }
    };

    retry.addEventListener("click", () => location.reload());
    const menuObserver = new MutationObserver(() => {
        const open = menu.style.display !== "none";
        container.classList.toggle("shown", open);
        toggle.setAttribute("aria-expanded", String(open));
        if (open) menu.querySelector("a")?.focus();
    });
    menuObserver.observe(menu, { attributes: true, attributeFilter: ["style"] });
    // Ren'Py uses Tab for skip. Offer the standard keyboard context-menu shortcut
    // from the game canvas without consuming Tab during ordinary reading.
    window.addEventListener("keydown", event => {
        if (entry.hidden && event.shiftKey && event.key === "F10") {
            event.preventDefault();
            event.stopImmediatePropagation();
            toggle.click();
            if (menu.style.display === "none") canvas.focus();
        }
    }, true);
    menu.addEventListener("click", event => {
        if (event.target.closest("a")) toggle.focus({ preventScroll: true });
    });
    container.addEventListener("keydown", event => {
        if (menu.style.display !== "none" && event.key === "Escape") {
            event.preventDefault();
            toggle.click();
            toggle.focus();
        }
        event.stopPropagation();
    });
    container.addEventListener("keyup", event => event.stopPropagation());
    container.addEventListener("focusout", event => {
        if (menu.style.display !== "none" && event.relatedTarget && !container.contains(event.relatedTarget)) {
            toggle.click();
        }
    });

    function load(src, next) {
        const script = document.createElement("script");
        script.src = src;
        script.onload = next;
        script.onerror = () => fail("载入引擎时网络连接中断，请重新载入。");
        document.body.appendChild(script);
    }
    if (typeof WebAssembly !== "object") return fail("当前浏览器无法运行 WebAssembly。请用新版浏览器打开链接。");
    // Probe a separate canvas so SDL retains ownership of its context and options.
    const probe = document.createElement("canvas");
    const gl = probe.getContext("webgl2");
    if (!gl) return noGraphics();
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    canvas.setAttribute("aria-label", "小径分岔的花园 · 游戏画面");
    load("renpy-pre.js", () => load("renpy.js"));
})();
