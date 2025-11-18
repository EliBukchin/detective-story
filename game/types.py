from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Set


class TopicType(Enum):
    OTHER = 0
    PERSON = 1
    ITEM = 2
    EVENT = 3


@dataclass(frozen=True)
class Topic:
    key: str
    title: str
    tooltip: str
    icon: Optional[str]
    type: TopicType


@dataclass
class ConditionalResponse:
    discussed_topics: List[Topic]
    response: str


class CharacterDirection(Enum):
    UP = 0
    LEFT = 1
    DOWN = 2
    RIGHT = 3


class CharacterLocomotion(Enum):
    IDLE = 0
    WALKNIG = 1
    RUNNING = 2
