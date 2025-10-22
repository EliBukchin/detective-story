from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class Topic:
    title: str

@dataclass
class Phrase:
    text: str
    topic: Optional[Topic] = None

type Statement = List[Phrase]

@dataclass
class ConditionalResponse:
    discussed_topics : List[Topic]
    responses : List[Statement]

@dataclass
class Person:
    name : str
    logic: Dict[Topic,ConditionalResponse]

@dataclass
class Scratchpad:
    topics : List[Topic] = field(default_factory=list)

@dataclass
class GameState:
    people : List[Person] = field(default_factory=list)
    topics : List[Topic] = field(default_factory=list)
    dialogs : Dict[Tuple[Person,Person],Statement] = field(default_factory=dict)
    scratchpad : Scratchpad = field(default_factory=Scratchpad)
