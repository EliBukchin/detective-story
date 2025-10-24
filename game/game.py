from dataclasses import field
from typing import Dict, List, Tuple
from game.types import TOPIC_TYPE_MAP, Person, Scratchpad, Statement, Topic

import pyray as pr
import logging
import json

logger = logging.getLogger()


class Player:
    def __init__(
        self, size: pr.Vector2 = pr.Vector2(32, 32), pos: pr.Vector2 = pr.Vector2(0, 0)
    ):
        self.position: pr.Vector2 = pos
        self.size: pr.Vector2 = size
        self.speed: float = 200

    def move(self, input_v: pr.Vector2, dt: float):
        self.position.x += input_v.x * self.speed * dt
        self.position.y += input_v.y * self.speed * dt

    def draw(self):
        pr.draw_rectangle(
            int(self.position.x),
            int(self.position.y - self.size.y),
            int(self.size.x),
            int(self.size.y),
            pr.RED,
        )


class GameState:
    people: Dict[str, Person] = field(default_factory=dict)
    topics: Dict[str, Topic] = field(default_factory=dict)
    dialogs: Dict[Tuple[Person, Person], Statement] = field(default_factory=dict)
    scratchpad: Scratchpad = field(default_factory=Scratchpad)
    player: Player = Player()


class Game:
    def __init__(self):
        self.state = GameState()

    def load_level(self, level_id: str) -> bool:
        try:
            with open(f"data/{level_id}/level.json") as f:
                level_data = json.load(f)

                self.state.player.position.x = level_data["level"]["player_start"][0]
                self.state.player.position.y = level_data["level"]["player_start"][1]

                self.state.topics = {}
                for k, o in level_data["topics"].items():
                    self.state.topics[k] = Topic(
                        o["title"], o["icon"], TOPIC_TYPE_MAP[o["type"]]
                    )

                self.state.people = {}
                for k, o in level_data["characters"].items():
                    if o["topic"] not in self.state.topics:
                        logger.error(
                            f"Unrecognized topic: '{o['topic']}' for Person: '{k}'"
                        )
                        return False
                    self.state.people[k] = Person(o["name"], o["topic"])
            return True
        except Exception as e:
            logger.error(str(e))
            return False

    def update_logic(self, dt: float):
        move = pr.Vector2()
        if pr.is_key_down(pr.KeyboardKey.KEY_W):
            move.y -= 1
        elif pr.is_key_down(pr.KeyboardKey.KEY_S):
            move.y += 1
        if pr.is_key_down(pr.KeyboardKey.KEY_A):
            move.x -= 1
        elif pr.is_key_down(pr.KeyboardKey.KEY_D):
            move.x += 1
        self.state.player.move(pr.vector2_normalize(move), dt)

    def render(self, dt: float):
        self.state.player.draw()
