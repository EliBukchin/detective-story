from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List, Tuple, Dict

class InteractableType(Enum):
    PERSON = 0
    ITEM = 1

@dataclass
class Interactable:
    key: str
    type: InteractableType

    def __hash__(self) -> int:
        return hash(self.key + "__" + str(self.type))

@dataclass
class GameEffect:
    content: str
    entry: str | None

@dataclass
class GameEvent:
    time: datetime
    source: Interactable
    effects: Dict[Interactable,GameEffect]
    fired: bool = False