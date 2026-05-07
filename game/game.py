from dataclasses import dataclass
from typing import Dict, List, Optional
from game.LPC import AnimatedSprite, CharacterDirection, CharacterLocomotion
from game.dialogue import Context, DialogueItem

import pyray as pr
import logging
import yaml

logger = logging.getLogger()

CHAR_PROMPT = "You are a character in a Detective game, you are to answer the detective questions according to your character."


@dataclass
class Character:
    name: str
    description: str
    pov: str
    asset: str
    context: Context


class Pawn:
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
    people: Dict[str, Character]
    player: Optional[Pawn]
    pawns: Dict[str, Pawn]


class Game:
    def __init__(self):        
        self.state = GameState({}, None, {})
        self.dialogs: List[DialogueItem] = []  # make object
        self.talking_to: Optional[Character]
        self.general_knowledge = "Amnesia"
        self.solution = "42"
        self.fonts = {
            18: pr.load_font_ex("data/unitblock.ttf", 18, None, 0),
            14: pr.load_font_ex("data/unitblock.ttf", 14, None, 0),
        }
        for f in self.fonts:
            pr.set_texture_filter(  # type: ignore
                self.fonts[f].texture, pr.TextureFilter.TEXTURE_FILTER_BILINEAR
            )

    def load_level(self, level_id: str) -> bool:
        with open(f"data/{level_id}.yaml") as f:
            level_data = yaml.safe_load(f)


        self.general_knowledge: str = level_data["general"]["knowledge"]
        self.solution: str = level_data["solution"]

        self.state.people = {}
        for key, ch in level_data["characters"].items():
            self.state.people[key] = Character(
                ch["name"], ch["description"], ch["pov"], key, Context(CHAR_PROMPT)
            )

        if "player" not in self.state.pawns:
            self.state.pawns["player"] = Pawn(
                f"data/images/{self.state.people['player'].asset}.png"
            )

        self.state.player = self.state.pawns["player"]
        self.state.player.position.x = level_data["level"]["player_start"][0]
        self.state.player.position.y = level_data["level"]["player_start"][1]

        for a in level_data["level"]["character_locations"]:
            try:
                self.state.pawns[a] = Pawn(
                    sprite_fname=f"data/images/{self.state.people[a].asset}.png",
                    pos=pr.Vector2(
                        level_data["level"]["character_locations"][a][0],
                        level_data["level"]["character_locations"][a][1],
                    ),
                )
            except:
                logger.exception(f"Failed to Load character: {a}")

        return True

    def update(self, dt: float):
        move = pr.Vector2()
        if pr.is_key_down(pr.KeyboardKey.KEY_W):
            move.y -= 1
        elif pr.is_key_down(pr.KeyboardKey.KEY_S):
            move.y += 1
        if pr.is_key_down(pr.KeyboardKey.KEY_A):
            move.x -= 1
        elif pr.is_key_down(pr.KeyboardKey.KEY_D):
            move.x += 1

        if self.state.player is not None:
            self.state.player.set_speed(
                150 if pr.is_key_down(pr.KeyboardKey.KEY_LEFT_SHIFT) else 50
            )
            self.state.player.move(pr.vector2_normalize(move), dt)  # type: ignore
            self.state.player.update(dt)
            for a in self.state.pawns.values():
                a.update(dt)

            for p in self.state.pawns:
                if p != "player":
                    dist_sq = (
                        (self.state.pawns[p].position.x - self.state.player.position.x)
                        * (
                            self.state.pawns[p].position.x
                            - self.state.player.position.x
                        )
                        * (
                            self.state.pawns[p].position.y
                            - self.state.player.position.y
                        )
                        * (
                            self.state.pawns[p].position.y
                            - self.state.player.position.y
                        )
                    )
                    if dist_sq < 100000:
                        if len(self.dialogs) == 0 and pr.is_key_pressed(
                            pr.KeyboardKey.KEY_E
                        ):
                            self.talking_to = self.state.people[p]
                            # TODO: ask/ add dialog items
                        break
        if len(self.dialogs) > 0:
            d = self.dialogs[0]
            done = d.update(dt)
            if done:
                if len(self.dialogs) > 1 or pr.is_key_pressed(pr.KeyboardKey.KEY_E):
                    self.dialogs.pop(0)
        else:
            self.talking_to = None

    def render(self, dt: float):
        for a in sorted(self.state.pawns.values(), key=lambda x: x.position.y):
            a.draw()
        if len(self.dialogs) > 0:
            self.dialogs[0].render()
