from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
from game.LPC import AnimatedSprite
from game.types import (
    TOPIC_TYPE_MAP,
    Character,
    CharacterDirection,
    CharacterLocomotion,
    Scratchpad,
    Statement,
    Topic,
)

import pyray as pr
import logging
import json

logger = logging.getLogger()


class Actor:
    def __init__(
        self,
        sprite_fname: str,
        size: pr.Vector2 = pr.Vector2(32, 32),
        pos: pr.Vector2 = pr.Vector2(0, 0),
    ):
        self.position: pr.Vector2 = pos
        self.size: pr.Vector2 = size
        self.speed: float = 50
        self.sprite = AnimatedSprite(sprite_fname)
        self.direction = CharacterDirection.DOWN
        self.locomotion = CharacterLocomotion.IDLE

    def move(self, input_v: pr.Vector2, dt: float):
        self.position.x += input_v.x * self.speed * dt
        self.position.y += input_v.y * self.speed * dt
        new_dir = self.direction
        moving = False
        if input_v.x < 0:
            new_dir = CharacterDirection.LEFT
            moving = True
        elif input_v.x > 0:
            moving = True
            new_dir = CharacterDirection.RIGHT
        elif input_v.y < 0:
            new_dir = CharacterDirection.UP
            moving = True
        elif input_v.y > 0:
            new_dir = CharacterDirection.DOWN
            moving = True
        new_locomotion = CharacterLocomotion.IDLE
        anim = "idle"
        if moving:
            if self.speed > 75:
                new_locomotion = CharacterLocomotion.RUNNING
                anim = "run"
            else:
                new_locomotion = CharacterLocomotion.WALKNIG
                anim = "walk"

        if self.locomotion != new_locomotion or self.direction != new_dir:
            self.locomotion = new_locomotion
            self.direction = new_dir
            self.sprite.set_animation(anim, new_dir)

    def set_speed(self, speed: float):
        self.speed = speed

    def draw(self):
        self.sprite.draw(self.position)

    def update(self, dt: float):
        self.sprite.upadte(dt)


@dataclass
class GameState:
    people: Dict[str, Character] = field(default_factory=dict)
    topics: Dict[str, Topic] = field(default_factory=dict)
    dialogs: Dict[Tuple[Character, Character], Statement] = field(default_factory=dict)
    scratchpad: Scratchpad = field(default_factory=Scratchpad)
    player: Optional[Actor] = None
    actors: Dict[str, Actor] = field(default_factory=dict)


class Game:
    def __init__(self):
        self.state = GameState()
        self.debug_anim = 0

    def load_level(self, level_id: str) -> bool:
        if self.state.player is None:
            self.state.actors["player"] = Actor("data/images/player.png")
            self.state.player = self.state.actors["player"]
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
                        f"Unrecognized topic: '{o['topic']}' for Character: '{k}'"
                    )
                    return False
                self.state.people[k] = Character(o["name"], o["topic"], o["asset"])

            self.state.player.position.x = level_data["level"]["player"][
                "starting_location"
            ][0]
            self.state.player.position.y = level_data["level"]["player"][
                "starting_location"
            ][1]

            for a in level_data["level"]["actors"]:
                self.state.actors[a] = Actor(
                    sprite_fname=f"data/images/{self.state.people[a].asset}.png",
                    pos=pr.Vector2(
                        level_data["level"]["actors"][a]["starting_location"][0],
                        level_data["level"]["actors"][a]["starting_location"][1],
                    ),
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

        self.state.player.set_speed(
            150 if pr.is_key_down(pr.KeyboardKey.KEY_LEFT_SHIFT) else 50
        )
        self.state.player.move(pr.vector2_normalize(move), dt)
        self.state.player.update(dt)
        for a in self.state.actors.values():
            a.update(dt)

    def render(self, dt: float):
        for a in sorted(self.state.actors.values(), key=lambda x: x.position.y):
            a.draw()
