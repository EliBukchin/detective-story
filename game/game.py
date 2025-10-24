from dataclasses import field
from typing import Dict, List, Tuple
from game.types import Person, Scratchpad, Statement, Topic

import pyray as pr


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
    people: List[Person] = field(default_factory=list)
    topics: List[Topic] = field(default_factory=list)
    dialogs: Dict[Tuple[Person, Person], Statement] = field(default_factory=dict)
    scratchpad: Scratchpad = field(default_factory=Scratchpad)
    player: Player = Player()


class Game:
    def __init__(self):
        self.state = GameState()

    def load_level(level_id: str):
        pass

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
