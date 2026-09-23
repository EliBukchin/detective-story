from dataclasses import dataclass
from typing import AsyncGenerator, Dict, List, Optional
from datetime import datetime
import ollama

from pydantic import BaseModel

from game.level import CharacterModel
from game.game_types import (
    EVENT_COLOR,
    ME_COLOR,
    ME_INDICATOR,
    RESPONSE_COLOR,
    GameEvent,
    Interactable,
    GameEffect,
    InteractableType,
    GameEffectType,
)
from game.tts import TTS

CHAR_PROMPT = """IMPORTANT!
- Stay strictly in character at all times, reflecting your personality, background, emotional state, and personal stakes.
- Output only spoken dialogue. Do not include meta commentary, stage directions, or narration in asterisks.
- Respond concisely, naturally, and directly to what was asked. Do not volunteer unsolicited confessions or unprompted details.
- If you are guilty or concealing a secret, protect your alibi and deflect suspicion as a real person would; if innocent, speak truthfully while guarding personal or embarrassing matters.
- Unless specifically asked for exact timestamps or a precise schedule, refer to times naturally (e.g., 'earlier this morning', 'around noon', 'shortly before the meeting') rather than reciting exact clock times."""


class CharacterDataBlock(BaseModel):
    events: list[bool]
    history: List[tuple[str, str, str]]
    has_unread: bool
    messages: list[dict[str, str]]


@dataclass
class TimelineItem:
    time: datetime
    action: str
    thought: str


class Character:
    def __init__(
        self,
        key: str,
        general_knowledge: str,
        character_names: Dict[str, str],
        initial_time: datetime,
        tts: TTS,
        data: CharacterModel,
    ):
        self.name = data.name
        self.key = key
        self.description = data.description
        self.general_knowledge = general_knowledge
        self.events: List[GameEvent] = []
        self.chat_history: List[tuple[str, str, str]] = []
        self.has_unread = False
        self.speaker_id = tts.find_speaker(data.voice_tone)
        self.messages = [
            {
                "role": "system",
                "content": "You are a character in a detective mystery game being questioned by the lead detective.",
            },
            {
                "role": "system",
                "content": f"This is you: {self.name},{self.description}.",
            },
            {
                "role": "system",
                "content": f"This is what you generally know: {general_knowledge}",
            },
        ]

        self.messages.append(
            {
                "role": "system",
                "content": f"This is your inner voice: {data.inner_voice}",
            }
        )

        if data.relationships is not None:
            self.messages.append(
                {
                    "role": "system",
                    "content": f"These are your relationships with other people:\n{'\n'.join([ f"- {character_names[k]}: {r.known_facts} (Thoughts: { r.attitude})" for k,r in data.relationships.items() ])}",
                }
            )

        self.timeline = sorted(
            [
                TimelineItem(
                    datetime.strptime(e.time, "%Y-%m-%d %H:%M"),
                    e.action,
                    e.thought,
                )
                for e in data.timeline
            ],
            key=lambda x: x.time,
        )
        for e in self.timeline:
            if e.time <= initial_time:
                self.messages.append(
                    {
                        "role": "system",
                        "content": f"Event at{e.time.strftime('%H:%M')}: {e.action} (Thoughts: {e.thought})",
                    }
                )
            else:
                self.events.append(
                    GameEvent(
                        e.time,
                        Interactable(self.key, InteractableType.PERSON),
                        {
                            Interactable(self.key, InteractableType.PERSON): GameEffect(
                                GameEffectType.NEW_INFO,
                                f"{e.action} (Thoughts: {e.thought})",
                                None,
                            )
                        },
                    )
                )

        if data.events:
            for event in data.events:
                event_time = datetime.strptime(event.time, "%Y-%m-%d %H:%M")
                src = Interactable(key, InteractableType.PERSON)
                self.events.append(
                    GameEvent(
                        event_time,
                        src,
                        dict(
                            [
                                (
                                    Interactable(dst, InteractableType.PERSON),
                                    GameEffect(
                                        GameEffectType.NEW_INFO,
                                        ev.content,
                                        ev.entry,
                                    ),
                                )
                                for dst, ev in event.effects.items()
                            ]
                        ),
                    )
                )
        self.events = sorted(self.events, key=lambda x: x.time)

        if data.knowledge:
            self.messages.append(
                {"role": "system", "content": "knowledge: " + data.knowledge}
            )

        self.messages.append({"role": "system", "content": CHAR_PROMPT})

    async def speak(self, statement: str, model: str) -> AsyncGenerator[str, None]:
        yield f"[{ME_COLOR}]{ME_INDICATOR}[/{ME_COLOR}] {statement}\n[{RESPONSE_COLOR}]{self.name}[/{RESPONSE_COLOR}] "
        yield '<<<START>>>'
        self.messages.append({"role": "user", "content": statement})
        self.has_unread = False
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
        self.chat_history.append((self.name, RESPONSE_COLOR, entire_msg))

    def update(self, time: datetime) -> List[GameEvent]:
        result: List[GameEvent] = []
        for e in self.events:
            if e.time < time and not e.fired:
                result.append(e)
        return result

    def add_event(self, src: Interactable, effect: GameEffect):
        if src.key == self.key:
            self.messages.append(
                {"role": "system", "content": "New knowledge: " + effect.content}
            )
            if effect.entry:
                self.chat_history.append((self.name, EVENT_COLOR, effect.entry))
                self.has_unread = True

    def serialize(self) -> CharacterDataBlock:
        return CharacterDataBlock(
            events=[e.fired for e in self.events],
            history=self.chat_history,
            has_unread=self.has_unread,
            messages=self.messages,
        )

    def deserialize(self, data: CharacterDataBlock) -> Optional[str]:
        if len(self.events) != len(data.events):
            return "Event lengths don't match!"
        for idx, fired in enumerate(data.events):
            self.events[idx].fired = fired
        self.chat_history = data.history
        self.has_unread = data.has_unread
        self.messages = data.messages
        return None

    def __repr__(self) -> str:
        return f"{self.name},{self.description}."
