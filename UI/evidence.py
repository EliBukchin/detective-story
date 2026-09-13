import math
from typing import Tuple

from textual import events
from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, ItemGrid, VerticalScroll
from textual.widgets import Button, Static

from UI.item_inspection import ItemInspectionScreen
from game.game import Game
from game.types import GameEffect, GameEffectType, Interactable
from UI.base import AppBase


class EvidenceRoomScreen(Screen[int]):
    CSS = """
    #top-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
        height: 3;
    }
    #header-area { height: 3; content-align: center middle; }
    #clock { height: 3; content-align: center middle;  border: round lightblue; }

    #evidence_items {
        grid-size: 4;
        grid-columns: 1fr 1fr 1fr 1fr;
        grid-rows: 1fr;
    }

    #evidence_items > Button {
        width: 100%;
        margin: 1;
    }

    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(
        self,
        game: Game,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ):
        super().__init__(name, id, classes)

        if not isinstance(
            self.app, AppBase  # pyright: ignore[reportUnknownMemberType]
        ):
            raise Exception("not AppBase")
        self.game = game
        self.audio = self.app.audio
        self.cur_focus: Tuple[int, int] = (0, 0)
        self.max_y = math.floor(len(self.game.items) / 4)

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Static("Evidence Locker", id="header-area")
            yield Static(self.game.game_time.strftime("%a, %b %d ,%H:%M"), id="clock")
        with VerticalScroll():
            with ItemGrid(id="evidence_items"):
                for i in self.game.items:
                    yield Button(self.game.items[i].name, id=i)

    def on_key(self, event: events.Key) -> None:
        x = self.cur_focus[0]
        y = self.cur_focus[1]

        if event.key == "right":
            x = min(x + 1, 3)
        elif event.key == "left":
            x = max(0, x - 1)
        elif event.key == "down":
            y = min(self.max_y - 1, y + 1)
        elif event.key == "up":
            y = max(0, y - 1)

        focus_id = None
        if y != -1:
            index = y * 4 + x
            index = max(min(index, len(self.game.items.keys()) - 1), 0)
            focus_id = list(self.game.items.keys())[index]

        to_focus = self.query_one(f"#{focus_id}", Button)
        to_focus.focus()
        event.prevent_default()
        self.cur_focus = (x, y)

    def on_mount(self) -> None:
        self.game.subscribe_to_events(self.event_handler)
        item = self.query_one(f"#{list(self.game.items.keys())[0]}", Button)
        if item:
            item.focus()

    def on_unmount(self) -> None:
        self.game.unsubscribe_from_events(self.event_handler)

    def action_back(self) -> None:
        self.app.pop_screen()  # pyright: ignore[reportUnknownMemberType]

    def on_button_pressed(self, event: Button.Pressed) -> None:
        key = event.button.id
        if key in self.game.items:
            self.game.inspect_item(key)
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                ItemInspectionScreen(self.game, key)
            )

    def event_handler(
        self, src: Interactable, target: Interactable, effect: GameEffect
    ) -> None:
        if effect.effect_type == GameEffectType.TIME:
            clock = self.query_one_optional("#clock", Static)
            if clock:
                clock.update(effect.content)
