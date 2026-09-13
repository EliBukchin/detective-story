from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Input, Static

from UI.base import AppBase
from game.game import Game
from game.types import GameEffect, GameEffectType, Interactable


class ItemInspectionScreen(Screen[int]):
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

    def __init__(self, game: Game, item_id: str):
        super().__init__()

        if not isinstance(
            self.app, AppBase  # pyright: ignore[reportUnknownMemberType]
        ):
            raise Exception("not AppBase")

        self.game = game
        self.item_id = item_id
        self.audio = self.app.audio

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Static(self.game.items[self.item_id].name, id="header-area")
            yield Static("22:00", id="clock")
        with VerticalScroll(id="info-holder"):
            yield Static(id="chat", content=self._render_chat(), expand=True)
        yield Input(placeholder="Type message...", id="input-area")

    def on_mount(self) -> None:
        self.game.subscribe_to_events(self.event_handler)
        self.query_one("#input-area").focus()

    def on_unmount(self) -> None:
        self.game.unsubscribe_from_events(self.event_handler)

    def action_back(self) -> None:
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
        content = chat.content.__str__()
        q = f"[bold red]You:[/bold red] {question}"
        if len(content) > 0:
            q = "\n" + q
        chat.update(content + q)

        prefix = f"\n[bold red]  ::[/bold red] "
        async for part in self.game.interact(question):
            chat.update(chat.content.__str__() + prefix + part)
            chat.scroll_end()
            prefix = ""
            self.audio["type"].play()

        inp.disabled = False
        inp.focus()

    def event_handler(
        self, src: Interactable, target: Interactable, effect: GameEffect
    ) -> None:
        if effect.effect_type == GameEffectType.TIME:
            clock = self.query_one("#clock", Static)
            clock.update(effect.content)

    def _render_chat(self) -> str:
        result = ""
        for msg in self.game.items[self.item_id].chat_history:
            result += f"\n[bold red]{msg[0]}:[/bold red] {msg[1]}"
        return result[1:]
