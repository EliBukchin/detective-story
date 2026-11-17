from textual import events
from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.widgets import Button, Label

from UI.dialogs import SettingsDialog
from UI.games import GamesScreen


class MainMenu(Screen[int]):
    CSS = """
        MainMenu {
            layout: vertical; 
        }

        #title-container {
            height: 50%;
            width: 100%;
            align: center middle; 
        }

        #title-container Label {
            text-style: bold;
        }

        #menu-container {
            height: 50%;
            width: 100%;
            align: center middle; 
        }

        #menu-container > Vertical {
            width: 30; 
            height: auto;
        }

        Button {
            width: 100%;
            margin-bottom: 1;
        }
    """

    def compose(self) -> ComposeResult:
        with Container(id="title-container"):
            yield Label("Detective Story")
        with Container(id="menu-container"):
            with Vertical():
                yield Button("Solve A case!", id="play")
                yield Button("Settings", id="settings")
                yield Button("Exit", id="exit")

    def on_key(self, event: events.Key) -> None:
        if event.key == "down":
            self.screen.focus_next()
            event.prevent_default()
        elif event.key == "up":
            self.screen.focus_previous()
            event.prevent_default()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "play":
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                GamesScreen()
            )
        elif event.button.id == "settings":
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                SettingsDialog()
            )
        elif event.button.id == "exit":
            self.app.exit(0)  # pyright: ignore[reportUnknownMemberType]
