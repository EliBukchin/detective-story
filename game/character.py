from typing import AsyncGenerator

import ollama

CHAR_PROMPT = """You are a character in a Detective game, you are talking to the lead detective on the case.
output only speach and only relevant information.
do not give extra information unless explicitly asked. Be very short and to the point. remember you play as a character being interrogated"""
MODEL = "gemma4:e2b"


class Character:
    def __init__(
        self,
        name: str,
        description: str,
        general_knowledge: str,
        pov: str,
        knows: list[str] = [],
    ):
        self.name = name
        self.description = description
        self.general_knowledge = general_knowledge
        self.pov = pov
        self.messages = [
            {"role": "system", "content": CHAR_PROMPT},
            {"role": "system", "content": f"This is you: {name},{description}."},
            {
                "role": "system",
                "content": f"This is what you generaly know: {general_knowledge}",
            },
        ]

        if len(knows) > 0:
            self.messages.append(
                {
                    "role": "system",
                    "content": f"These are the people you know: {'\n'.join(knows)}",
                }
            )

        self.messages.append(
            {
                "role": "system",
                "content": f"This is your point of view of the events: {pov}",
            }
        )

    async def speak(self, statement: str) -> AsyncGenerator[str, None]:
        self.messages.append({"role": "user", "content": statement})
        entire_msg = ""
        async for part in await ollama.AsyncClient().chat( # type: ignore
            model=MODEL,
            messages=self.messages,
            think="medium",
            stream=True,
            keep_alive="30m",
        ):
            m = part["message"]["content"]
            if len(m) > 0:
                entire_msg += m
                yield m

        self.messages.append({"role": "assistant", "content": entire_msg})

    def add_knowledge(self, knowledge: str):
        self.messages.append(
            {"role": "system", "content": "New knowledge: " + knowledge}
        )

    def __repr__(self) -> str:
        return f"{self.name},{self.description}."
