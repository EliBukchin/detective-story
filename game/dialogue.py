from typing import Dict, List, Set, Tuple
from collections import OrderedDict
from game.types import Topic
import pyray as pr
import math
import logging

logger = logging.getLogger()


class Dialogue:
    def __init__(self):
        self.tree: Dict[Tuple[str, ...], Dict[Tuple[str, ...], List[str]]] = {}
        self.history = set()

    def init(self, responses: List[object], all_topics: Dict[str, Topic]):
        for r in responses:
            triggers = r.get("trigger")
            pre = r.get("pre")
            topics = []
            if triggers:
                for t in triggers:
                    if t not in all_topics and t != "START":
                        logger.error(f"Missing topic '{t}'")
                        raise Exception(f"Missing Topic '{t}'")
                    topics.append(t)
            key = tuple(sorted(topics))
            self.tree[key] = OrderedDict()
            if pre:
                for p in pre:
                    k = tuple([tuple(i) for i in p["knowledge"]])
                    text = p["text"]
                    self.tree[key][k] = text if isinstance(text, list) else [text]
            text = r["text"]
            self.tree[key][()] = text if isinstance(text, list) else [text]
            self.history = set()

        if () not in self.tree:
            self.tree[()] = "Come again?"

    def ask(self, topics: List[str]) -> str:
        key = tuple(sorted(topics))
        state = self.tree[()]
        if key in self.tree:
            state = self.tree[key]

        result = state[()]
        for pre in state:
            hit = False
            for i in pre:
                s = set(i)
                if len(s) > 0 and s.issubset(self.history):
                    hit = True
                    break
            if hit:
                result = state[pre]
        self.history.update(topics)
        return result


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
            {
                "text": "",
                "x": pos.y + self.border,
                "y": pos.x + self.border,
                "color": pr.BLACK,
                "progress": 0,
                "timeout": 0,
            }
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
                self.parts[-1]["text"] += "."
                self.parts[-1]["timeout"] = 1
                size = pr.measure_text_ex(self.fonts[18], self.parts[-1]["text"], 18, 1)
                x += size.x
                self.parts.append(
                    {
                        "text": "",
                        "x": x,
                        "y": y,
                        "color": pr.BLACK,
                        "progress": 0,
                        "timeout": 0,
                    }
                )
            elif raw[i] == "\n":
                all_text += "\n"
                if len(self.parts[-1]["text"]) > 0:
                    self.parts[-1]["timeout"] = 0.5
                    self.parts.append(
                        {
                            "text": "",
                            "x": 0,
                            "y": 0,
                            "color": pr.BLACK,
                            "progress": 0,
                            "timeout": 0,
                        }
                    )
                x = pos.x + self.border
                y += 18
                self.parts[-1]["x"] = x
                self.parts[-1]["y"] = y
            elif raw[i] == "[":
                # topic
                i += 1
                name = ""
                key = ""
                while raw[i] != "|":
                    name += raw[i]
                    i += 1
                i += 1
                while raw[i] != "]":
                    key += raw[i]
                    i += 1

                if len(self.parts[-1]["text"]) > 0:
                    prev_size = pr.measure_text_ex(
                        self.fonts[18], self.parts[-1]["text"], 18, 1
                    )
                    x += prev_size.x
                    self.parts.append(
                        {
                            "text": "",
                            "topic": "",
                            "x": x,
                            "y": y,
                            "color": pr.RED,
                            "progress": 0,
                            "timeout": 0,
                        }
                    )
                self.parts[-1]["text"] = name
                self.parts[-1]["topic"] = key
                name_size = pr.measure_text_ex(self.fonts[18], name, 18, 1)
                x += name_size.x
                self.parts.append(
                    {
                        "text": "",
                        "x": x,
                        "y": y,
                        "color": pr.BLACK,
                        "progress": 0,
                        "timeout": 0,
                    }
                )
                all_text += name
            else:
                self.parts[-1]["text"] += raw[i]
                all_text += raw[i]
            i += 1
        if len(self.parts[-1]["text"]) == 0:
            self.parts.pop()

        totla_size = pr.measure_text_ex(self.fonts[18], all_text.strip(), 18, 1)
        self.rect = pr.Rectangle(
            pos.x,
            pos.y,
            totla_size.x + 2 * self.border,
            totla_size.y + 2 * self.border,
        )

    def update(self, dt: float) -> Tuple[bool, List[Tuple[str, int, int]]]:
        res: List[Tuple[str, int, int]] = []
        if self.at_step < len(self.parts):
            self.parts[self.at_step]["progress"] += self.cps * dt
            if (
                self.parts[self.at_step]["progress"]
                > len(self.parts[self.at_step]["text"])
                + self.parts[self.at_step]["timeout"] * self.cps
            ):
                if "topic" in self.parts[self.at_step]:
                    res.append(
                        (
                            self.parts[self.at_step]["topic"],
                            self.parts[self.at_step]["x"],
                            self.parts[self.at_step]["y"],
                        )
                    )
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
                for i in range(self.at_step, len(self.parts)):
                    if "topic" in self.parts[i]:
                        res.append(
                            (
                                self.parts[i]["topic"],
                                self.parts[i]["x"],
                                self.parts[i]["y"],
                            )
                        )
                self.at_step = len(self.parts)
            else:
                self.done = True

        return (self.done, res)

    def render(self):
        x = self.rect.x
        y = self.rect.y - 18
        w = int(pr.measure_text_ex(self.fonts[14], self.title, 14, 1).x) + 4
        h = self.rect.height
        pr.draw_rectangle_rounded([x, y, w, h], 0.1, 8, [102, 86, 78, 255])
        pr.draw_text_ex(self.fonts[14], self.title, [x + 2, y + 2], 14, 1, pr.WHITE)
        pr.draw_rectangle_rounded(self.rect, 0.1, 8, [204, 171, 155, 255])
        for p in self.parts[: self.at_step]:
            pr.draw_text_ex(
                self.fonts[18], p["text"], [p["x"], p["y"]], 18, 1, p["color"]
            )
        if self.at_step < len(self.parts):
            p = self.parts[self.at_step]
            frame = min(int(math.ceil(p["progress"])), len(p["text"]))
            pr.draw_text_ex(
                self.fonts[18],
                p["text"][:frame],
                [p["x"], p["y"]],
                18,
                1,
                p["color"],
            )

    def get_topics(self) -> Set[str]:
        result = set()
        for p in self.parts:
            if "topic" in p:
                result.add(p["topic"])
