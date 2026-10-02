from datetime import datetime
import re
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from game.tts import SpeakerTone


def validate_case_datetime(v: str) -> str:
    try:
        datetime.strptime(v, "%Y-%m-%d %H:%M")
    except ValueError as e:
        raise ValueError(
            f"Invalid datetime '{v}'. Must be formatted strictly as 'YYYY-MM-DD HH:MM' with valid calendar date and time: {e}"
        )
    return v


def validate_key(key: str) -> bool:
    pattern = r"^[a-z_][a-z0-9_]*$"
    return bool(re.match(pattern, key))


DATE_TIME_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$"


class GeneralInfo(BaseModel):
    investigation_start_time: str = Field(
        pattern=DATE_TIME_PATTERN,
        alias="When the investigation starts",
        description="Starting timestamp of the investigation in 'YYYY-MM-DD HH:MM' format, set shortly after the incident occurred.",
    )
    title: str = Field(
        description="A short title to the case, without spoiling the solution or relevant details (e.g. Murder at the Gallagers, The coffee incident etc.).",
    )
    common_knowledge: str = Field(
        description="Strictly factual, objective knowledge known to all characters and the detective. Must NOT be poetic, literary, or thematic prose. State concrete facts: organization names, victim identity and title, exact timeline of collapse/death, known health conditions/medications, and public rumors or relevant knowledge.",
    )
    solution: str = Field(
        description="The complete objective truth and canonical solution of the crime: who did it, time of death, their motive, the precise physical, chemical, or mechanical chain reaction or method of death/crime, and where key evidence was discarded.",
    )
    introduction: str = Field(
        description="A SHORT (5 - 7 sentences) Opening briefing narrative presented to the detective at the start of the investigation, summarizing the setting, the incident and the current state.",
    )

    @field_validator("investigation_start_time")
    @classmethod
    def check_start_time(cls, v: str) -> str:
        return validate_case_datetime(v)

    @field_validator("common_knowledge")
    @classmethod
    def check_knowledge_factual(cls, v: str) -> str:
        words = v.strip().split()
        if len(words) < 25:
            raise ValueError(
                "Knowledge must be a factual, objective briefing containing concrete details (organizations, victim role, incident timeline, known medical conditions), not a short literary tagline."
            )
        return v

    @field_validator("solution")
    @classmethod
    def check_solution_detail(cls, v: str) -> str:
        words = v.strip().split()
        if len(words) < 25:
            raise ValueError(
                "Solution must be a detailed explanation of the true culprit, motive, mechanism of death/crime, and evidence disposal."
            )
        return v


class RelationshipModel(BaseModel):
    attitude: str = Field(
        alias="attitude towards this character",
        description="First-person statement ('I ...') detailing this character's personal feelings, emotional bias, trust level, or grievances toward the other character.",
    )
    known_facts: str = Field(
        alias="what I know about this character",
        description="Objective facts, specific observations, or shared interactions that this character personally knows regarding the other character on the day of the incident (e.g., role, meals, meetings, arguments observed).",
    )


class TimelineEntry(BaseModel):
    time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="Timestamp in 'YYYY-MM-DD HH:MM' format indicating when the action occurred, strictly chronological throughout the character's day.",
    )
    action: str = Field(
        alias="Action performed by the character",
        description="First-person statement ('I ...') recounting the character's physical action, movement, observation, or conversation at this time.",
    )
    thoughts: str = Field(
        alias="What the character was thinking while performing the action",
        description="First-person internal monologue revealing the character's private emotions, anxieties, hidden motives, or reactions to the action.",
    )

    @field_validator("time")
    @classmethod
    def check_time(cls, v: str) -> str:
        return validate_case_datetime(v)


class CharacterEvent(BaseModel):
    time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="Scheduled in-game timestamp in 'YYYY-MM-DD HH:MM' format when this narrative event triggers during the investigation (must occur after start_time).",
    )
    chat_entry: str = Field(
        description="Short (up to 6 words) notification headline or alert message displayed to the detective when this update triggers during gameplay (e.g., 'I have the autopsy results').",
    )
    content: str = Field(
        description="the factual details of the revelation, forensic report, or dialogue update delivered to the character when the event triggers that will be added to the character's knowledge. In first person"
    )
    affected_item: Optional[str] = Field(
        description="item's name snake_case key, that is affected by this event. the content will be added to the item description."
    )

    @field_validator("chat_entry")
    @classmethod
    def check_entry(cls, v: str) -> str:
        if len(v.split()) > 6:
            raise ValueError("'chat_entry' must be under 6 words!")
        return v

    @field_validator("time")
    @classmethod
    def check_time(cls, v: str) -> str:
        return validate_case_datetime(v)


