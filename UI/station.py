import math
from typing import Optional, Tuple

from textual import events
from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import Container, ItemGrid, VerticalScroll
from textual.widgets import Button, Static

from UI.dialogs import AccuseDialog, EndgameDialog, NotesDialog, PauseDialog
from UI.evidence import EvidenceRoomScreen
from UI.room import InterrogationRoomScreen
from game.game import Game
from game.game_types import GameEffectType, GameEvent
from UI.base import AppBase
from game.mixer import AudioLane


class StationScreen(Screen[int]):
    CSS = """
    #top-container {
        layout: grid;
        grid-size: 4 1;
        grid-columns: 1fr 2fr 3fr 2fr;
        height: 3;
        content-align: center middle;
        align: center middle;
    }
    #header-area { height: 3; content-align: center middle; }
    #clock { height: 3; content-align: center middle;  border: round lightblue; }

    #rooms {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 15fr 1fr;
        content-align: center middle;
        align: center middle;
    }

    #interrogation_rooms {
        grid-size: 4;
        grid-columns: 1fr 1fr 1fr 1fr;
        grid-rows: 1fr;
    }

    .highlighted {
        color: $primary;
    }

    #interrogation_rooms > Button {
        width: 100%;
        margin: 1;
    }

    #evidence_room {
        height: 100%;
        align: center middle;
        margin: 1;
    }

    """

    BINDINGS = [("escape", "pause", "Pause game"), ("ctrl+n", "notes", "Notepad")]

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
        self.mixer = self.app.mixer
        self.paused = False
        self.cur_focus: Tuple[int, int] = (0, 0)
        self.max_y = math.floor(len(self.game.people) / 4)
        self.speaking: Optional[AudioLane] = None

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Button("Notepad", id="notes", variant="success")
            yield Button("I know who did it!", id="accuse", variant="error")
            yield Static("Interrigation Rooms", id="header-area")
            yield Static(self.game.game_time.strftime("%a, %b %d ,%H:%M"), id="clock")
        with Container(id="rooms"):
            with VerticalScroll():
                with ItemGrid(id="interrogation_rooms"):
                    for ch in self.game.people:
                        classes = "interrogation_room"
                        if self.game.people[ch].has_unread:
                            classes = "interrogation_room,highlighted"
                        yield Button(self.game.people[ch].name, id=ch, classes=classes)
            yield Button("\n".join("Evidence"), id="evidence_room")

    def on_key(self, event: events.Key) -> None:
        x = self.cur_focus[0]
        y = self.cur_focus[1]
        # TODO: navigate to notes
        if event.key == "right":
            x = min(x + 1, 4)
        elif event.key == "left":
            x = max(0, x - 1)
        elif event.key == "down":
            y = min(self.max_y - 1, y + 1)
        elif event.key == "up":
            y = max(-1, y - 1)

        focus_id = "accuse"
        if y != -1:
            if x == 4:
                focus_id = "evidence_room"
            else:
                index = y * 4 + x
                index = max(min(index, len(self.game.people.keys()) - 1), 0)
                focus_id = list(self.game.people.keys())[index]

        to_focus = self.query_one(f"#{focus_id}", Button)
        to_focus.focus()
        event.prevent_default()
        self.cur_focus = (x, y)

    def on_mount(self) -> None:
        self.game.subscribe_to_events(self.event_handler)
        self.update_clock = self.set_interval(0.1, self.update)
        room = self.query_one(f"#{list(self.game.people.keys())[0]}", Button)
        if room:
            room.focus()
        self.action_pause()
        if isinstance(self.app, AppBase):  # pyright: ignore[reportUnknownMemberType]
            self.speaking = self.mixer.speak(
                self.game.introduction, self.app.narrator_voice_id
            )

    def show_notes(self):
        def notes_done(new_notes: str | None):
            if new_notes:
                self.game.notes = new_notes

        self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
            NotesDialog(self.game.notes), notes_done
        )

    def action_pause(self) -> None:
        def pause_callback(quit: Optional[bool]) -> None:
            if self.speaking:
                self.speaking.destroy()
            if quit:
                self.game.unsubscribe_from_events(self.event_handler)
                self.game.save_game()
                self.update_clock.stop()
                self.app.pop_screen()  # pyright: ignore[reportUnknownMemberType]
            else:
                self.paused = False

        self.paused = True
        self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
            PauseDialog(message=self.game.introduction), pause_callback
        )

    def action_notes(self) -> None:
        self.show_notes()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        key = event.button.id
        if key == "accuse":

            def on_accuse(accusation: str | None):
                def judgement_callback(_: bool | None):
                    self.game.unsubscribe_from_events(self.event_handler)
                    self.app.pop_screen()  # pyright: ignore[reportUnknownMemberType]

                if accusation:
                    judgement = self.game.judge_solution(accusation)
                    self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                        EndgameDialog(judgement.reasoning, judgement.is_correct),
                        judgement_callback,
                    )

            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                AccuseDialog(), on_accuse
            )
        elif key == "evidence_room":
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                EvidenceRoomScreen(self.game)
            )
        elif key == "notes":
            self.show_notes()

        elif key in self.game.people:
            event.button.remove_class("highlighted")
            self.game.speak_to(key)
            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                InterrogationRoomScreen(self.game, key)
            )

    async def update(self):
        self.game.update(self.paused)

    def event_handler(self, event: GameEvent) -> None:
        if event.effect_type == GameEffectType.TIME:
            clock = self.query_one_optional("#clock", Static)
            if clock:
                clock.update(event.content)
        elif event.effect_type == GameEffectType.NEW_INFO:
            if event.source.key in self.game.people:
                if self.game.people[event.source.key].has_unread:
                    item = self.query_one(f"#{event.source.key}", Button)
                    if item:
                        item.add_class("highlighted")
                        self.mixer.play("sfx", "new_msg")
