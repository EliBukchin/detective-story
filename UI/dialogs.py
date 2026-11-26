from typing import List, Optional, Tuple

from textual import events, on, work
from textual.screen import ModalScreen
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, Grid, VerticalScroll
from textual.types import NoSelection
from textual.widgets import Button, Label, Select, Static, TextArea

from UI.widgets import Slider
from game.game import Settings
from UI.base import AppBase
from game.game_types import Progress, SpeakerTone
from game.level import ScenarioModel
from game.level_gen import generate_scenario
from game.mixer import AudioLane, Mixer


class SettingsDialog(ModalScreen[bool]):
    CSS = """SettingsDialog {
                align: center middle;
                content-align: center middle;
                height: auto;
            }

            #dialog {
                grid-size: 2;
                grid-columns: 1fr 5fr;
                padding: 0 1;
                border: thick $background 80%;
                background: $surface;
                content-align: center bottom;      
                height: auto;      
            }

            .subsection {
                column-span: 2;
                content-align: center bottom;
                align: center bottom;
                width:100%;
                border: round $primary;
            }

            .label {
                height: auto;
                content-align: right middle;
                align: right middle;
                width: 100%;
            }

            Slider {
                padding: 0 2 0 2;
            }

            .narrator {
                padding: 0 6 0 4;
            }

            #voice_params {
                border: round black;
                padding: 1 2;
                margin: 1;
            }

            #gutter {
                height: 4;
                width: 100%;
                content-align: center bottom;
                align: center bottom;
            }
    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(
        self,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(name, id, classes)
        self.original = Settings()
        if isinstance(self.app, AppBase):  # type: ignore
            self.original = Settings.model_copy(self.app.settings)
        self.models = Settings.list_models()
        self.audio = Mixer.get_devices()
        self.flat_inputs: List[Tuple[str, int]] = [("No Input", -1)]
        self.flat_outputs: List[Tuple[str, int]] = [("No Output", -1)]
        for host_idx in self.audio:
            for idx in self.audio[host_idx].devices:
                name = f"{self.audio[host_idx].devices[idx].name} [{self.audio[host_idx].name}]"
                if self.audio[host_idx].devices[idx].input_channels > 0:
                    self.flat_inputs.append((name, idx))
                if self.audio[host_idx].devices[idx].output_channels > 0:
                    self.flat_outputs.append((name, idx))

    def compose(self) -> ComposeResult:
        if isinstance(self.app, AppBase):  # type: ignore
            with VerticalScroll():
                with Grid(id="dialog"):
                    yield Label("LLM Model", classes="subsection")
                    yield Label("Variant", classes="label")
                    yield Select(
                        [(m, idx) for idx, m in enumerate(self.models)],
                        id="model_name",
                        value=self.models.index(self.app.settings.preffered_model),
                    )
                    yield Label("Audio", classes="subsection")
                    yield Label("Input", classes="label")
                    yield Select(
                        self.flat_inputs,
                        id="audio_input",
                        value=self.app.settings.audio_input_device,
                    )
                    yield Label("Microphone", classes="label")
                    yield Slider(
                        value=self.app.settings.audio_input_level, id="inp_vol"
                    )
                    yield Label("Output", classes="label")
                    yield Select(
                        self.flat_outputs,
                        id="audio_output",
                        value=self.app.settings.audio_output_device,
                    )
                    yield Label("Music", classes="label")
                    yield Slider(
                        value=self.app.settings.audio_music_output_level, id="mus_vol"
                    )
                    yield Label("Sfx", classes="label")
                    yield Slider(
                        value=self.app.settings.audio_sfx_output_level, id="sfx_vol"
                    )
                    yield Label("Speach", classes="label")
                    yield Slider(
                        value=self.app.settings.audio_speach_output_level,
                        id="speach_vol",
                    )
                    yield Label("Narrator", classes="subsection")
                    yield Button("Listen", id="listen")
                    with Container(id="voice_params"):
                        for field_name, info in SpeakerTone.model_fields.items():
                            yield Label(str(info.description))
                            val = getattr(self.app.settings.narrator_voice, field_name)
                            yield Slider(
                                value=val,
                                id=f"narrator_{field_name}",
                                classes="narrator",
                            )
                        yield Label("")
                        yield Label("")
            with Horizontal(id="gutter"):
                yield Button("Apply", id="apply")
                yield Button("Revert", id="revert")
                yield Button("Cancel", id="cancel")

    def on_key(self, event: events.Key) -> None:
        if event.key == "down":
            self.screen.focus_next()
            event.prevent_default()
        elif event.key == "up":
            self.screen.focus_previous()
            event.prevent_default()

    @on(Select.Changed)
    def select_changed(self, event: Select.Changed) -> None:

        val = event.value
        if val is not NoSelection and isinstance(self.app, AppBase):  # type: ignore
            i_val = int(val)  # pyright: ignore[reportArgumentType]
            id = str(event.select.id)
            if id == "model_name":
                self.app.settings.preffered_model = self.models[i_val]
            elif id == "audio_input":
                self.app.settings.audio_input_device = i_val
                self.app.mixer.reset(self.app.settings)
            elif id == "audio_output":
                self.app.settings.audio_output_device = i_val
                self.app.mixer.reset(self.app.settings)

    @on(Slider.Changed)
    def handle_track_changed(self, event: Slider.Changed) -> None:
        event.stop()
        if isinstance(self.app, AppBase):  # type: ignore
            if isinstance(event.slider.id, str):
                if event.slider.id == "inp_vol":
                    self.app.settings.audio_input_level = event.value
                elif event.slider.id == "mus_vol":
                    self.app.settings.audio_music_output_level = event.value
                elif event.slider.id == "sfx_vol":
                    if self.app.settings.audio_sfx_output_level != event.value:
                        self.app.settings.audio_sfx_output_level = event.value
                        self.app.mixer.play("sfx", "new_msg")
                elif event.slider.id == "speach_vol":
                    if self.app.settings.audio_speach_output_level != event.value:
                        self.app.settings.audio_speach_output_level = event.value
                        self.app.mixer.play("speach", "new_msg")
                elif event.slider.id.startswith("narrator_"):
                    field_name = event.slider.id[len("narrator_") :]
                    setattr(self.app.settings.narrator_voice, field_name, event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "apply":
            if isinstance(self.app, AppBase):  # type: ignore
                self.app.narrator_voice_id = self.app.mixer.tts.find_speaker(
                    self.app.settings.narrator_voice
                )
                with open(self.app.settings_file, "w", encoding="utf-8") as f:
                    f.write(Settings.model_dump_json(self.app.settings))
            self.dismiss(False)
        elif event.button.id == "revert":
            if isinstance(self.app, AppBase):  # type: ignore
                self.app.settings = Settings.model_copy(self.original)
        elif event.button.id == "cancel":
            if isinstance(self.app, AppBase):  # type: ignore
                self.app.settings = Settings.model_copy(self.original)
            self.dismiss(False)
        elif event.button.id == "listen":
            if isinstance(self.app, AppBase):  # type: ignore
                speaker = self.app.mixer.tts.find_speaker(
                    self.app.settings.narrator_voice
                )
                self.app.mixer.speak(
                    "This is a detective game. How do I sound?", speaker
                )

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
        self.speaking: Optional[AudioLane] = None
        super().__init__(name, id, classes)

    def compose(self) -> ComposeResult:
        with Container(id="menu-container"):
            with Vertical():
                if self.message:
                    yield Static(self.message, id="the_message")
            yield Button("Resume", id="resume")
            yield Button("Settings", id="settings")
            yield Button("Maun menu", id="main_menu")

    def on_key(self, event: events.Key) -> None:
        if event.key == "down":
            self.screen.focus_next()
            event.prevent_default()
        elif event.key == "up":
            self.screen.focus_previous()
            event.prevent_default()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if self.speaking:
            self.speaking.destroy()
            self.speaking = None
        if event.button.id == "resume":
            self.dismiss(False)
        elif event.button.id == "settings":
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                SettingsDialog()
            )
        else:
            self.dismiss(True)

    def action_back(self) -> None:
        if self.speaking:
            self.speaking.destroy()
            self.speaking = None
        self.dismiss(False)

    def on_mount(self) -> None:
        self.query_one("#resume").focus()
        if isinstance(self.app, AppBase):  # pyright: ignore[reportUnknownMemberType]
            if self.message:
                self.speaking = self.app.mixer.speak(
                    self.message, self.app.narrator_voice_id
                )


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


class GenerateDialog(ModalScreen[ScenarioModel]):
    CSS = """
        GenerateDialog {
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

        #theme {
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
            yield Label(f"Generate case", id="title")
            yield TextArea(placeholder="Describe tha case", id="theme")
            yield Label(f"...", id="progress", markup=False)
            with Horizontal(id="buttons"):
                yield Button("Back", id="back")
                yield Button("Generate", variant="error", id="generate")

    def on_mount(self):
        self.query_one("#theme").focus()

    @work(exclusive=True)
    async def generation_task(self, theme: str, model: str):
        progress = self.query_one("#progress", Label)

        def on_progress(message: str):
            progress.update(message)

        result = await generate_scenario(
            Progress(lambda x: on_progress(x)),
            theme,
            model,
        )
        self.dismiss(result)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "generate":
            theme = self.query_one("#theme", TextArea).text
            if isinstance(
                self.app, AppBase  # pyright: ignore[reportUnknownMemberType]
            ):
                self.generation_task(theme, self.app.settings.preffered_model)
                event.button.disabled = True

    def action_back(self) -> None:
        self.dismiss(None)
