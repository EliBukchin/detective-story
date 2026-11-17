from typing import Optional

from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, Vertical, VerticalScroll
from textual.widgets import Button, Input, Static

from UI.base import AppBase
from UI.dialogs import NotesDialog
from game.game import Game
from game.game_types import GameEffectType, GameEvent
from game.mixer import AudioLane


class InterrogationRoomScreen(Screen[int]):
    CSS = """
    #InterrogationRoomScreen {
        layout: grid;
        grid-size: 1 3;
        grid-rows: 1fr 6fr 1fr;
    }
    #top-container {
        layout: grid;
        grid-size: 3 1;
        grid-columns: 1fr 2fr 1fr;
    }
    #header-area { height: 3; content-align: center middle; }
    #clock { height: 3; content-align: center middle;  border: round lightblue; }

    #middle-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
        height: 75%;
    }

    #input-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 19fr 1fr;
        content-align: center bottom;
        height: 3;
    }

    #chat {
        border: tall $primary;
        background: $surface;
        padding: 0 1;
    }
    #summary-title {
        width: 100%;
        text-align: center;
        background: $panel;
        border: tall $primary;
    }
    #summary {
        border: tall $primary;
        background: $surface;
        padding: 0 1;
        height: 100%;
    }
    """

    BINDINGS = [
        ("escape", "back", "Back"),
        ("ctrl+n", "notes", "Notepad"),
        ("ctrl+space", "record", "Record"),
    ]

    def __init__(self, game: Game, char_key: str):
        super().__init__()

        if not isinstance(
            self.app, AppBase  # pyright: ignore[reportUnknownMemberType]
        ):
            raise Exception("not AppBase")

        self.game = game
        self.char_key = char_key
        self.mixer = self.app.mixer
        self.speaking: Optional[AudioLane] = None

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            tag = f"[bold]{self.game.people[self.char_key].name}[/bold], {self.game.people[self.char_key].label}"
            yield Button("Notepad", id="notes", variant="success")
            yield Static(tag, id="header-area")
            yield Static("22:00", id="clock")
        with Container(id="middle-container"):
            with VerticalScroll(id="chat-holder"):
                yield Static(id="chat", content=self._render_chat(), expand=True)
            with Vertical():
                yield Static(content="Summary", id="summary-title")
                with VerticalScroll(
                    id="summary-holder",
                ):
                    yield Static(id="summary", content="", expand=True)
        with Container(id="input-container"):
            yield Input(placeholder="Type message...", id="input-area")
            yield Button("🎙️", id="record")

    def on_mount(self) -> None:
        self.game.subscribe_to_events(self.event_handler)
        self.query_one("#input-area").focus()

    def show_notes(self):
        def notes_done(new_notes: str | None):
            if new_notes:
                self.game.notes = new_notes

        self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
            NotesDialog(self.game.notes), notes_done
        )

    def toggle_record(self) -> None:
        record_button = self.query_one("#record", Button)
        if self.mixer.is_recording():
            audio = self.mixer.stop_recording()
            if isinstance(audio, bytes):
                self.run_worker(self.task_interact(audio), exclusive=True)
                record_button.variant = "default"
        else:
            if self.mixer.start_recording():
                record_button.variant = "error"

    def action_back(self) -> None:
        if self.speaking:
            self.speaking.destroy()
        self.game.unsubscribe_from_events(self.event_handler)
        self.app.pop_screen()  # pyright: ignore[reportUnknownMemberType]

    def action_notes(self) -> None:
        self.show_notes()

    def action_record(self) -> None:
        self.toggle_record()

    async def on_input_submitted(self, event: Input.Submitted):
        if event.value.strip():
            question = event.value
            event.input.value = ""
            self.run_worker(self.task_interact(question), exclusive=True)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        key = event.button.id
        if key == "notes":
            self.show_notes()
        elif key == "record":
            self.toggle_record()

    async def task_interact(self, question: str | bytes):
        inp = self.query_one("#input-area", Input)
        inp.disabled = True

        chat = self.query_one("#chat", Static)
        response = ""
        async for part in self.game.interact(question):
            response += part
            if part == "<<<START>>>":
                response = ""
                continue
            new_content = self.game.sanitize(chat.content.__str__() + part)
            chat.update(new_content)
            chat.scroll_end()
            self.mixer.play("sfx","type")

        if self.speaking:
            self.speaking.destroy()
        self.speaking = self.mixer.speak(
            self.game.sanitize(response), self.game.people[self.char_key].speaker_id
        )

        summary = self.query_one("#summary", Static)
        if summary:
            summary.update(self.game.sanitize(await self.game.interaction_summary()))

        inp.disabled = False
        inp.focus()

    def event_handler(self, event: GameEvent) -> None:
        if event.effect_type == GameEffectType.TIME:
            clock = self.query_one("#clock", Static)
            clock.update(event.content)
        elif event.effect_type == GameEffectType.NEW_INFO:
            if event.entry and event.source.key == self.char_key:
                chat = self.query_one("#chat", Static)
                if chat:
                    chat.update(self._render_chat())

    def _render_chat(self) -> str:
        result = ""
        for msg in self.game.people[self.char_key].chat_history:
            result += f"[{msg[1]}]{msg[0]}[/{msg[1]}] {msg[2]}\n"
        return result
