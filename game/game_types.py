from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable, List, Optional

from pydantic import BaseModel, Field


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
class GameEvent:
    time: datetime
    source: Interactable
    effect_type: GameEffectType
    content: str
    entry: Optional[str]
    affected_item: Optional[str] = None
    fired: bool = False


ME_COLOR = "bold red"
RESPONSE_COLOR = "bold green"
EVENT_COLOR = "yellow"
ME_INDICATOR = "You"
INTERACTION_INDICATOR = "  ->"

class SpeakerTone(BaseModel):
    pitch_weight: float = Field(
        default=-1,
        description="Pitch & Weight (0.0 = Lightest/Thinnest -> 1.0 = Deepest/Thickest)",
    )
    texture: float = Field(
        default=-1,
        description="Acoustic Texture (0.0 = Sharp/Pristine -> 1.0 = Heavily Frictioned)",
    )
    legibility: float = Field(
        default=-1,
        description="Legibility (0.0 = Crisp/Clear -> 1.0 = Muffled)",
    )
    dynamics: float = Field(
        default=-1,
        description="Energy & Dynamics (0.0 = Subdued -> 1.0 = Explosive/High Intensity)",
    )
    emotion: float = Field(
        default=-1,
        description="Emotional Valence (0.0 = Somber/Dark, 0.3 = Calm, -> 1.0 = Upbeat/Bright)",
    )
    demeanor: float = Field(
        default=-1,
        description="Interpersonal Demeanor (0.0 = Strict/Harsh -> 1.0 = Highly Warm/Nurturing)",
    )
    cadance: float = Field(
        default=-1,
        description="Speech Cadence (0.0 = Broken/Halting -> 1.0 = Seamlessly Fluent)",
    )
    intellect: float = Field(
        default=-1,
        description="Intellect & Sophistication (0.0 = Casual/Unrefined -> 1.0 = Refined/Intellectual)",
    )
    tension: float = Field(
        default=-1,
        description="Somatic Tension & State (0.0 = Soft/Weak -> 1.0 = Highly Tensed/Rigid)",
    )
    age: float = Field(
        description="Perceived Age (0.0 = Very Young -> 1.0 = Elderly/Old)",
    )
    gender: float = Field(
        description="Gender Spectrum (0.0 = Strongly Feminine -> 1.0 = Strongly Masculine)",
    )
    style: float = Field(
        default=-1,
        description="Stylistic Affect & Expression (0.0 = Sweet -> 1.0 = Sexy)",
    )


class Progress:
    def __init__(self, callback : Callable[[str], None]) -> None:
        self.chain : List[str] = []
        self.func = callback

    def post(self, msg: str):
        full = ':'.join(self.chain) + " > " + msg
        self.func(full)

    def push(self, sub: str):
        self.chain.append(sub)

    def pop(self):
        if len(self.chain) > 0:
            self.chain = self.chain[:-1]