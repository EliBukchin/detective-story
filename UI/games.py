import os

from textual import events
from textual.screen import Screen
from textual.app import ComposeResult
from textual.containers import ItemGrid, Vertical, VerticalScroll
from textual.widgets import Button

from UI.dialogs import ErrorDialog
from UI.new_game import NewGame
from UI.station import StationScreen
from game.game import Game, GameDataBlock, SavedGame, SavedGamesBlock
from UI.base import AppBase

NUM_SLOTS = 4


class GamesScreen(Screen[int]):
    CSS = """
    #slots {
        grid-size: 4;
        grid-columns: 1fr 1fr 1fr 1fr;
        grid-rows: 1fr;
    }

    .slot {
        width: 100%;
        height: 90%;
        margin: 1;
    }

    .erase {
        min-width: 1;
        padding:1;
    }

    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(self):
        super().__init__()

        if not isinstance(
            self.app, AppBase  # pyright: ignore[reportUnknownMemberType]
        ):
            raise Exception("not AppBase")
        self.settings = self.app.settings
        self.games = SavedGamesBlock(slots=[])
        self.mixer = self.app.mixer

        self.save_file_dir = self.app.game_dir + "/saves/"
        os.makedirs(self.save_file_dir, exist_ok=True)

        self.save_slot_file = self.app.game_dir + "/games.json"
        if not os.path.exists(self.save_slot_file):
            with open(self.save_slot_file, "w", encoding="utf-8") as f:
                f.write(SavedGamesBlock(slots=[None] * NUM_SLOTS).model_dump_json())
        self._refresh_games()

    def _refresh_games(self):
        with open(self.save_slot_file, encoding="utf-8") as f:
            data = f.read()
            try:
                self.games = SavedGamesBlock.model_validate_json(data)
            except:
                print(f"Corrupted savegame file: {self.save_slot_file}")

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with ItemGrid(id="slots"):
                for slot_id, slot in enumerate(self.games.slots):
                    name = "Empty"
                    if slot:
                        name = slot.name
                        with open(slot.file_name, encoding="utf-8") as f:
                            try:
                                game = GameDataBlock.model_validate_json(f.read())
                                name = game.name + "\n" + game.game_time
                            except:
                                name = "Corrupt!"
                    if slot_id < NUM_SLOTS:
                        with Vertical():
                            with Button(name, id=f"slot_{slot_id}", classes="slot"):
                                if slot:
                                    yield Button(
                                        "🗑️",
                                        id=f"delete_{slot_id}",
                                        variant="error",
                                        compact=True,
                                        classes="erase",
                                    )

    def on_mount(self) -> None:
        item = self.query_one(".slot", Button)
        if item:
            item.focus()

    def on_key(self, event: events.Key) -> None:
        if event.key == "right":
            self.screen.focus_next()
            while (
                not self.focused
                or not self.focused.id
                or not self.focused.id.startswith("slot_")
            ):
                self.screen.focus_next()
            event.prevent_default()
        elif event.key == "left":
            self.screen.focus_previous()
            while (
                not self.focused
                or not self.focused.id
                or not self.focused.id.startswith("slot_")
            ):
                self.screen.focus_previous()
            event.prevent_default()

    def action_back(self) -> None:
        self.dismiss(0)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id:
            the_type = event.button.id.split("_")[0].strip()
            slot_id = int(event.button.id.split("_")[-1])
            slot = self.games.slots[slot_id]
            game: Game | None = None

            def on_post_game(val: int | None):
                self._refresh_games()
                self.refresh(recompose=True)

            if slot is None:
                # new Game
                slot = SavedGame(
                    name=f"Slot #{slot_id}",
                    file_name=f"{self.save_file_dir}/slot_{slot_id}.json",
                )

                def on_new_game(new_game: Game | None) -> None:
                    if new_game:
                        self.games.slots[slot_id] = slot
                        with open(self.save_slot_file, "w", encoding="utf-8") as f:
                            f.write(self.games.model_dump_json())

                        self.app.push_screen(StationScreen(new_game), callback=on_post_game)  # type: ignore

                self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                    NewGame(slot=slot), callback=on_new_game
                )

            else:
                if the_type == "delete":
                    if slot and slot.file_name:
                        os.remove(slot.file_name)
                    self.games.slots[slot_id] = None
                    with open(self.save_slot_file, "w", encoding="utf-8") as f:
                        f.write(self.games.model_dump_json())
                else:
                    game = Game(slot, self.settings)
                    err = game.load_game(self.mixer.tts)
                    if err:
                        self.app.push_screen(ErrorDialog("Failed to load savegame", err))  # type: ignore
                        return

            if game:
                self.app.push_screen(StationScreen(game), callback=on_post_game)  # type: ignore
