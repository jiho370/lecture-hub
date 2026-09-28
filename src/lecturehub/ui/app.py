"""Lecture Hub desktop app: pywebview (WebView2) window around web/index.html.

Run without a console: ``pythonw -m lecturehub.ui.app``.
Environment (verification only): LECTUREHUB_UI_CDP_PORT enables the WebView2
DevTools port for screenshots; LECTUREHUB_UI_FAKE_ENGINE uses a synthetic source.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"
ICON = Path(__file__).resolve().parent / "assets" / "app.ico"


class Api:
    """Methods exposed to JavaScript as window.pywebview.api.* (private fields are not exposed)."""

    def __init__(self, backend):
        self._backend = backend
        self._main = None
        self._mini = None
        self._quitting = False

    # data
    def init(self):
        return self._backend.init_info()

    def state(self):
        return self._backend.state()

    # recording
    def probe(self, mode="mic", device_name=None):
        return self._backend.probe(mode, device_name)

    def start(self, course, mode="mic", device_name=None):
        return self._backend.start(course, mode, device_name)

    def set_selection(self, course, mode="mic", device_name=None):
        return self._backend.set_selection(course, mode, device_name)

    def start_selected(self):
        return self._backend.start_selected()

    def selection(self):
        return self._backend.selection

    def bookmark(self):
        return self._backend.bookmark()

    def stop(self):
        return self._backend.stop()

    # after recording
    def transcription_check(self):
        return self._backend.transcription_check()

    def transcription_start(self, consent=False):
        return self._backend.transcription_start(bool(consent))

    def save_memo(self, course, text):
        return self._backend.save_memo(course, text)

    def open_folder(self, path):
        return self._backend.open_folder(path)

    # windows
    def show_mini(self):
        if self._mini is not None:
            self._main.hide()
            self._mini.show()
        return {"ok": self._mini is not None}

    def show_main(self):
        if self._mini is not None:
            self._mini.hide()
        self._main.show()
        return {"ok": True}

    def set_on_top(self, on):
        if self._mini is not None:
            self._mini.on_top = bool(on)
        return {"ok": True, "on_top": bool(on)}

    # window events
    def _on_main_closing(self):
        if self._backend.recording:
            keep_going = self._main.create_confirmation_dialog(
                "녹음 중입니다",
                "녹음 중입니다.\n\n창을 닫아도 녹음은 계속되고, 앱을 다시 열면 이어서 볼 수 있습니다.\n"
                "녹음을 끝내려면 [취소]를 누르고 녹음 버튼으로 종료하세요.\n\n창을 닫을까요?")
            if not keep_going:
                return False
        self._quitting = True
        return True

    def _on_main_closed(self):
        if self._mini is not None:
            self._mini.destroy()

    def _on_mini_closing(self):
        if self._quitting:
            return True
        self.show_main()  # closing the mini window returns to the main window
        return False


def main() -> int:
    import webview

    from .backend import Backend

    backend = Backend(fake_engine=bool(os.environ.get("LECTUREHUB_UI_FAKE_ENGINE")))
    api = Api(backend)
    port = os.environ.get("LECTUREHUB_UI_CDP_PORT")
    if port:
        webview.settings["REMOTE_DEBUGGING_PORT"] = int(port)
    webview.settings["ALLOW_DOWNLOADS"] = False
    size = os.environ.get("LECTUREHUB_UI_SIZE")  # "WxH" for verification; default is maximized
    width, height = (int(v) for v in size.split("x")) if size else (1280, 760)
    main_window = webview.create_window(
        "Lecture Hub", url=str(WEB / "index.html"), js_api=api, width=width, height=height,
        min_size=(1100, 640), maximized=not size, background_color="#f5f0e8", text_select=True)
    mini = webview.create_window(
        "수업 녹음 · 미니", url=str(WEB / "mini.html"), js_api=api, width=340, height=150,
        resizable=False, hidden=True, on_top=True, background_color="#f5f0e8")
    api._main, api._mini = main_window, mini
    main_window.events.closing += api._on_main_closing
    main_window.events.closed += api._on_main_closed
    mini.events.closing += api._on_mini_closing
    webview.start(icon=str(ICON) if ICON.exists() else None, private_mode=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
