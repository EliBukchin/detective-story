import math
from typing import Dict, Tuple

from textual import events
from textual.app import ComposeResult
from textual.containers import ItemGrid, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button

from UI.base import AppBase
from UI.dialogs import GenerateDialog
from game.game import Game, SavedGame

import os
import re

from game.level import ScenarioModel


def to_snake_case(text: str) -> str:
    # Insert underscore between lowercase/digit and uppercase letters
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    # Handle acronym boundaries (e.g., "HTTPRequest" -> "HTTP_Request")
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", text)
    # Replace non-alphanumeric characters (spaces, hyphens, etc.) with underscores
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text)
    # Strip leading/trailing underscores and convert to lowercase
    return text.strip("_").lower()


class NewGame(Screen[Game]):
    CSS = """
    #levels {
        grid-size: 4;
        grid-columns: 1fr 1fr 1fr 1fr;
        grid-rows: 1fr;
        height: auto;
    }

    .generate {
        color: $primary;
    }

    Button {
        width: 100%;
        padding: 3;
        margin: 1;
    }
    """

    BINDINGS = [("escape", "back", "Back")]

    def __init__(
        self,
        slot: SavedGame,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(name, id, classes)

        if not isinstance(
            self.app, AppBase  # pyright: ignore[reportUnknownMemberType]
        ):
            raise Exception("not AppBase")
        self.slot = slot
        self.settings = self.app.settings
        self.mixer = self.app.mixer
        self.cur_focus: Tuple[int, int] = (0, 0)
        self._refresh_levels()

    def _refresh_levels(self):
        self.all_levels: Dict[str, str] = {}
        for level_fname in os.listdir("data/levels"):
            key = level_fname[:-5]
            with open("data/levels/" + level_fname) as f:
                data = f.read()
                try:
                    level_data = ScenarioModel.model_validate_json(data, by_name=True)
                    self.all_levels[key] = level_data.general.title
                except:
                    pass
        self.max_y = math.floor((len(self.all_levels) + 1) / 4)

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with ItemGrid(id="levels"):
                for l in self.all_levels:
                    yield Button(self.all_levels[l], id=l)
                yield Button("Generate", id="generate", classes="generate")

    def on_key(self, event: events.Key) -> None:
        x = self.cur_focus[0]
        y = self.cur_focus[1]

        if event.key == "right":
            x = min(x + 1, 4)
        elif event.key == "left":
            x = max(0, x - 1)
        elif event.key == "down":
            y = min(self.max_y - 1, y + 1)
        elif event.key == "up":
            y = max(0, y - 1)

        index = y * 4 + x
        num_levels = len(self.all_levels.keys())
        index = max(min(index, num_levels), 0)
        if index == num_levels:
            focus_id = "generate"
        else:
            focus_id = list(self.all_levels.keys())[index]

        to_focus = self.query_one(f"#{focus_id}", Button)
        to_focus.focus()
        event.prevent_default()
        self.cur_focus = (x, y)

    def on_mount(self) -> None:
        if len(self.all_levels.keys()) > 0:
            level = self.query_one(f"#{list(self.all_levels.keys())[0]}", Button)
        else:
            level = self.query_one(f"#generate", Button)
        if level:
            level.focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        level_id = event.button.id
        if level_id in self.all_levels:
            game = Game(self.slot, self.settings)
            err = game.new_game(level_id, self.mixer.tts)
            if err:
                self.app.push_screen(ErrorDialog("Failed to load scenario", err))  # type: ignore
                return
            self.dismiss(game)
        elif level_id == "generate":

            def on_generated(scenario: ScenarioModel | None):
                if scenario:
                    level_id = to_snake_case(scenario.general.title)
                    with open(
                        f"data/levels/{level_id}.json", "w", encoding="utf-8"
                    ) as f:
                        f.write(scenario.model_dump_json())
                    self.all_levels[level_id] = scenario.general.title
                    self._refresh_levels()
                    self.refresh(recompose=True)

            self.app.push_screen(  # pyright: ignore[reportUnknownMemberType]
                GenerateDialog(), callback=on_generated
            )

    def action_back(self) -> None:
        self.dismiss(None)
