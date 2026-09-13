from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, Optional

class InteractableType(Enum):
    SYSTEM = 0
    PERSON = 1
    ITEM = 2

class GameEffectType(Enum):
    TIME = 0
    NEW_INFO = 1

@dataclass
class Interactable:
    key: str
    type: InteractableType

    def __hash__(self) -> int:
        return hash(self.key + "__" + str(self.type))

@dataclass
class GameEffect:
    effect_type: GameEffectType
    content: str
    entry: Optional[str]

@dataclass
class GameEvent:
    time: datetime
    source: Interactable
    effects: Dict[Interactable,GameEffect]
    fired: bool = False


ME_COLOR = 'bold red'
RESPONSE_COLOR = 'bold green'
EVENT_COLOR = 'yellow'
ME_INDICATOR = "You"
INTERACTION_INDICATOR = "  ->"