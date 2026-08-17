from textual.screen import ModalScreen
from textual.app import ComposeResult
from textual.containers import Container, Vertical, Grid
from textual.widgets import Button, Label

class QuitScreen(ModalScreen[bool]):
    CSS = """QuitScreen {
                align: center middle;
            }

            #dialog {
                grid-size: 2;
                grid-gutter: 1 2;
                grid-rows: 1fr 3;
                padding: 0 1;
                width: 60;
                height: 11;
                border: thick $background 80%;
                background: $surface;
            }

            #question {
                column-span: 2;
                height: 1fr;
                width: 1fr;
                content-align: center middle;
            }

            Button {
                width: 100%;
            }
    """


    def compose(self) -> ComposeResult:
        yield Grid(
            Label("Are you sure you want to quit?", id="question"),
            Button("Quit", variant="error", id="quit"),
            Button("Cancel", variant="primary", id="cancel"),
            id="dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "quit":
            self.dismiss(True)
        else:
            self.dismiss(False)

class PauseScreen(ModalScreen[bool]):
    CSS = """
        PauseScreen {
            layout: vertical; 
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

    BINDINGS = [("escape", "pause", "Quit Application")]

    def compose(self) -> ComposeResult:
            with Container(id="menu-container"):
                with Vertical():
                    yield Button("Resume", id="resume")
                    yield Button("Maun menu", id="main_menu")

    
    def on_button_pressed(self, event : Button.Pressed) -> None:
        if event.button.id == "resume":
            self.dismiss(False)
        else:
            self.dismiss(True)

    def action_pause(self) -> None:
        self.dismiss(False)

    def on_mount(self) -> None:
            self.query_one("#resume").focus()