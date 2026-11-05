from textual import events
from textual.screen import ModalScreen
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, Grid
from textual.widgets import Button, Label, Input, Static, TextArea

from game.game import Settings
from UI.base import AppBase


class SettingsDialog(ModalScreen[bool]):
    CSS = """SettingsDialog {
                align: center middle;
            }

            #dialog {
                grid-size: 2;
                grid-gutter: 1 2;
                grid-rows: 1fr 3;
                padding: 0 1;
                width: 40;
                height: 11;
                border: thick $background 80%;
                background: $surface;
            }

            #label {
                height: 1fr;
                width: 1fr;
                content-align: center middle;
            }

            Input {
                width: 100%;
            }

            Button {
                column-span: 2;
            }
    """

    BINDINGS = [("escape", "back", "Back")]

    def compose(self) -> ComposeResult:
        if isinstance(self.app, AppBase):  # type: ignore
            with Grid(id="dialog"):
                yield Label("Model:", id="label")
                yield Input(self.app.settings.model, id="model_name")
                yield Button("Apply")

    def on_key(self, event: events.Key) -> None:
        if event.key == "down":
            self.screen.focus_next()
            event.prevent_default()
        elif event.key == "up":
            self.screen.focus_previous()
            event.prevent_default()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if isinstance(self.app, AppBase):  # type: ignore
            model = self.app.query_one(  # pyright: ignore[reportUnknownMemberType]
                "#model_name", Input
            )
            if model:
                self.app.settings.model = model.value
            with open(self.app.settings_file, "w", encoding="utf-8") as f:
                f.write(Settings.model_dump_json(self.app.settings))
            self.dismiss(True)
        self.dismiss(False)

    def action_back(self) -> None:
        self.dismiss(False)


class PauseDialog(ModalScreen[bool]):
    CSS = """
        PauseDialog {
            layout: vertical; 
            align: center middle;             
        }

        #menu-container {
            height: auto;
            width: 100%;
            align: center middle; 
        }

        #menu-container > Vertical {
            width: 50%; 
            height: auto;
        }

        Button {
            margin-bottom: 1;
            width: 50%; 
        }

        #the_message {
            width: 100%;
            margin-bottom: 1;
        }
    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(
        self,
        message: str | None,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        self.message = message
        super().__init__(name, id, classes)

    def compose(self) -> ComposeResult:
        with Container(id="menu-container"):
            with Vertical():
                if self.message:
                    yield Static(self.message, id="the_message")
            yield Button("Resume", id="resume")
            yield Button("Maun menu", id="main_menu")

    def on_key(self, event: events.Key) -> None:
        if event.key == "down":
            self.screen.focus_next()
            event.prevent_default()
        elif event.key == "up":
            self.screen.focus_previous()
            event.prevent_default()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "resume":
            self.dismiss(False)
        else:
            self.dismiss(True)

    def action_back(self) -> None:
        self.dismiss(False)

    def on_mount(self) -> None:
        self.query_one("#resume").focus()


class ErrorDialog(ModalScreen[None]):
    CSS = """
        ErrorDialog {
            align: center middle;
            background: rgba(0, 0, 0, 0.5);
        }

        #dialog {
            grid-size: 1;
            grid-rows: 2fr 1fr;
            padding: 1 2;
            background: $surface;
            border: thick $error;
            width: 50;
            height: 15;
        }

        #title {
            content-align: center middle;
            text-align: center;
            width: 100%;
        }

        #details {
            content-align: center middle;
            text-align: center;
            width: 100%;
            color: grey;
        }

        #close {
            width: 100%;
        }
    """

    def __init__(self, title: str, details: str) -> None:
        super().__init__()
        self.title = title
        self.details = details

    def compose(self) -> ComposeResult:
        yield Grid(
            Label(f"⚠️ Error: {self.title}", id="title"),
            Label(self.details, id="details"),
            Button("OK", variant="error", id="close"),
            id="dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "close":
            self.dismiss()


class AccuseDialog(ModalScreen[str]):
    CSS = """
        AccuseDialog {
            align: center middle;
            background: rgba(0, 0, 0, 0.5);
        }

        #dialog {
            padding: 1 2;
            background: $surface;
            border: thick $error;
            width: 50;
            height: 15;
        }

        #title {
            content-align: center middle;
            text-align: center;
            width: 100%;
        }

        #accusation {
            width: 100%;
            height:1fr;
        }

        #buttons {
            height: auto;
            margin-top: 1;
            align-horizontal: right; /* Keeps buttons cleanly aligned */
        }
    """

    BINDINGS = [("escape", "back", "Back")]

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(f"I know who did it!", id="title")
            yield TextArea(placeholder="Explain yourself", id="accusation")
            with Horizontal(id="buttons"):
                yield Button("Back", id="back")
                yield Button("Accuse", variant="error", id="accuse")

    def on_key(self, event: events.Key) -> None:
        if event.key == "right":
            self.screen.focus_next()
            event.prevent_default()
        elif event.key == "left":
            self.screen.focus_previous()
            event.prevent_default()

    def on_mount(self):
        self.query_one("#accusation").focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "accuse":
            inp = self.query_one("#accusation", TextArea)
            self.dismiss(inp.text)
        self.dismiss(None)

    def action_back(self) -> None:
        self.dismiss(None)


class EndgameDialog(ModalScreen[bool]):
    CSS = """
        EndgameDialog {
            layout: vertical; 
            align: center middle;             
        }

        #menu-container {
            height: auto;
            width: 100%;
            align: center middle; 
            border: red;
        }

        #menu-container > Vertical {
            width: 50%; 
            height: auto;
        }

        Button {
            margin-bottom: 1;
            width: 50%; 
        }

        #the_message {
            width: 100%;
            margin-bottom: 1;
        }
    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(
        self,
        message: str | None,
        success: bool,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        self.message = message
        self.success = success
        super().__init__(name, id, classes)

    def compose(self) -> ComposeResult:
        classes: str | None = None
        if self.success:
            classes = "sucsess"
        with Container(id="menu-container", classes=classes):
            with Vertical():
                if self.message:
                    yield Static(self.message, id="the_message")
            yield Button("To Maun menu", id="main_menu")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(False)

    def action_back(self) -> None:
        self.dismiss(False)

    def on_mount(self) -> None:
        self.query_one("#main_menu").focus()
        if self.success:
            self.query_one("#menu-container", Container).styles.border = (
                "solid",
                "green",
            )


class NotesDialog(ModalScreen[str]):
    CSS = """
        NotesDialog {
            layout: vertical; 
            align: center middle;             
        }

        #menu-container {
            width: 100%;
            align: center middle; 
        }

        #menu-container > Vertical {
            width: 50%; 
            height: 0.5fr;
        }

        Button {
            margin-bottom: 1;
            width: 50%; 
        }

        #the_notes {
            width: 100%;
            margin-bottom: 1;
        }
    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(
        self,
        notes: str,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        self.notes = notes
        super().__init__(name, id, classes)

    def compose(self) -> ComposeResult:
        with Container(id="menu-container"):
            with Vertical():
                yield TextArea(self.notes, id="the_notes")
            yield Button("Resume", id="resume")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(self.query_one("#the_notes", TextArea).text)

    def action_back(self) -> None:
        self.dismiss(self.query_one("#the_notes", TextArea).text)

    def on_mount(self) -> None:
        self.query_one("#the_notes").focus()
