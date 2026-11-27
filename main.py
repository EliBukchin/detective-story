from pathlib import PurePath
from typing import List

from textual.app import App
from textual.driver import Driver
from UI.base import AppBase
from UI.loading import LoadingScreen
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
        self.title = "Detective Story"
        AppBase.__init__(self)

    def on_load(self, success: bool):
        if success:
            self.push_screen(MainMenu())
        else:
            print("Error: Failed to load game resources")
            self.app.exit(1)  # pyright: ignore[reportUnknownMemberType]

    def on_mount(self) -> None:
        self.push_screen(LoadingScreen())
        self.load(self.on_load)

    def on_unmount(self) -> None:
        self.mixer.stop()
        self.mixer.close()


if __name__ == "__main__":
    app = TheApp()
    app.run()
