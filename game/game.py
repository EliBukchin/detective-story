import asyncio  # type: ignore
from time import monotonic
from datetime import datetime, timedelta
from typing import AsyncGenerator, Callable, Dict, List, Optional
from pydantic import BaseModel, Field, ValidationError
from game.level import ScenarioModel
from game.game_types import (
    GameEffectType,
    GameEvent,
    InteractableType,
    Interactable,
)
from game.character import Character, CharacterDataBlock
from game.item import Item, ItemDataBlock

import ollama

from game.settings import Settings
from game.tts import TTS

GAME_SEC_PER_REAL_SEC = 20

JUDGE_PROMPT = """You are an impartial judge evaluating a detective's final accusation against the canonical case solution.
- Determine whether the detective has correctly identified: (1) the true perpetrator, (2) their actual motive, and (3) the correct method or lethal mechanism of the crime.
- Set 'is_correct' to true ONLY if all key elements (perpetrator, motive, and method) are fundamentally accurate; otherwise false.
- Provide concise, constructive reasoning in 'reasoning'. Detail what parts of the accusation are accurate and what critical elements were missed, mistaken, or unsupported by evidence.
- Use the true solution and character timelines as reference truth, but do not directly quote secret solution text verbatim if the detective got it wrong."""


class SavedGame(BaseModel):
    name: str
    file_name: str


class SavedGamesBlock(BaseModel):
    slots: list[Optional[SavedGame]]


class GameDataBlock(BaseModel):
    people: dict[str, CharacterDataBlock]
    items: dict[str, ItemDataBlock]
    game_time: str
    name: str
    level: str


class Judgement(BaseModel):
    reasoning: str = Field(
        description="Detailed evaluation explaining why the accusation is correct or incorrect based on the true solution and character timelines."
    )
    is_correct: bool = Field(
        description="True if the detective correctly identified the perpetrator, motive, and method; False otherwise."
    )


