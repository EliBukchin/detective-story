from typing import AsyncGenerator

import ollama

from game.config import ITEM_MODEL

ITEM_PROMPT = """
You are an interface used to interact with items in a detective game, your purpose is to describe interactions with an object.
output only description regarding interaction with the object.
provide no explanations, events, guesses or deductions.
you may 'fill in the gaps' but be persistant and make sure the fabricated details fit the general knowledge and previos interactions."""


class Item:
    def __init__(self, name: str, found_at: str, properties: str, world_knowledge: str):
        self.name = name
        self.found_at = found_at
        self.properties = properties
        self.world_knowledge = world_knowledge
        self.messages = [
            {"role": "system", "content": ITEM_PROMPT},
            {
                "role": "system",
                "content": f"This is the general knowledge about the environment that this object is from: {world_knowledge}.",
            },
            {
                "role": "system",
                "content": f"This is a small description on the object:\n- name: {name}\n- description: {properties}",
            },
        ]

    async def interact(self, statement: str) -> AsyncGenerator[str, None]:
        self.messages.append({"role": "user", "content": statement})
        entire_msg = ""
        async for part in await ollama.AsyncClient().chat(  # type: ignore
            model=ITEM_MODEL,
            messages=self.messages,
            # think="medium",
            stream=True,
            keep_alive="30m",
        ):
            m = part["message"]["content"]
            if len(m) > 0:
                entire_msg += m
                yield m

        self.messages.append({"role": "assistant", "content": entire_msg})

    def __repr__(self) -> str:
        return self.name
