from dataclasses import dataclass
from typing import AsyncGenerator, Callable, Dict, List, Literal, Optional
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
    InteractableType,
    GameEffectType,
)
from game.tts import TTS
from game.voice2text import transcribe_audio

CHAR_PROMPT = """IMPORTANT!
- Output only spoken dialogue. Do not include meta commentary, stage directions, or narration in asterisks.
- Respond concisely, naturally, and directly to what was asked. Do not volunteer unsolicited confessions or unprompted details.
- If you are guilty or concealing a secret, protect your alibi and deflect suspicion as a real person would; if innocent, speak truthfully while guarding personal or embarrassing matters.
- Unless specifically asked for exact timestamps or a precise schedule, refer to times naturally (e.g., 'earlier this morning', 'around noon', 'shortly before the meeting') rather than reciting exact clock times.
- Stay strictly in character at all times, reflecting your personality, background, emotional state, and personal stakes.
- Avoid answering empty responses, unless in fits your character"""

SUSPECT_SUMMARY_PROMPT = """You are a summary tool for a detective. your role is to go over an interrogation of a suspect by a detective.
Create a short list of points representing interesting knowledge gained from this conversation.
response as an internal monologue, be factual.
refine the previous summay if presented.
ONLY summarize knowledge from the conversation, be very very short! just a few facts.
Do note use formatting.
"""

OFFICIAL_SUMMARY_PROMPT = """You are a summary tool for a detective. your role is to go over abriefing with a specialist by a detective.
Create a short list of points representing interesting knowledge gained from this conversation.
response as an internal monologue, be factual.
refine the previous summay if presented.
ONLY summarize knowledge from the conversation, be very very short! just a few facts.
Do note use formatting.
"""

COMPACT_PROMPT = """You are a compaction tool for a conversation between a you and a detective.
summarize the following conversation. leave the key statements and takaways from this conversation.
The summary should be similar to how people will remember a conversation.
Do not format the result, use just text.
ONLY summarize the conversation!

For example:
  detective: hello
  you: hello
  detective: where have you been on the night of the murder
  you: sleeping at home
  detective: did you hear anything unusual outside
  you: no, I was sound asleep

Should be summarised as: "I was asked if I heard anything thet night, I said I was asleep".
"""

COMPACT_TAIL = 8
COMPACT_THRESHOLD = 20
COMPACT_MAP = {"user": "detective", "assistant": "you"}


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
        common_knowledge: str,
        sanitize: Callable[[str], str],
        initial_time: datetime,
        tts: TTS,
        data: CharacterModel,
    ):
        self.name = data.name
        self.key = key
        self.label = data.label
        self.common_knowledge = common_knowledge
        self.events: List[GameEvent] = []
        self.chat_history: List[tuple[str, str, str]] = []
        self.has_unread = False
        self.speaker_id = tts.find_speaker(data.voice_tone)
        self.type: Literal["suspect", "official"] = data.character_type
        self.initial_message_length = 0

        if data.character_type == "suspect":
            role = "You are a suspect/witness in a detective mystery game being questioned by the lead detective."
        else:
            role = "You are a person that assists to an investigation in a technical capacity in a detective mystery game being questioned by the lead detective."
        self.messages = [
            {
                "role": "system",
                "content": role,
            },
            {
                "role": "system",
                "content": f"This is you: {self.name},{self.label}.",
            },
            {
                "role": "system",
                "content": f"This is what you generally know: {common_knowledge}",
            },
        ]

        self.messages.append(
            {
                "role": "system",
                "content": f"This is your inner voice: {data.inner_voice}",
            }
        )

        if data.relation_towards_suspects is not None:
            self.messages.append(
                {
                    "role": "system",
                    "content": sanitize(
                        f"These are your relationships towards other people:\n{'\n'.join([ f"- {k}: {r.known_facts} (Thoughts: { r.attitude})" for k,r in data.relation_towards_suspects.items() ])}"
                    ),
                }
            )

        self.timeline = sorted(
            [
                TimelineItem(
                    datetime.strptime(e.time, "%Y-%m-%d %H:%M"),
                    e.action,
                    e.thoughts,
                )
                for e in data.timeline
            ],
            key=lambda x: x.time,
        )
        for e in self.timeline:
            if e.time <= initial_time:
                self.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Event at{e.time.strftime('%H:%M')}: {e.action} (Thoughts: {e.thought})",
                    }
                )
            else:
                self.events.append(
                    GameEvent(
                        e.time,
                        Interactable(self.key, InteractableType.PERSON),
                        GameEffectType.NEW_INFO,
                        f"{e.action} (Thoughts: {e.thought})",
                        None,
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
                        GameEffectType.NEW_INFO,
                        event.content,
                        event.chat_entry,
                        event.affected_item,
                    ),
                )
        self.events = sorted(self.events, key=lambda x: x.time)

        if data.knowledge:
            self.messages.append(
                {"role": "system", "content": "knowledge: " + data.knowledge}
            )

        self.messages.append({"role": "system", "content": CHAR_PROMPT})
        self.initial_message_length = len(self.messages)

    async def speak(
        self, statement: str | bytes, model: str
    ) -> AsyncGenerator[str, None]:
        if isinstance(statement, bytes):
            statement = await transcribe_audio(statement, model)

        yield f"[{ME_COLOR}]{ME_INDICATOR}[/{ME_COLOR}] {statement}\n[{RESPONSE_COLOR}]{self.name}[/{RESPONSE_COLOR}] "
        yield "<<<START>>>"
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

        if len(self.messages) > self.initial_message_length + COMPACT_THRESHOLD:
            await self.compact(model)

    def update(self, time: datetime) -> List[GameEvent]:
        result: List[GameEvent] = []
        for e in self.events:
            if e.time < time and not e.fired:
                result.append(e)
        return result

    def add_event(self, event: GameEvent):
        if event.source.key == self.key:
            self.messages.append(
                {"role": "assistant", "content": "New knowledge: " + event.content}
            )
            if event.entry:
                self.chat_history.append((self.name, EVENT_COLOR, event.entry))
                self.has_unread = True

    async def summary(self, model: str) -> Optional[str]:
        messages: List[Dict[str, str]] = []
        if self.type == "official":
            messages.append({"role": "system", "content": OFFICIAL_SUMMARY_PROMPT})
        elif self.type == "suspect":
            messages.append({"role": "system", "content": SUSPECT_SUMMARY_PROMPT})
        else:
            return None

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
        return result.message.content

    async def compact(self, model: str):
        messages: List[Dict[str, str]] = []
        messages.append({"role": "system", "content": COMPACT_PROMPT})
        convo = "\n".join(
            [
                f"{COMPACT_MAP[m['role']]}:{m['content']}"
                for m in self.messages[self.initial_message_length : -COMPACT_TAIL]
            ]
        )

        if len(convo.strip()) > 0:

            messages.append(
                {"role": "assistant", "content": f"This is the conversation: {convo}"}
            )
            result = await ollama.AsyncClient().chat(  # type: ignore
                model=model,
                messages=messages,
                # think="medium",
                keep_alive="30m",
                options={"temperature": 0.2},
            )

            new_messages = self.messages[: self.initial_message_length]
            new_messages.append(
                {
                    "role": "assistant",
                    "content": f"What you remember from this conversation up to the explicit messages: {result.message.content}",
                }
            )
            new_messages.extend(self.messages[-COMPACT_TAIL:])
            self.messages = new_messages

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
        return f"{self.name},{self.label}."