class CharacterModel(BaseModel):
    name: str = Field(
        description="Full display name of the character (e.g., 'Claire Smith')."
    )
    label: str = Field(
        description="A brief, objective noun phrase describing the person's role, profession, or relationship context. Examples: 'victims boss', 'Medical Examiner', 'Sister'."
    )
    character_type: Literal["suspect", "official"] = Field(
        description="Type of character. 'suspect' ->for suspects or bystanders, 'official' -> for personell assisting with the investigation"
    )
    relation_towards_victims: Optional[Dict[str, RelationshipModel]] = Field(
        default=None,
        description=(
            "This character's personal attitude toward and factual knowledge of the victim on the day of the incident. "
            "MUST be filled for every non-victim character. "
        ),
    )
    relation_towards_suspects: Optional[Dict[str, RelationshipModel]] = Field(
        default=None,
        description=(
            "Dictionary mapping suspects' character snake_case keys to this character's relationship perspectives and known facts about them. "
            "Do NOT include the victim's key here — use 'relation_towards_victims' for that."
        ),
    )
    inner_voice: str = Field(
        description="Private internal monologue and thoughts defining the character's personality, secrets, hidden guilt or innocence, alibi details (e.g., what they specifically ate, did, or noticed), and what they conceal or focus on during interrogation."
    )
    timeline: List[TimelineEntry] = Field(
        default_factory=list[TimelineEntry],
        description="Chronological log of timestamped actions and private thoughts tracking the character's movements and experiences throughout the case.",
    )
    knowledge: Optional[str] = Field(
        default=None,
        description="Optional specialized or professional domain findings unique to this character (e.g., initial physical examination findings by a medical examiner or pathologist).",
    )
    events: Optional[List[CharacterEvent]] = Field(
        default=None,
        description="Optional list of scheduled events or timed updates that unlock dynamically for this character at specific future in-game timestamps (e.g., delayed autopsy or lab report results).",
    )
    gender: str = Field(description="The character's gender.")
    voice_tone: SpeakerTone = Field(
        description="The character's tone of voice to be used for text-to-speach rendering."
    )

    @field_validator("relation_towards_victims", "relation_towards_suspects")
    @classmethod
    def validate_dictionary_keys(
        cls, v: Optional[Dict[str, RelationshipModel]]
    ) -> Optional[Dict[str, RelationshipModel]]:
        if v:
            for key in v.keys():
                if not validate_key(key):
                    raise ValueError(
                        f"Dictionary key '{key}' is not in valid snake_case. "
                        f"Keys must be lowercase alphanumeric with underscores."
                    )
        return v


# --- Item Model ---


class ItemModel(BaseModel):
    name: str = Field(
        description="Descriptive, human-readable name of the physical item or piece of evidence (e.g., 'Salami Wrapper', 'Empty Prescription Bottle')."
    )
    found_at: str = Field(
        description="Specific physical location, container, or room where the item can be discovered and examined (e.g., 'Bathroom trashcan', 'CEO's Desk Drawer', 'Kitchen Floor Bin')."
    )
    properties: str = Field(
        description="Detailed sensory and physical inspection description of the item when examined by the detective, including physical condition, markings, timestamps, handwriting, subtle forensic clues, or plausible red herrings. NOTE: events might add additional data to items."
    )


class ScenarioModel(BaseModel):
    general: GeneralInfo = Field(
        description="General scenario briefing, timeline start, global lore, and canonical solution."
    )
    characters: Dict[str, CharacterModel] = Field(
        description="Dictionary mapping character snake_case identifiers (e.g., 'john_smith') to their full character profile."
    )
    items: Dict[str, ItemModel] = Field(
        description="Dictionary mapping item snake_case identifiers (e.g., 'salami_wrapper', 'stained_napkin') to their detailed item definition."
    )

    @field_validator("characters")
    @classmethod
    def validate_char_dictionary_keys(
        cls, v: dict[str, CharacterModel]
    ) -> dict[str, CharacterModel]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v

    @field_validator("items")
    @classmethod
    def validate_item_dictionary_keys(
        cls, v: dict[str, ItemModel]
    ) -> dict[str, ItemModel]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v
