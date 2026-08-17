import asyncio  # type: ignore
from time import monotonic
from datetime import datetime, timedelta
from typing import AsyncGenerator, Callable, Dict, List
from game.character import Character
from game.types import GameEffect, GameEffectType, InteractableType, Interactable

import yaml

from game.item import Item

TIME_MIN_PER_SEC = 0.2


class Game:
    def __init__(self, detective_name: str):
        self.people: Dict[str, Character] = {}
        self.general_knowledge: str = (
            f"The questioning detective's name is: {detective_name}"
        )
        self.solution: str = "42"
        self.interacting_with: Interactable | None
        self.items: dict[str, Item] = {}
        self.start_time = monotonic()
        self.level_start_time = datetime(1980, 1, 1)
        self.game_time = self.level_start_time
        self.event_subscribers: List[
            Callable[[Interactable, Interactable, GameEffect], None]
        ] = []

    def subscribe_to_events(
        self, handler: Callable[[Interactable, Interactable, GameEffect], None]
    ):
        if handler not in self.event_subscribers:
            self.event_subscribers.append(handler)

    def unsubscribe_from_events(
        self, handler: Callable[[Interactable, Interactable, GameEffect], None]
    ):
        if handler in self.event_subscribers:
            self.event_subscribers.remove(handler)

    def update(self):
        minutes = int((monotonic() - self.start_time) * TIME_MIN_PER_SEC)
        self.game_time = self.level_start_time + timedelta(minutes=minutes)
        for key, ch in self.people.items():
            src = Interactable(key, InteractableType.PERSON)
            for e in ch.update(self.game_time):
                for target in e.effects:
                    if (
                        target.type == InteractableType.PERSON
                        and target.key in self.people
                    ):
                        self.people[target.key].add_event(src, e.effects[target])
                    for sub in self.event_subscribers:
                        sub(src, target, e.effects[target])
                e.fired = True

        click_s = self.game_time.strftime("%a, %b %d ,%H:%M")
        inter = Interactable("game", InteractableType.SYSTEM)
        for sub in self.event_subscribers:
            sub(inter, inter, GameEffect(GameEffectType.TIME, click_s, None))

    def load_level(self, level_id: str) -> bool:
        with open(f"data/{level_id}.yaml") as f:
            level_data = yaml.safe_load(f)

        self.general_knowledge: str = level_data["general"]["knowledge"]
        self.solution: str = level_data["general"]["solution"]

        self.level_start_time = datetime.strptime(
            level_data["general"]["start_time"], "%Y-%m-%d %H:%M"
        )

        names: Dict[str, str] = {}
        for key, ch in level_data["characters"].items():
            names[key] = ch["name"]

        self.people = {}
        for key, ch in level_data["characters"].items():
            self.people[key] = Character(
                key, self.general_knowledge, names, self.level_start_time, ch
            )

        for key, item in level_data["items"].items():
            try:
                self.items[key] = Item(
                    item["name"],
                    item["found_at"],
                    item["properties"],
                    self.general_knowledge + "\n" + self.solution,
                )
            except:
                print(f"Failed to Load item: {key}")

        self.talking_to = None
        self.introduction = level_data["general"]["introduction"]

        return True

    def get_items(self) -> dict[str, str]:
        return dict([(k, self.items[k].name) for k in self.items])

    def format_person(self, key: str) -> str:
        if key not in self.people:
            raise Exception("No such person!")
        return f"{self.people[key].name}, {self.people[key].description}"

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

    async def interact(self, question: str) -> AsyncGenerator[str, None]:
        if self.interacting_with:
            if self.interacting_with.type == InteractableType.PERSON:
                async for part in self.people[self.interacting_with.key].speak(
                    question
                ):
                    yield part
            elif self.interacting_with.type == InteractableType.ITEM:
                async for part in self.items[self.interacting_with.key].interact(
                    question
                ):
                    yield part
