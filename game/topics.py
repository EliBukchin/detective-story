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
                    "duration": 2,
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
