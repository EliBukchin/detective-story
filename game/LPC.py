from typing import List
import pyray as pr
import math


ANIMATIONS = [
    ("SPELLCAST_U", 7, False, 0),
    ("SPELLCAST_L", 7, False, 0),
    ("SPELLCAST_D", 7, False, 0),
    ("SPELLCAST_R", 7, False, 0),
    ("THRUST_U", 8, False, 0),
    ("THRUST_L", 8, False, 0),
    ("THRUST_D", 8, False, 0),
    ("THRUST_R", 8, False, 0),
    ("WALK_U", 9, True, 1),
    ("WALK_L", 9, True, 1),
    ("WALK_D", 9, True, 1),
    ("WALK_R", 9, True, 1),
    ("SLASH_U", 6, False, 0),
    ("SLASH_L", 6, False, 0),
    ("SLASH_D", 6, False, 0),
    ("SLASH_R", 6, False, 0),
    ("SHOOT_U", 13, False, 0),
    ("SHOOT_L", 13, False, 0),
    ("SHOOT_D", 13, False, 0),
    ("SHOOT_R", 13, False, 0),
    ("HURT", 6, False, 0),
    ("CLIMB", 6, True, 0),
    ("IDLE_U", 2, True, 0),
    ("IDLE_L", 2, True, 0),
    ("IDLE_D", 2, True, 0),
    ("IDLE_R", 2, True, 0),
    ("JUMP_U", 5, False, 0),
    ("JUMP_L", 5, False, 0),
    ("JUMP_D", 5, False, 0),
    ("JUMP_R", 5, False, 0),
    ("SIT_U", 3, False, 0),
    ("SIT_L", 3, False, 0),
    ("SIT_D", 3, False, 0),
    ("SIT_R", 3, False, 0),
    ("EMOTE_U", 3, False, 0),
    ("EMOTE_L", 3, False, 0),
    ("EMOTE_D", 3, False, 0),
    ("EMOTE_R", 3, False, 0),
    ("RUN_U", 8, True, 0),
    ("RUN_L", 8, True, 0),
    ("RUN_D", 8, True, 0),
    ("RUN_R", 8, True, 0),
    ("COMBAT_IDLE_U", 2, True, 0),
    ("COMBAT_IDLE_L", 2, True, 0),
    ("COMBAT_IDLE_D", 2, True, 0),
    ("COMBAT_IDLE_R", 2, True, 0),
    ("BACKSLASH_U", 13, True, 0),
    ("BACKSLASH_L", 13, True, 0),
    ("BACKSLASH_D", 13, True, 0),
    ("BACKSLASH_R", 13, True, 0),
    ("HALFSLASH_U", 6, True, 0),
    ("HALFSLASH_L", 6, True, 0),
    ("HALFSLASH_D", 6, True, 0),
    ("HALFSLASH_R", 6, True, 0),
]


class Animation:
    def __init__(
        self,
        num_frames: int,
        start_frame: int,
        anim_time: float,
        x: int,
        y: int,
        w: int,
        h: int,
    ):
        self.num_frames = num_frames
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.speed = num_frames / anim_time
        self.frame = 0
        self.start_frame = start_frame

    def update(self, dt: float):
        self.frame += self.speed * dt
        while self.frame >= self.num_frames:
            self.frame -= self.num_frames - self.start_frame

    def rect(self) -> pr.Rectangle:
        return pr.Rectangle(
            self.x + self.w * int(math.floor(self.frame)), self.y, self.w, self.h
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
        self.animations: List[Animation] = []
        y = 0
        for i in range(len(ANIMATIONS)):
            self.animations.append(
                Animation(
                    ANIMATIONS[i][1],
                    ANIMATIONS[i][3],
                    1,
                    0,
                    y,
                    self.tile_width,
                    self.tile_height,
                )
            )
            y += self.tile_height
        self.current_animation: Animation = self.animations[0]

    def draw(self, pos: pr.Vector2):
        src = self.current_animation.rect()
        dst = pr.Rectangle(pos.x, pos.y, self.tile_width, self.tile_height)
        pr.draw_texture_pro(self.base, src, dst, (0, 0), 0, pr.WHITE)

    def upadte(self, dt: float):
        self.current_animation.update(dt)

    def set_animation(self, anim_type: int):
        self.current_animation = self.animations[anim_type]
