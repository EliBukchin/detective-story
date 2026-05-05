from dataclasses import dataclass
import pyray as pr
import math
from enum import Enum


class CharacterDirection(Enum):
    UP = 0
    LEFT = 1
    DOWN = 2
    RIGHT = 3


class CharacterLocomotion(Enum):
    IDLE = 0
    WALKNIG = 1
    RUNNING = 2


@dataclass
class Animation:
    row: int
    col: int
    frame_count: int
    time: float
    loop: bool
    w: int
    h: int


ANIMS = {
    "spellcast": {
        CharacterDirection.UP: Animation(0, 0, 7, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(1, 0, 7, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(2, 0, 7, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(3, 0, 7, 1, False, 64, 64),
    },
    "thrust": {
        CharacterDirection.UP: Animation(4, 0, 8, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(5, 0, 8, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(6, 0, 8, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(7, 0, 8, 1, False, 64, 64),
    },
    "walk": {
        CharacterDirection.UP: Animation(8, 1, 8, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(9, 1, 8, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(10, 1, 8, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(11, 1, 8, 1, True, 64, 64),
    },
    "slash": {
        CharacterDirection.UP: Animation(12, 0, 6, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(13, 0, 6, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(14, 0, 6, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(15, 0, 6, 1, False, 64, 64),
    },
    "shoot": {
        CharacterDirection.UP: Animation(16, 0, 13, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(17, 0, 13, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(18, 0, 13, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(19, 0, 13, 1, False, 64, 64),
    },
    "hurt": {
        CharacterDirection.UP: Animation(20, 0, 6, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(20, 0, 6, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(20, 0, 6, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(20, 0, 6, 1, False, 64, 64),
    },
    "climb": {
        CharacterDirection.UP: Animation(21, 0, 6, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(21, 0, 6, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(21, 0, 6, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(21, 0, 6, 1, False, 64, 64),
    },
    "idle": {
        CharacterDirection.UP: Animation(22, 0, 2, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(23, 0, 2, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(24, 0, 2, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(25, 0, 2, 1, True, 64, 64),
    },
    "jump": {
        CharacterDirection.UP: Animation(26, 0, 5, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(27, 0, 5, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(28, 0, 5, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(29, 0, 5, 1, False, 64, 64),
    },
    "sit1": {
        CharacterDirection.UP: Animation(30, 0, 1, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(31, 0, 1, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(32, 0, 1, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(33, 0, 1, 1, True, 64, 64),
    },
    "sit2": {
        CharacterDirection.UP: Animation(30, 1, 1, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(31, 1, 1, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(32, 1, 1, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(33, 1, 1, 1, True, 64, 64),
    },
    "sit3": {
        CharacterDirection.UP: Animation(30, 2, 1, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(31, 2, 1, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(32, 2, 1, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(33, 2, 1, 1, True, 64, 64),
    },
    "emote": {
        CharacterDirection.UP: Animation(34, 0, 3, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(35, 0, 3, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(36, 0, 3, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(37, 0, 3, 1, False, 64, 64),
    },
    "run": {
        CharacterDirection.UP: Animation(38, 0, 8, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(39, 0, 8, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(40, 0, 8, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(41, 0, 8, 1, True, 64, 64),
    },
    "combat_idle": {
        CharacterDirection.UP: Animation(42, 0, 2, 1, True, 64, 64),
        CharacterDirection.LEFT: Animation(43, 0, 2, 1, True, 64, 64),
        CharacterDirection.DOWN: Animation(44, 0, 2, 1, True, 64, 64),
        CharacterDirection.RIGHT: Animation(45, 0, 2, 1, True, 64, 64),
    },
    "backslash": {
        CharacterDirection.UP: Animation(46, 0, 13, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(47, 0, 13, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(48, 0, 13, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(49, 0, 13, 1, False, 64, 64),
    },
    "halfslash": {
        CharacterDirection.UP: Animation(50, 0, 6, 1, False, 64, 64),
        CharacterDirection.LEFT: Animation(51, 0, 6, 1, False, 64, 64),
        CharacterDirection.DOWN: Animation(52, 0, 6, 1, False, 64, 64),
        CharacterDirection.RIGHT: Animation(53, 0, 6, 1, False, 64, 64),
    },
}


class PlayingAnimation:
    def __init__(
        self,
        anim: Animation,
    ):
        self.anim = anim
        self.x = self.anim.w * self.anim.col
        self.y = self.anim.h * self.anim.row
        self.speed = self.anim.frame_count / self.anim.time
        self.frame = 0

    def update(self, dt: float):
        self.frame += self.speed * dt
        while self.frame >= self.anim.frame_count:
            self.frame -= self.anim.frame_count

    def rect(self) -> pr.Rectangle:
        return pr.Rectangle(
            self.x + self.anim.w * int(math.floor(self.frame)),
            self.y,
            self.anim.w,
            self.anim.h,
        )

    def reset(self):
        self.frame = 0


class AnimatedSprite:
    def __init__(self, image_fname: str):
        self.base = pr.load_texture(image_fname)
        if self.base.width != 832 or self.base.height != 3456:
            raise Exception(
                f"Invalid sprite texture size {self.base.width}x{self.base.height} != 832x3456"
            )

        self.tile_width: int = 64
        self.tile_height: int = 64
        self.animations = ANIMS
        self.current_animation = PlayingAnimation(
            self.animations["idle"][CharacterDirection.DOWN]
        )

    def draw(self, pos: pr.Vector2):
        src = self.current_animation.rect()
        dst = pr.Rectangle(pos.x, pos.y, self.tile_width, self.tile_height)
        pr.draw_texture_pro(self.base, src, dst, (0, 0), 0, pr.WHITE) # pyright: ignore[reportUnknownMemberType]

    def upadte(self, dt: float):
        self.current_animation.update(dt)

    def set_animation(self, anim_type: str, direction: CharacterDirection):
        self.current_animation = PlayingAnimation(self.animations[anim_type][direction])
