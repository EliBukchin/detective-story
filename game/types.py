from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class TopicType(Enum):
    OTHER = 0
    PERSON = 1
    ITEM = 2
    EVENT = 3


@dataclass(frozen=True)
class Topic:
    title: str
    icon: Optional[str]
    type: TopicType


@dataclass
class ConditionalResponse:
    discussed_topics: List[Topic]
    response: str


@dataclass
class Scratchpad:
    topics: List[Topic] = field(default_factory=list)


class CharacterDirection(Enum):
    UP = 0
    LEFT = 1
    DOWN = 2
    RIGHT = 3


class CharacterLocomotion(Enum):
    IDLE = 0
    WALKNIG = 1
    RUNNING = 2
