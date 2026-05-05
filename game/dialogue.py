from dataclasses import dataclass
from typing import Dict
import pyray as pr
import math
import logging

logger = logging.getLogger()


@dataclass
class DialoguePart:
    text: str
    x: float
    y: float
    color: pr.Color
    progress: float
    timeout: float


class DialogueItem:
    def __init__(
        self,
        title: str,
        text: str,
        base_char_per_second: float,
        pos: pr.Vector2,
        fonts: Dict[int, pr.Font],
    ):
        self.fonts = fonts
        self.border = 5
        self.title = title
        raw = text.replace("\r\n", "\n")
        x = pos.x + self.border
        y = pos.y + self.border
        self.parts = [
            DialoguePart("", pos.x + self.border, pos.y + self.border, pr.BLACK, 0, 0)
        ]
        self.at_step = 0
        self.cps = base_char_per_second
        self.timeout = 0
        self.done = False

        all_text = ""
        # extract topics
        i = 0
        while i < len(raw):
            if raw[i] == "." and (i + 1 == len(raw) or raw[i + 1] != "."):
                all_text += "."
                self.parts[-1].text += "."
                self.parts[-1].timeout = 1
                size = pr.measure_text_ex(  # pyright: ignore[reportUnknownMemberType]
                    self.fonts[18], self.parts[-1].text, 18, 1
                )
                x += size.x
                self.parts.append(DialoguePart("", x, y, pr.BLACK, 0, 0))
            elif raw[i] == "\n":
                all_text += "\n"
                if len(self.parts[-1].text) > 0:
                    self.parts[-1].timeout = 0.5
                    self.parts.append(DialoguePart("", 0, 0, pr.BLACK, 0, 0))
                x = pos.x + self.border
                y += 18
                self.parts[-1].x = x
                self.parts[-1].y = y
            else:
                self.parts[-1].text += raw[i]
                all_text += raw[i]
            i += 1
        if len(self.parts[-1].text) == 0:
            self.parts.pop()

        totla_size = pr.measure_text_ex(  # pyright: ignore[reportUnknownMemberType]
            self.fonts[18], all_text.strip(), 18, 1
        )
        self.rect = pr.Rectangle(
            pos.x,
            pos.y,
            totla_size.x + 2 * self.border,
            totla_size.y + 2 * self.border,
        )

    def update(self, dt: float) -> bool:
        if self.at_step < len(self.parts):
            self.parts[self.at_step].progress += self.cps * dt
            if (
                self.parts[self.at_step].progress
                > len(self.parts[self.at_step].text)
                + self.parts[self.at_step].timeout * self.cps
            ):
                self.at_step += 1

        skip = False
        if pr.is_key_pressed(pr.KeyboardKey.KEY_SPACE):
            skip = True
        if pr.is_mouse_button_pressed(pr.MouseButton.MOUSE_BUTTON_LEFT):
            x = pr.get_mouse_x() / 2
            y = pr.get_mouse_y() / 2
            if (
                x >= self.rect.x
                and x <= self.rect.x + self.rect.width
                and y >= self.rect.y
                and y <= self.rect.y + self.rect.height
            ):
                skip = True
        if skip:
            if self.at_step < len(self.parts):
                self.at_step = len(self.parts)
            else:
                self.done = True

        return self.done

    def render(self):
        x = self.rect.x
        y = self.rect.y - 18
        w = (
            int(
                pr.measure_text_ex(  # pyright: ignore[reportUnknownMemberType]
                    self.fonts[14], self.title, 14, 1
                ).x
            )
            + 4
        )
        h = self.rect.height
        pr.draw_rectangle_rounded(  # pyright: ignore[reportUnknownMemberType]
            [x, y, w, h], 0.1, 8, [102, 86, 78, 255]
        )
        pr.draw_text_ex(  # pyright: ignore[reportUnknownMemberType]
            self.fonts[14], self.title, [x + 2, y + 2], 14, 1, pr.WHITE
        )
        pr.draw_rectangle_rounded(  # pyright: ignore[reportUnknownMemberType]
            self.rect, 0.1, 8, [204, 171, 155, 255]
        )
        for p in self.parts[: self.at_step]:
            pr.draw_text_ex(  # pyright: ignore[reportUnknownMemberType]
                self.fonts[18], p.text, [p.x, p.y], 18, 1, p.color
            )
        if self.at_step < len(self.parts):
            p = self.parts[self.at_step]
            frame = min(int(math.ceil(p.progress)), len(p.text))
            pr.draw_text_ex(  # pyright: ignore[reportUnknownMemberType]
                self.fonts[18],
                p.text[:frame],
                [p.x, p.y],
                18,
                1,
                p.color,
            )


@dataclass
class Context:
    system_prompt: str