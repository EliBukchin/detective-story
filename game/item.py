from datetime import datetime
from typing import AsyncGenerator, List, Optional
from pydantic import BaseModel

import ollama

from game.game_types import (
    INTERACTION_INDICATOR,
    ME_COLOR,
    ME_INDICATOR,
    RESPONSE_COLOR,
    GameEffectType,
    GameEvent,
)

ITEM_PROMPT = """You are the analytical inner voice of a detective closely inspecting physical evidence.
- Respond with sensory descriptions and close-up observations resulting from the detective's inspection or physical interaction with the item.
- Focus strictly on tangible physical details: condition, wear, markings, text, serial numbers, timestamps, residue, textures, or subtle physical clues.
- Do not state final conclusions, identify the culprit, or make speculative leaps beyond what is physically visible.
- Remain consistent with the object's established properties and known background lore without contradiction."""


class ItemDataBlock(BaseModel):
    messages: list[dict[str, str]]
    history: List[tuple[str, str, str]]
    has_new_info: bool


class Item:
    def __init__(
        self,
        key: str,
        name: str,
        found_at: str,
        properties: str,
        world_knowledge: str,
    ):
        self.key = key
        self.name = name
        self.found_at = found_at
        self.properties = properties
        self.world_knowledge = world_knowledge
        self.chat_history: List[tuple[str, str, str]] = []
        self.has_unread = False
        self.messages = [
            {"role": "system", "content": ITEM_PROMPT},
            {
                "role": "system",
                "content": f"This is the general knowledge about the environment that this object is from: {world_knowledge}.",
            },
            {
                "role": "system",
                "content": f"This is a small description on the object:\n- name: {name}\n- found at: {found_at}\n- description: {properties}",
            },
        ]

    async def interact(self, statement: str, model: str) -> AsyncGenerator[str, None]:
        self.has_unread = False
        yield f"[{ME_COLOR}]{ME_INDICATOR}[/{ME_COLOR}] {statement}\n[{RESPONSE_COLOR}]{INTERACTION_INDICATOR}[/{RESPONSE_COLOR}] "
        self.messages.append({"role": "user", "content": statement})
        entire_msg = ""
        async for part in await ollama.AsyncClient().chat(  # type: ignore
            model=model,
            messages=self.messages,
            # think="medium",
            stream=True,
            keep_alive="30m",
            options={"temperature": 0.2},
        ):
            m = part["message"]["content"]
            if len(m) > 0:
                entire_msg += m
                yield m

        self.messages.append({"role": "assistant", "content": entire_msg})
        self.chat_history.append((ME_INDICATOR, ME_COLOR, statement))
        self.chat_history.append((INTERACTION_INDICATOR, RESPONSE_COLOR, entire_msg))

    def serialize(self) -> ItemDataBlock:
        return ItemDataBlock(
            messages=self.messages,
            history=self.chat_history,
            has_new_info=self.has_unread,
        )

    def deserialize(self, data: ItemDataBlock) -> Optional[str]:
        self.messages = data.messages
        self.chat_history = data.history
        self.has_unread = data.has_new_info
        return None

    def update(self, _: datetime) -> List[GameEvent]:
        return []

    def add_event(self, event: GameEvent):
        if (
            event.affected_item == self.key
            and event.effect_type == GameEffectType.NEW_INFO
        ):
            self.messages.append(
                {"role": "system", "content": "New finding: " + event.content}
            )
            self.has_unread = True

    def __repr__(self) -> str:
        return self.name
