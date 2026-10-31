from datetime import datetime
from typing import AsyncGenerator, Callable, Dict, List, Optional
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

ITEM_PROMPT = """You are the sensory inner voice of a detective inspecting physical evidence. 

STRICT OUTPUT FORMAT RULES:
1. Output MUST be 1 to 2 sentences maximum (STRICT LIMIT: under 25 words).
2. End your output immediately after 1-2 sensory details. Do NOT summarize or add concluding thoughts.
3. NEVER answer questions, state final conclusions, identify culprits, or solve the mystery.

CONTENT GUIDELINES:
- Focus exclusively on immediate, tangible sensory data: texture, weight, wear patterns, residue, serial numbers, smudges, smell, or temperature.
- Describe physical close-up observations only as the item is examined or manipulated.
- Leave room for the detective to ask follow-up questions.
- Keep observations strictly consistent with the item's physical properties."""

SUMMARY_PROMPT = """
You are a summary tool for a detective. your role is to go over an inspection of an item and summarise it.
Create a short (up to 3 sentences) list of points representing interesting knowledge gained from this inspection.
response as a short internal monologue, be factual.
refine the previous summay if presented.
ONLY summarize knowledge from the inspection, be very very short! just a few facts.
Do note use titles or formatting.
"""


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
        sanitize: Callable[[str], str],
    ):
        self.key = key
        self.name = name
        self.found_at = found_at
        self.properties = properties
        self.world_knowledge = world_knowledge
        self.chat_history: List[tuple[str, str, str]] = []
        self.has_unread = False
        self.prev_summary: Optional[str] = None
        self.messages = [
            {"role": "system", "content": ITEM_PROMPT},
            {
                "role": "assistant",
                "content": f"This is the general knowledge about the environment that this object is from: {world_knowledge}.",
            },
            {
                "role": "assistant",
                "content": sanitize(f"This is a small description on the object:\n- name: {name}\n- found at: {found_at}\n- description: {properties}"),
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
                {"role": "assistant", "content": "New finding: " + event.content}
            )
            self.has_unread = True

    async def summary(self, model: str) -> Optional[str]:
        messages: List[Dict[str, str]] = []
        messages.append({"role": "system", "content": SUMMARY_PROMPT})

        if self.prev_summary:
            messages.append(
                {
                    "role": "assistant",
                    "content": f"Previous summary: {self.prev_summary}",
                }
            )
        messages.extend(
            [m for m in self.messages if m.get("role") in ["user", "assistant"]]
        )
        result = await ollama.AsyncClient().chat(  # type: ignore
            model=model,
            messages=messages,
            # think="medium",
            keep_alive="30m",
            options={"temperature": 0.2},
        )
        self.prev_summary = result.message.content
        return result.message.content

    def __repr__(self) -> str:
        return self.name
