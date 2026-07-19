import asyncio  # type: ignore
from dataclasses import dataclass
from time import monotonic
from datetime import datetime, timedelta
from typing import AsyncGenerator, Dict, Tuple
from game.character import Character
from enum import Enum

import yaml

from game.item import Item

TIME_MIN_PER_SEC = 0.2


class InteractableType(Enum):
    PERSON = 1
    ITEM = 2


@dataclass
class Event:
    time: datetime
    message: str
    source: Tuple[str, InteractableType]
    knowledge: str
    has_fired: bool = False


class Game:
    def __init__(self, detective_name: str):
        self.people: Dict[str, Character] = {}
        self.general_knowledge: str = (
            f"The questioning detective's name is: {detective_name}"
        )
        self.solution: str = "42"
        self.interacting_with: Tuple[str, InteractableType] | None
        self.events: list[Event] = []
        self.items: dict[str, Item] = {}
        self.start_time = monotonic()
        self.level_start_time = datetime(1980, 1, 1)
        self.game_time = self.level_start_time

    def update(self) -> Tuple[str, list[Event]]:
        minutes = int((monotonic() - self.start_time) * TIME_MIN_PER_SEC)
        self.game_time = self.level_start_time + timedelta(minutes=minutes)
        events = list(
            filter(lambda x: x.time < self.game_time and not x.has_fired, self.events)
        )
        for e in events:
            if e.source[1] == InteractableType.PERSON:
                if e.source[0] in self.people:
                    self.people[e.source[0]].add_knowledge(
                        f"At: {e.time.strftime('%a, %b %d ,%H:%M')}, you learned: {e.knowledge}"
                    )
            # TODO: add events for items?
            e.has_fired = True
        return self.game_time.strftime("%a, %b %d ,%H:%M"), events

    def load_level(self, level_id: str) -> bool:
        with open(f"data/{level_id}.yaml") as f:
            level_data = yaml.safe_load(f)

        self.general_knowledge: str = level_data["general"]["knowledge"]
        self.solution: str = level_data["general"]["solution"]

        self.people = {}
        for key, ch in level_data["characters"].items():
            try:
                self.people[key] = Character(
                    ch["name"],
                    ch["description"],
                    self.general_knowledge,
                    ch["pov"],
                    ch.get("knows", []),
                )

                if "events" in ch:
                    for event in ch["events"]:
                        event_time = datetime.strptime(event["time"], "%Y-%m-%d %H:%M")
                        self.events.append(
                            Event(
                                event_time,
                                event["message"],
                                (key, InteractableType.PERSON),
                                event["knowledge"],
                            )
                        )

            except:
                print(f"Failed to Load character: {key}")

        for key, item in level_data["items"].items():
            try:
                self.items[key] = Item(
                    item["name"], item["found_at"], item["properties"], self.general_knowledge + "\n" + self.solution
                )
            except:
                print(f"Failed to Load item: {key}")

        self.talking_to = None
        self.introduction = level_data["general"]["introduction"]
        self.events = sorted(self.events, key=lambda x: x.time)

        self.level_start_time = datetime.strptime(
            level_data["general"]["start_time"], "%Y-%m-%d %H:%M"
        )

        return True

    def get_characters(self) -> dict[str, Tuple[str, str]]:
        return dict(
            [
                (k, (self.people[k].name, self.people[k].description))
                for k in self.people
            ]
        )

    def get_items(self) -> dict[str, str]:
        return dict([(k, self.items[k].name) for k in self.items])

    def format_person(self, key: str) -> str:
        if key not in self.people:
            raise Exception("No such person!")
        return f"{self.people[key].name}, {self.people[key].description}"

    def get_interacting_with(self) -> Tuple[str, InteractableType] | None:
        return self.interacting_with

    def speak_to(self, target: str) -> None:
        if target not in self.people:
            self.interacting_with = None
            raise Exception("No such speaker!")
        self.interacting_with = (target, InteractableType.PERSON)

    def inspect_item(self, target: str) -> None:
        if target not in self.items:
            self.interacting_with = None
            raise Exception("No such item!")
        self.interacting_with = (target, InteractableType.ITEM)

    async def interact(self, question: str) -> AsyncGenerator[str, None]:
        if self.interacting_with:
            if self.interacting_with[1] == InteractableType.PERSON:
                async for part in self.people[self.interacting_with[0]].speak(question):
                    yield part
            elif self.interacting_with[1] == InteractableType.ITEM:
                async for part in self.items[self.interacting_with[0]].interact(
                    question
                ):
                    yield part