class Game:
    def __init__(self, slot: SavedGame, settings: Settings):
        self.people: Dict[str, Character] = {}
        self.common_knowledge: str = ""
        self.solution: str = "42"
        self.interacting_with: Interactable | None
        self.items: dict[str, Item] = {}
        self.last_frame_time = monotonic()
        self.level_start_time = datetime(1980, 1, 1)
        self.game_time = self.level_start_time
        self.event_subscribers: List[Callable[[GameEvent], None]] = []
        self.level_id = ""
        self.name = ""
        self.slot = slot
        self.settings = settings
        self.sanitation_dict: Dict[str, str] = {}
        self.notes: str = ""

    def subscribe_to_events(self, handler: Callable[[GameEvent], None]):
        if handler not in self.event_subscribers:
            self.event_subscribers.append(handler)

    def unsubscribe_from_events(self, handler: Callable[[GameEvent], None]):
        if handler in self.event_subscribers:
            self.event_subscribers.remove(handler)

    def update(self, paused: bool = False):
        now = monotonic()
        if not paused:
            seconds = int((now - self.last_frame_time) * GAME_SEC_PER_REAL_SEC)
            self.game_time += timedelta(seconds=seconds)
            for ch in self.people.values():
                for e in ch.update(self.game_time):
                    ch.add_event(e)
                    if e.affected_item and e.affected_item in self.items:
                        self.items[e.affected_item].add_event(e)
                    for sub in self.event_subscribers:
                        sub(e)
                    e.fired = True
            for it in self.items.values():
                for e in it.update(self.game_time):
                    it.add_event(e)
                    for sub in self.event_subscribers:
                        sub(e)
                    e.fired = True

            click_s = self.game_time.strftime("%a, %b %d ,%H:%M")
            inter = Interactable("game", InteractableType.SYSTEM)
            for sub in self.event_subscribers:
                sub(
                    GameEvent(self.game_time, inter, GameEffectType.TIME, click_s, None)
                )
        self.last_frame_time = now

    def _load_level(self, level_id: str, tts: TTS) -> Optional[str]:
        with open(f"data/levels/{level_id}.json", encoding="utf-8") as f:
            data = f.read()
            try:
                level_data = ScenarioModel.model_validate_json(data, by_name=True)
            except ValidationError as e:
                raise ValueError(
                    f"Failed to load case: {e.error_count()} validation errors"
                )

        self.common_knowledge: str = level_data.general.common_knowledge
        self.solution: str = level_data.general.solution

        self.level_start_time = datetime.strptime(
            level_data.general.investigation_start_time, "%Y-%m-%d %H:%M"
        )
        self.game_time = self.level_start_time

        for key, ch in level_data.characters.items():
            self.sanitation_dict[key] = ch.name

        for key, it in level_data.items.items():
            self.sanitation_dict[key] = it.name

        self.people = {}
        for key, ch in level_data.characters.items():
            self.people[key] = Character(
                key,
                self.common_knowledge,
                self.sanitize,
                self.level_start_time,
                tts,
                ch,
            )

        for key, item in level_data.items.items():
            try:
                self.items[key] = Item(
                    key,
                    item.name,
                    item.found_at,
                    item.properties,
                    self.common_knowledge + "\n" + self.solution,
                    self.sanitize,
                )
            except:
                return f"Failed to Load item: {key}"

        self.talking_to = None
        self.introduction = level_data.general.introduction
        self.level_id = level_id
        self.name = level_data.general.title

        return None

    def format_person(self, key: str) -> str:
        if key not in self.people:
            raise Exception("No such person!")
        return f"{self.people[key].name}, {self.people[key].label}"

    def get_interacting_with(self) -> Interactable | None:
        return self.interacting_with

    def speak_to(self, target: str) -> None:
        if target not in self.people:
            self.interacting_with = None
            raise Exception("No such speaker!")
        self.interacting_with = Interactable(target, InteractableType.PERSON)

    def inspect_item(self, target: str) -> None:
        if target not in self.items:
            self.interacting_with = None
            raise Exception("No such item!")
        self.interacting_with = Interactable(target, InteractableType.ITEM)

    async def interact(self, question: str | bytes) -> AsyncGenerator[str, None]:
        if self.interacting_with:
            if self.interacting_with.type == InteractableType.PERSON:
                async for part in self.people[self.interacting_with.key].speak(
                    question,
                    self.settings.preffered_model,
                ):
                    yield part
            elif self.interacting_with.type == InteractableType.ITEM:
                async for part in self.items[self.interacting_with.key].interact(
                    question,
                    self.settings.preffered_model,
                ):
                    yield part
            yield "\n\n"

    async def interaction_summary(self) -> str:
        if self.interacting_with:
            if self.interacting_with.type == InteractableType.PERSON:
                return (
                    await self.people[self.interacting_with.key].summary(
                        self.settings.preffered_model
                    )
                    or ""
                )
            elif self.interacting_with.type == InteractableType.ITEM:
                return (
                    await self.items[self.interacting_with.key].summary(
                        self.settings.preffered_model
                    )
                    or ""
                )
        return ""

    def new_game(self, level_id: str, tts: TTS) -> Optional[str]:
        err = self._load_level(level_id, tts)
        if err:
            return err
        self.save_game()
        return None

    def load_game(self, tts: TTS) -> Optional[str]:
        with open(self.slot.file_name, encoding="utf-8") as f:
            raw_data = f.read()
            try:
                data = GameDataBlock.model_validate_json(raw_data)
            except:
                return "Corrupt savegame file!"
            if len(data.level) == 0:
                return "No level is save game"

            err = self._load_level(data.level, tts)
            if err:
                return err

            self.game_time = self.game_time.strptime(
                data.game_time, "%Y-%m-%d %H:%M:%S"
            )

            if self.people.keys() != data.people.keys():
                return "Characters mismatch"

            for key in data.people:
                self.people[key].deserialize(data.people[key])

            if self.items.keys() != data.items.keys():
                return "Characters mismatch"

            for key in data.items:
                self.items[key].deserialize(data.items[key])

        return None

    def save_game(self) -> bool:
        data = GameDataBlock(
            people=dict([(key, self.people[key].serialize()) for key in self.people]),
            items=dict([(key, self.items[key].serialize()) for key in self.items]),
            game_time=self.game_time.strftime("%Y-%m-%d %H:%M:%S"),
            level=self.level_id,
            name=self.name,
        )
        with open(self.slot.file_name, "w", encoding="utf-8") as f:
            f.write(data.model_dump_json())
        return True

    def judge_solution(self, solution: str) -> Judgement:
        timelines = "\n\n".join([f"* {ch.name}\n { '\n'.join([
                f'  - Event at{e.time.strftime("%H:%M")}: {e.action}'
                for e in ch.timeline
            ]) }" for ch in self.people.values()])
        response = ollama.chat(  # type: ignore
            model=self.settings.preffered_model,
            messages=[
                {"role": "system", "content": JUDGE_PROMPT},
                {
                    "role": "assistant",
                    "content": f"This is the correct solution : {self.solution}",
                },
                {
                    "role": "assistant",
                    "content": f"This is the timeline of each suspect :\n{timelines}",
                },
                {
                    "role": "user",
                    "content": solution,
                },
            ],
            think="high",
            keep_alive="30m",
            format=Judgement.model_json_schema(),
            options={"temperature": 0},
        )

        return Judgement.model_validate_json(response["message"]["content"])

    def sanitize(self, text: str) -> str:
        for s in self.sanitation_dict:
            text.replace(s, self.sanitation_dict[s])
        return text
