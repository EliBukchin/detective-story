from typing import Dict, List

from game.types import Topic

import logging

logger = logging.getLogger()


class Dialogue:
    def __init__(self):
        self.tree = {}
        self.history = set()

    def init(self, responses: List[object], all_topics: Dict[str, Topic]):
        for r in responses:
            triggers = r.get("trigger")
            text = r["text"]
            topics = []
            if triggers:
                for t in triggers:
                    if t not in all_topics and t != 'START':
                        logger.error(f"Missing topic '{t}'")
                        raise Exception(f"Missing Topic '{t}'")
                    topics.append(t)
            self.tree[tuple(sorted(topics))] = text if isinstance(text,list) else [text]
        if () not in self.tree:
            self.tree[()] = "Come again?"

    def ask(self, topics: List[str]) -> str:
        key = tuple(sorted(topics))
        if key in self.tree:
            self.history.union(topics)
            return self.tree[key]
        return self.tree[()]
