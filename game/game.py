from dataclasses import dataclass, field
from typing import Dict, List, Tuple
from game.types import TOPIC_TYPE_MAP, Person, Scratchpad, Statement, Topic

import pyray as pr
import logging
import json

logger = logging.getLogger()


class Actor:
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


@dataclass
class GameState:
    people: Dict[str, Person] = field(default_factory=dict)
    topics: Dict[str, Topic] = field(default_factory=dict)
    dialogs: Dict[Tuple[Person, Person], Statement] = field(default_factory=dict)
    scratchpad: Scratchpad = field(default_factory=Scratchpad)
    player: Actor = Actor()
    actors: Dict[str, Actor] = field(default_factory=dict)


class Game:
    def __init__(self):
        self.state = GameState()

    def load_level(self, level_id: str) -> bool:
        with open(f"data/{level_id}/level.json") as f:
            level_data = json.load(f)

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

            self.state.player.position.x = level_data["level"]["player"][
                "starting_location"
            ][0]
            self.state.player.position.y = level_data["level"]["player"][
                "starting_location"
            ][1]

            for a in level_data["level"]["actors"]:
                self.state.actors[a] = Actor(
                    pos=pr.Vector2(
                        level_data["level"]["actors"][a]["starting_location"][0],
                        level_data["level"]["actors"][a]["starting_location"][1],
                    )
                )
        return True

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
        for a in self.state.actors.values():
            a.draw()
