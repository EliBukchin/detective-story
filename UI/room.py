from typing import Optional

from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Input, Static

from UI.base import AppBase
from game.game import Game
from game.game_types import GameEffect, GameEffectType, Interactable
from game.mixer import AudioLane


class InterrogationRoomScreen(Screen[int]):
    CSS = """
    #top-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
        height: 3;
    }
    #header-area { height: 3; content-align: center middle; }
    #clock { height: 3; content-align: center middle;  border: round lightblue; }

    #chat {
        border: tall $primary;
        background: $surface;
        padding: 0 1;
    }
    """

    BINDINGS = [("escape", "back", "Back")]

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
            tag = f"[bold]{self.game.people[self.char_key].name}[/bold], {self.game.people[self.char_key].description}"
            yield Static(tag, id="header-area")
            yield Static("22:00", id="clock")
        with VerticalScroll(id="info-holder"):
            yield Static(id="chat", content=self._render_chat(), expand=True)
        yield Input(placeholder="Type message...", id="input-area")

    def on_mount(self) -> None:
        self.game.subscribe_to_events(self.event_handler)
        self.query_one("#input-area").focus()

    def action_back(self) -> None:
        if self.speaking:
            self.speaking.destroy()
        self.game.unsubscribe_from_events(self.event_handler)
        self.app.pop_screen()  # pyright: ignore[reportUnknownMemberType]

    async def on_input_submitted(self, event: Input.Submitted):
        if event.value.strip():
            question = event.value
            event.input.value = ""
            self.run_worker(self.task_interact(question), exclusive=True)

    async def task_interact(self, question: str):
        inp = self.query_one("#input-area", Input)
        inp.disabled = True

        chat = self.query_one("#chat", Static)
        response = ""
        async for part in self.game.interact(question):
            response += part
            if part == "<<<START>>>":
                response = ""
                continue
            chat.update(chat.content.__str__() + part)
            chat.scroll_end()
            self.mixer.play("type")

        if self.speaking:
            self.speaking.destroy()
        self.speaking = self.mixer.speak(
            response, self.game.people[self.char_key].speaker_id
        )

        inp.disabled = False
        inp.focus()

    def event_handler(
        self, src: Interactable, target: Interactable, effect: GameEffect
    ) -> None:
        if effect.effect_type == GameEffectType.TIME:
            clock = self.query_one("#clock", Static)
            clock.update(effect.content)
        elif effect.effect_type == GameEffectType.NEW_INFO:
            if effect.entry and target.key == self.char_key:
                chat = self.query_one("#chat", Static)
                if chat:
                    chat.update(self._render_chat())

    def _render_chat(self) -> str:
        result = ""
        for msg in self.game.people[self.char_key].chat_history:
            result += f"\n[{msg[1]}]{msg[0]}[/{msg[1]}] {msg[2]}"
        return result[1:]
