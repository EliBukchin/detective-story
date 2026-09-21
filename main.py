from pathlib import PurePath
from typing import List

from textual.app import App
from textual.driver import Driver
from UI.base import AppBase
from UI.main_menu import MainMenu


class TheApp(App[int], AppBase):

    def __init__(
        self,
        driver_class: type[Driver] | None = None,
        css_path: str | PurePath | List[str | PurePath] | None = None,
        watch_css: bool = False,
        ansi_color: bool | None = None,
    ):
        super().__init__(driver_class, css_path, watch_css, ansi_color)
        AppBase.__init__(self)

    def on_mount(self) -> None:
        self.title = "Detective Story"
        self.push_screen(MainMenu())

    def on_unmount(self) -> None:
        self.mixer.stop()
        self.mixer.close()

if __name__ == "__main__":
    app = TheApp()
    app.run()
