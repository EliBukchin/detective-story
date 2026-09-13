from typing import Dict, List, Optional
from pydantic import BaseModel


# --- General Information ---

class GeneralInfo(BaseModel):
    start_time: str
    knowledge: str
    solution: str
    introduction: str


# --- Character Sub-Models ---

class RelationshipModel(BaseModel):
    attitude: str
    known_facts: str


class TimelineEntry(BaseModel):
    time: str
    action: str
    thought: str


class EventContent(BaseModel):
    entry: Optional[str]
    content: str


class CharacterEvent(BaseModel):
    time: str
    effects: Dict[str, EventContent]


class CharacterModel(BaseModel):
    name: str
    description: str
    relationships: Optional[Dict[str, RelationshipModel]] = None
    inner_voice: str
    timeline: List[TimelineEntry]
    knowledge: Optional[str] = None
    events: Optional[List[CharacterEvent]] = None


# --- Item Model ---

class ItemModel(BaseModel):
    name: str
    found_at: str
    properties: str


# --- Root Case Model ---

class CaseModel(BaseModel):
    general: GeneralInfo
    characters: Dict[str, CharacterModel]
    items: Dict[str, ItemModel]