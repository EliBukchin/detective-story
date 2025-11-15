from typing import List, Set, Tuple
from queue import Queue

from game.types import Topic
import pyray as pr


class KnownTopics:
    def __init__(self):
        self.topics: Set[Topic] = set()
        self.new_topics = Queue()
        self.current = []

    def add_topic(self, topic: Topic, origin_pos: Tuple[int, int]):
        self.new_topics.put((topic, origin_pos))

    def update(self, dt: float):
        to_delete = []
        for c in self.current:
            c["time"] += dt
            if c["time"] > c["duration"]:
                self.topics.add(c["topic"])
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

    def render(self, font: pr.Font, font_size: float):
        for c in self.current:
            t = c["time"] / c["duration"]
            s = c["origin"]
            e = c["target"]
            x = s[0] + t * (e[0] - s[0])
            y = s[1] + t * (e[1] - s[1])
            pr.draw_text_ex(
                font,
                c["topic"].title,
                [x, y],
                font_size,
                1,
                (230, 41, 55, int(255 * (1 - t))),
            )

        pr.draw_rectangle(0, 0, 720, 22, [140, 105, 52, 240])

        mouse = pr.get_mouse_position()
        mouse.x /= 2
        mouse.y /= 2

        x = 2
        for t in self.topics:
            size = pr.measure_text_ex(font, t.title, font_size, 1)
            color = pr.BLACK
            if (
                mouse.x >= x - 2
                and mouse.x <= x + size.x + 2
                and mouse.y >= 1
                and mouse.y <= size.y + 1
            ):
                color = (115, 20, 27, 255)
            pr.draw_rectangle_lines_ex([x - 2, 1, size.x + 4, size.y + 2], 1, color)
            pr.draw_text_ex(font, t.title, [x, 2], font_size, 1, color)
            x += size.x + 6
