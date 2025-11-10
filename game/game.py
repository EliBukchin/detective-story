from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from game.LPC import AnimatedSprite
from game.dialogue import Dialogue
from game.types import (
    CharacterDirection,
    CharacterLocomotion,
    Scratchpad,
    Topic,
    TopicType,
)

import pyray as pr
import logging
import yaml
import math

logger = logging.getLogger()


@dataclass
class Character:
    name: str
    topic: str
    asset: str
    dialogue: Dialogue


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
    dialogs: Dict[Tuple[Character, Character], str] = field(default_factory=dict)
    scratchpad: Scratchpad = field(default_factory=Scratchpad)
    player: Optional[Actor] = None
    actors: Dict[str, Actor] = field(default_factory=dict)


class DialogueItem:
    text: str
    pos: pr.Vector2
    time: float

    def __init__(
        self,
        text: str,
        characters_per_second: float,
        text_pos: pr.Vector2,
        topics: Dict[str, Topic],
        font: pr.Font,
        font_size: float,
    ):

        self.topics = {}
        self.full_text = ""
        self.font = font
        self.font_size = font_size
        pos = text.find("[")
        end_pos = 0
        while pos != -1:
            self.full_text += text[end_pos:pos]
            end_pos = text.find("]", pos)
            name, key = text[pos + 1 : end_pos].split("|")
            end_pos += 1
            if "\n" in name or "\n" in key or "\r" in name or "\r" in key:
                raise Exception("Line-breaks are not allowed in topic text/key")
            if key not in topics:
                raise Exception(f"Missing topic '{key}'")

            start_ch = len(self.full_text)
            line_positions = [0, self.full_text.find("\n")]
            while line_positions[-1] != -1:
                line_positions.append(self.full_text.find("\n", line_positions[-1] + 1))
            line_positions.pop()
            entire_text_size = pr.measure_text_ex(font, self.full_text, font_size, 0)
            pre_line_size = pr.measure_text_ex(
                font, self.full_text[line_positions[-1] :], font_size, 0
            )
            post_line_size = pr.measure_text_ex(
                font, self.full_text[line_positions[-1] :] + name, font_size, 0
            )

            self.full_text += name

            self.topics[start_ch] = {
                "key": key,
                "rect": [
                    pre_line_size.x + text_pos.x,
                    entire_text_size.y + text_pos.y - pre_line_size.y,
                    post_line_size.x - pre_line_size.x,
                    post_line_size.y,
                ],
                "active": False,
            }

            pos = text.find("[", pos + 1)
        self.full_text += text[end_pos:]
        self.text_pos = text_pos
        self.cps = characters_per_second
        self.progress: float = 0
        self.char = 0

    def update(self, dt) -> True:
        if self.char >= len(self.full_text):
            return True
        if self.char in self.topics:
            self.topics[self.char]["active"] = True
        self.progress += dt
        self.char = int(math.ceil(self.progress * self.cps))
        return True

    def render(self):
        pr.draw_text_ex(
            self.font,
            self.full_text[: self.char],
            self.text_pos,
            self.font_size,
            0,
            pr.GRAY,
        )
        for t in self.topics.values():
            if t["active"]:
                pr.draw_rectangle_lines(int(t["rect"][0]),int(t["rect"][1]),int(t["rect"][2]),int(t["rect"][3]),pr.RED)


class Game:
    def __init__(self):
        self.state = GameState()
        self.dialogs: List[DialogueItem] = []
        self.font = pr.load_font("data/unitblock.ttf")

    def load_level(self, level_id: str) -> bool:
        with open(f"data/{level_id}/level.yaml") as f:
            level_data = yaml.safe_load(f)

        self.state.topics = {}
        self.state.people = {}
        for key, ch in level_data["characters"].items():
            self.state.topics[key] = Topic(ch["name"], None, TopicType.PERSON)
            self.state.people[key] = Character(
                ch["name"], self.state.topics[key], key, Dialogue()
            )

        for key, item in level_data["items"].items():
            self.state.topics[key] = Topic(item, None, TopicType.ITEM)

        for key, event in level_data["events"].items():
            self.state.topics[key] = Topic(event, None, TopicType.EVENT)

        for key, o in level_data["other"].items():
            self.state.topics[key] = Topic(o, None, TopicType.OTHER)

        if "player" not in self.state.actors:
            self.state.actors["player"] = Actor(
                f"data/images/{self.state.people['player'].asset}.png"
            )

        self.state.player = self.state.actors["player"]
        self.state.player.position.x = level_data["level"]["player_start"][0]
        self.state.player.position.y = level_data["level"]["player_start"][1]

        for a in level_data["level"]["character_locations"]:
            try:
                fname = f"data/{level_id}/{a}.yaml"

                with open(fname) as f:
                    data = yaml.safe_load(f)
                self.state.people[a].dialogue.init(data["responses"], self.state.topics)
                self.state.actors[a] = Actor(
                    sprite_fname=f"data/images/{self.state.people[a].asset}.png",
                    pos=pr.Vector2(
                        level_data["level"]["character_locations"][a][0],
                        level_data["level"]["character_locations"][a][1],
                    ),
                )
            except:
                logger.exception(f"Failed to Load character: {a}")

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

        for p in self.state.actors:
            if p != "player":
                dist_sq = (
                    (self.state.actors[p].position.x - self.state.player.position.x)
                    * (self.state.actors[p].position.x - self.state.player.position.x)
                    * (self.state.actors[p].position.y - self.state.player.position.y)
                    * (self.state.actors[p].position.y - self.state.player.position.y)
                )
                if dist_sq < 10000:
                    if pr.is_key_pressed(pr.KeyboardKey.KEY_E):
                        response = self.state.people[p].dialogue.ask(["START"])
                        self.dialogs.append(
                            DialogueItem(
                                response,
                                10,
                                pr.Vector2(48, 48),
                                self.state.topics,
                                self.font,
                                18,
                            )
                        )

                    break
        if len(self.dialogs) > 0:
            d = self.dialogs[0]
            if not d.update(dt):
                self.dialogs.pop()

    def render(self, dt: float):
        for a in sorted(self.state.actors.values(), key=lambda x: x.position.y):
            a.draw()
        if len(self.dialogs) > 0:
            self.dialogs[0].render()
