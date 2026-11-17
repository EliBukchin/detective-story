import math
from typing import Tuple

from textual import events
from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, ItemGrid, VerticalScroll
from textual.widgets import Button, Static

from UI.dialogs import NotesDialog
from UI.item_inspection import ItemInspectionScreen
from game.game import Game
from game.game_types import GameEvent, GameEffectType
from UI.base import AppBase


class EvidenceRoomScreen(Screen[int]):
    CSS = """
    #top-container {
        layout: grid;
        grid-size: 3 1;
        grid-columns: 1fr 2fr 1fr;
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

    .highlighted {
        color: $primary;
    }

    """

    BINDINGS = [("escape", "back", "Back"), ("ctrl+n", "notes", "Notepad")]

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
        self.cur_focus: Tuple[int, int] = (0, 0)
        self.max_y = math.floor(len(self.game.items) / 4)
        self.mixer = self.app.mixer

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Button("Notepad", id="notes", variant="success")
            yield Static("Evidence Locker", id="header-area")
            yield Static(self.game.game_time.strftime("%a, %b %d ,%H:%M"), id="clock")
        with VerticalScroll():
            with ItemGrid(id="evidence_items"):
                for i in self.game.items:
                    classes = None
                    if self.game.items[i].has_unread:
                        classes = "highlighted"
                    yield Button(self.game.items[i].name, id=i, classes=classes)

    def on_key(self, event: events.Key) -> None:
        x = self.cur_focus[0]
        y = self.cur_focus[1]
        # TODO: navigate to notes
        if event.key == "right":
            x = min(x + 1, 3)
        elif event.key == "left":
            x = max(0, x - 1)
        elif event.key == "down":
            y = min(self.max_y, y + 1)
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

    def show_notes(self):
        def notes_done(new_notes: str | None):
            if new_notes:
                self.game.notes = new_notes

        self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
            NotesDialog(self.game.notes), notes_done
        )

    def action_back(self) -> None:
        self.game.unsubscribe_from_events(self.event_handler)
        self.app.pop_screen()  # pyright: ignore[reportUnknownMemberType]

    def action_notes(self) -> None:
        self.show_notes()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        key = event.button.id
        if key == "notes":
            self.show_notes()
        elif key in self.game.items:
            event.button.remove_class("highlighted")
            self.game.inspect_item(key)
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                ItemInspectionScreen(self.game, key)
            )

    def event_handler(self, event: GameEvent) -> None:
        if event.effect_type == GameEffectType.TIME:
            clock = self.query_one_optional("#clock", Static)
            if clock:
                clock.update(event.content)
        elif event.effect_type == GameEffectType.NEW_INFO:
            if event.affected_item in self.game.items:
                if self.game.items[event.affected_item].has_unread:
                    item = self.query_one(f"#{event.affected_item}", Button)
                    if item:
                        item.add_class("highlighted")
                        self.mixer.play("sfx", "new_msg")
