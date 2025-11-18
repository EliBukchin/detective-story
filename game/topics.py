from typing import Callable, Dict, List, Optional, OrderedDict, Set, Tuple
from queue import Queue
from collections import OrderedDict as OrderedDictType

from game.types import Topic
import pyray as pr


class KnownTopics:
    def __init__(self):
        self.topics: OrderedDict[Topic, Tuple[int, int, int, int]] = OrderedDictType()
        self.new_topics = Queue()
        self.current = []
        self.tooltip: Optional[Topic] = None
        self.fonts: Dict[int, pr.Font] = []
        self.callback: Callable[[Topic], None] = None

    def init(
        self,
        fonts: Dict[int, pr.Font],
        topic_callback: Callable[[Topic], None],
    ):
        self.fonts = fonts
        self.callback = topic_callback

    def add_topic(self, topic: Topic, origin_pos: Tuple[int, int]):
        if topic not in self.topics:
            self.new_topics.put((topic, origin_pos))

    def update(self, dt: float):
        to_delete = []
        mouse = pr.get_mouse_position()
        mouse.x = int(mouse.x / 2)
        mouse.y = int(mouse.y / 2)

        for c in self.current:
            c["time"] += dt
            if c["time"] > c["duration"]:
                if c["topic"] not in self.topics:
                    if len(self.topics) == 0:
                        x = 2
                    else:
                        r = next(reversed(self.topics.values()))
                        x = r[0] + r[2] + 4

                    size = pr.measure_text_ex(self.fonts[18], c["topic"].title, 18, 1)
                    self.topics[c["topic"]] = (x, 1, size.x, size.y)
                to_delete.append(c)
        for c in to_delete:
            self.current.remove(c)

        if not self.new_topics.empty():
            n = self.new_topics.get_nowait()
            self.current.append(
                {
                    "origin": n[1],
                    "topic": n[0],
                    "time": 0,
                    "duration": 1,
                    "target": [n[1][0], 0],
                }
            )

        self.tooltip = None
        for t in self.topics:
            (x, y, sx, sy) = self.topics[t]
            if (
                mouse.x >= x - 2
                and mouse.x <= x + sx + 2
                and mouse.y >= y - 1
                and mouse.y <= y + sy + 1
            ):
                self.tooltip = t
                if pr.is_mouse_button_pressed(pr.MouseButton.MOUSE_BUTTON_LEFT):
                    if self.callback:
                        self.callback(t)

    def render(self):
        for c in self.current:
            t = c["time"] / c["duration"]
            s = c["origin"]
            e = c["target"]
            x = s[0] + t * (e[0] - s[0])
            y = s[1] + t * (e[1] - s[1])
            pr.draw_text_ex(
                self.fonts[18],
                c["topic"].title,
                [x, y],
                18,
                1,
                (230, 41, 55, int(255 * (1 - t))),
            )

        pr.draw_rectangle(0, 0, 720, 22, [140, 105, 52, 240])

        for t in self.topics:
            color = pr.BLACK
            if t == self.tooltip:
                color = (115, 20, 27, 255)
            (x, y, sx, sy) = self.topics[t]
            pr.draw_rectangle_lines_ex([x - 2, y - 1, sx + 4, sy + 2], 1, color)
            pr.draw_text_ex(self.fonts[18], t.title, [x, y], 18, 1, color)
        if self.tooltip:
            mouse = pr.get_mouse_position()
            mouse.x = int(mouse.x / 2)
            mouse.y = int(mouse.y / 2)
            text = self.tooltip.tooltip.strip()
            size = pr.measure_text_ex(self.fonts[14], text, 14, 1)
            pr.draw_rectangle_v(
                [mouse.x, mouse.y], [size.x, size.y], [140, 105, 52, 240]
            )
            pr.draw_text_ex(self.fonts[14], text, mouse, 14, 1, pr.BLACK)
