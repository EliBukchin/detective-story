from typing import Dict, Tuple
from game.character import Character

import yaml


class Game:
    def __init__(self, detective_name: str):
        self.people: Dict[str, Character] = {}
        self.general_knowledge: str = (
            f"The questioning detective's name is: {detective_name}"
        )
        self.solution: str = "42"
        self.talking_to: str | None

    def load_level(self, level_id: str) -> bool:
        with open(f"data/{level_id}.yaml") as f:
            level_data = yaml.safe_load(f)

        self.general_knowledge: str = level_data["general"]["knowledge"]
        self.solution: str = level_data["solution"]

        self.people = {}
        for key, ch in level_data["characters"].items():
            try:
                self.people[key] = Character(
                    ch["name"],
                    ch["description"],
                    self.general_knowledge,
                    ch["pov"],
                )
            except:
                print(f"Failed to Load character: {key}")

        self.talking_to = level_data["setup"]["initial_conversation"]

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

    def talk(self, question: str) -> str:
        if self.talking_to:
            return self.people[self.talking_to].speak(question)
        return ""
