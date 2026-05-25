import asyncio
from dataclasses import dataclass
from time import monotonic
from datetime import datetime, timedelta
from typing import AsyncGenerator, Dict, Tuple
from game.character import Character

import yaml

TIME_MIN_PER_SEC = 1


@dataclass
class Event:
    time: float
    message: str
    source: str
    knowledge: str


class Game:
    def __init__(self, detective_name: str):
        self.people: Dict[str, Character] = {}
        self.general_knowledge: str = (
            f"The questioning detective's name is: {detective_name}"
        )
        self.solution: str = "42"
        self.talking_to: str | None
        self.events: list[Event] = []
        self.start_time = monotonic()
        self.level_start_time = datetime(1980,1,1)

    def get_time(self) -> str:
        minutes = int((monotonic() - self.start_time) * TIME_MIN_PER_SEC)
        the_time = self.level_start_time + timedelta(minutes=minutes)
        return the_time.strftime('%H:%M')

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
                )

                if "events" in ch:
                    for event in ch["events"]:
                        self.events.append(
                            Event(
                                event["time"], event["message"], key, event["knowledge"]
                            )
                        )

            except:
                print(f"Failed to Load character: {key}")

        self.talking_to = None
        self.introduction = level_data["general"]["introduction"]
        self.events = sorted(self.events, key=lambda x: x.time)

        self.level_start_time = datetime.strptime(level_data['general']['start_time'],'%Y-%m-%d %H:%M')

        return True

    def get_characters(self) -> dict[str, Tuple[str, str]]:
        return dict(
            [
                (k, (self.people[k].name, self.people[k].description))
                for k in self.people
            ]
        )

    def get_talking_to(self) -> str | None:
        return self.talking_to

    def speak_to(self, target: str) -> None:
        if target not in self.people:
            self.talking_to = None
            raise Exception("No such speaker!")
        self.talking_to = target

    LOREM = """Lorem ipsum dolor sit amet, consectetur adipiscing elit.
    Maecenas scelerisque pretium tellus vitae auctor. Aliquam vitae turpis gravida, finibus erat sed, laoreet metus.
    Aenean vel dapibus purus. Phasellus vestibulum nunc vel nunc commodo iaculis.
    Ut ornare neque id nunc tincidunt, sit amet interdum mauris facilisis.
    Integer consequat, lectus sit amet ornare viverra, massa lacus accumsan tortor, non placerat lacus est nec metus.
    Vestibulum felis mi, fermentum at dapibus ut, molestie vel augue.
    Cras scelerisque ut tortor ac ultrices. Nam nec mauris quis odio facilisis scelerisque.
    Nam orci mauris, rutrum id augue sagittis, fringilla facilisis urna. Duis iaculis risus non augue aliquam, vel mollis magna commodo. Etiam et quam quis velit porttitor accumsan id quis est. Cras eget nibh mollis leo tincidunt auctor ac sit amet enim.
    Pellentesque varius ultrices ligula. Ut at fermentum ante."""

    async def talk(self, question: str) -> AsyncGenerator[str, None]:
        if self.talking_to:
            async for part in self.people[self.talking_to].speak(question):
                yield part
