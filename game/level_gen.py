from typing import Callable, Dict, Optional, List, Set, Tuple, Type, TypeVar, Iterable
from pydantic import BaseModel, Field, field_validator
import ollama
import json
import datetime

from game.tts import SpeakerTone  # TODO: remove after debug

from .level import (
    DATE_TIME_PATTERN,
    CharacterModel,
    ItemModel,
    RelationshipModel,
    ScenarioModel,
    GeneralInfo,
    TimelineEntry,
    validate_key,
)


class Narrative(BaseModel):
    general: GeneralInfo = Field(
        description="Core case overview, initial timestamp, background lore, and canonical solution."
    )
    characters: Dict[str, str] = Field(
        description="Key-value pairs mapping (minimum 5) character snake_case identifiers (e.g., 'first_last'), EXCLUDING the victim, to their narrative role or title (e.g., 'Office Manager', 'Street vendor', 'Consulting Pathologist')."
    )
    victims: Dict[str, str] = Field(
        description="Key-value pairs mapping (minimum 1) victims' snake_case identifiers (e.g., 'first_last'), to their narrative role or title (e.g., 'Office Manager', 'Street vendor', 'Consulting Pathologist')."
    )

    @field_validator("characters", "victims")
    @classmethod
    def validate_dictionary_keys(cls, v: dict[str, str]) -> dict[str, str]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v


class FullCharacterModel(BaseModel):
    name: str = Field(
        description="Full display name of the character (e.g., 'Claire Smith')."
    )
    description: str = Field(
        description="SHORT description, Relevant role (i.e. Secretary, Bystander, Boss etc...), presented to the detective in under 10 words."
    )
    relationships: Optional[Dict[str, RelationshipModel]] = Field(
        default=None,
        description=(
            "Dictionary mapping all character snake_case keys to this character's relationship perspectives and known facts about them. "
        ),
    )
    inner_voice: str = Field(
        description="Private internal monologue and thoughts defining the character's personality, secrets, hidden guilt or innocence, alibi details (e.g., what they specifically ate, did, or noticed), and what they conceal or focus on during interrogation."
    )
    knowledge: Optional[str] = Field(
        default=None,
        alias="extra knowledge",
        description="OPTIONAL specialized or professional domain findings unique to this character (e.g., initial physical examination findings by a medical examiner or pathologist).",
    )
    gender: str = Field(description="The character's gender.")
    voice_tone: SpeakerTone = Field(
        description="The character's tone of voice to be used for text-to-speach rendering."
    )


class AllCharacters(BaseModel):
    characters: Dict[str, FullCharacterModel] = Field(
        description="Dictionary mapping ONLY character snake_case keys to their complete, detailed character persona models."
    )

    @field_validator("characters")
    @classmethod
    def validate_dictionary_keys(
        cls, v: dict[str, FullCharacterModel]
    ) -> dict[str, FullCharacterModel]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v


class TimelineEvent(BaseModel):
    time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="the exact time of the event 'YYYY-MM-DD HH:MM' format.",
    )
    involved_characters: List[str] = Field(
        description="A list of character keys (first_last) that are involved in the event"
    )
    description: str = Field(description="A shor description of the intaraction")


class Timeline(BaseModel):
    events: List[TimelineEvent] = Field(
        description="events happened leading up to the murder and after."
    )


class CharacterEventsAndItems(BaseModel):
    character_entries: Dict[str, List[TimelineEntry]] = Field(
        description="Dictionary mapping character snake_case keys to a list of events associated with them. ONLY use established characters"
    )
    items: Dict[str, ItemModel] = Field(
        description="Dictionary mapping item snake_case keys to their complete, detailed descriptions"
    )

    @field_validator("character_entries", "items")
    @classmethod
    def validate_char_dictionary_keys(
        cls, v: dict[str, List[TimelineEntry]]
    ) -> dict[str, List[TimelineEntry]]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v

    @field_validator("character_entries", "items")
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


def validate_characters(a: Iterable[str], b: Iterable[str]) -> bool:
    return len(set(a).difference(b)) == 0 and len(set(b).difference(a)) == 0


T = TypeVar("T", bound=BaseModel)


def _generate(
    model: str,
    messages: List[Dict[str, str]],
    response_schema: Type[T],
    progress: Optional[Callable[[str], None]] = None,
    retries: int = 10,
) -> T:
    for attempt in range(retries):
        try:
            res = ollama.chat(  # pyright: ignore[reportUnknownMemberType]
                model=model,
                messages=messages,
                format=response_schema.model_json_schema(),
                think="high",
                options={"temperature": 0.4, "num_ctx": 16384},
            )

            input_tokens = res.get("prompt_eval_count")
            output_tokens = res.get("eval_count")
            if progress:
                progress(f":: Tokens {input_tokens} --> {output_tokens}")
            return response_schema.model_validate_json(res["message"]["content"])
        except Exception as e:
            if attempt == retries - 1:
                raise RuntimeError(
                    f"Failed schema generation after {retries} attempts: {e}"
                )
    raise RuntimeError(f"Failed schema generation after {retries} attempts")


def generate_narative(
    setting: Optional[str] = None,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
) -> Narrative:
    if progress:
        progress("Generating main nerative...")
    system_prompt = """You are an expert detective mystery author and master puzzle architect.
Your mission is to construct a sophisticated, multi-layered mystery blueprint with a rich ensemble of characters
strictly factual lore about the setting, and a fair-play puzzle structure.
CRITICAL REQUIREMENT FOR 'knowledge':
- The 'knowledge' field MUST be purely factual, concrete, and objective briefing information
DO NOT write literary descriptions, atmospheric mood words, poetic tropes, or novelistic prose.
- Write 2 to 3 substantive paragraphs of hard factual background suited to the chosen setting:
    * The name and nature of the location or institution, and why the people involved were gathered there.
    * Key context for the day of the incident (e.g. an event, a scheduled task, a gathering, a routine shift).
    * The victim: full name, role or social position, and any relevant known personal circumstances.
    * The incident: exact timestamp of death or discovery, emergency services arrival, and the initial official account.
Key Design Principles:
1. Realism & Nuance: Avoid cartoonish villains. Motives should stem from authentic human pressures
jealousy, inheritance disputes, blackmail, career sabotage, concealed accidents, revenge, debt, or fear of exposure.
2. Varied Crime Mechanism: The cause of death or crime must be realistic and plausible.
3. Ensemble Cast (6 or more roles): Design a believable group of people connected to the victim and the scene
(family members, colleagues, neighbors, guests, service staff, witnesses) who were detained for questioning
plus one forensic or medical professional consulted by the detective.
4. Strict Format: All dates and timestamps must strictly adhere to 'YYYY-MM-DD HH:MM' format
"""
    user_prompt = """Construct a detailed mystery plot blueprint with the following comprehensive components:
1. 'start_time': String strictly formatted as 'YYYY-MM-DD HH:MM', set shortly after the victim's death or discovery when the detective begins the investigation.
2. 'title': a short title to identify the scenario, without spoliting the solution.
3. 'knowledge': 2 to 3 paragraphs of PURELY FACTUAL, CONCRETE briefing lore.
  (DO NOT write literary descriptions, tropes, or novel blurbs)
    - The setting: specific location name, its purpose, and the reason the relevant people were presen
    - The context of the day: any event, gathering, shift, or activity that was underway
    - The victim: full name, role or relationship to the place, and any relevant personal circumstance
    - The incident chronology: time of death or discovery, emergency services arrival, and the initial public account.
4. 'solution': The complete canonical truth of the crime, for the game's internal reference only
    - The exact perpetrator and their specific motiv
    - The step-by-step account of how the crime was carried out and why it was possible in this settin
    - Where and how incriminating evidence was hidden, discarded, or disguise
    - Why each key suspect appears suspicious but is actually innocent.
    - Time of death of each victim.
5. 'introduction': The in-game case briefing presented to the detective on arrival: who is dead, where, the current status of the scene, who is being held for questioning, and what forensic work is pending.
6. 'character_roles': A dictionary of at least 6 snake_case character keys (format: 'first_last') mapped to a short description of each person's role in the story and their connection to the victim or scene.
"""

    if setting:
        user_prompt += "\n\nSetting: " + setting

    return _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        Narrative,
        progress,
    )


def generate_full_characters(
    narrative: Narrative,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
    max_tries: int = 10,
) -> AllCharacters:
    system_prompt = """You are an elite character designer and psychological profiler for detective fiction.
Your goal is to create a deeply realized, multi-dimensional ensemble where every character feels authentic, flawed, and distinctive.
The characters must feel native to the setting described in the blueprint.
Key Character Guidelines:
- Distinct Voice & Perspective: Avoid generic personalities. Give each character specific habits, speech patterns, occupational or personal pride, and individual stressors appropriate to the setting.
- Layered Psychological Stakes: Innocent characters are not saints; they have petty secrets, past mistakes, social tensions, or conflicts of interest that make them anxious or defensive under questioning.
- The Culprit: Should have believable self-preservation instincts, internal rationalizations, panic, and a calculated strategy to deflect suspicion onto others.
- 360-Degree Relationships: Every character must have an explicit relationship attitude and known facts toward every other non-victim character in the cast.
"""

    user_prompt = f"""Based on this narrative:
{narrative.general.model_dump_json(indent=2, by_alias=True)}

Generate Full character models for these characters:
{json.dumps(narrative.characters, indent=2)}

and these victims:
{json.dumps(narrative.victims, indent=2)}

Generate a complete character profile for EVERY defined character (excluding victims) key with:
1. 'name': Full realistic display name appropriate to the setting.
2. 'description': Very short Exact role, title, or social position and how they connect to the settingto be displayed to the detective.
3. 'inner_voice': Rich multi-paragraph internal monologue revealing:
   - Their genuine personality, personal background, and hidden agenda or secret.
   - Concrete details from the day of the incident: what they were doing, where they were, who they interacted with — specific enough to serve as an alibi or place them under suspicion.
   - Something they are desperate to hide or are defensive about when questioned.
   - If guilty: their internal panic, rationalization of the act, and plan to deflect suspicion.
4. 'relationships': Cross-character relationship matrix for non-victim peers:
   - relationships MUST include an entry for EVERY other character.
   - 'attitude': First-person ('I ...') emotional stance, shared history, and level of trust or friction.
   - 'known_facts': Concrete, objective observations about that person's behavior or whereabouts on the day of the incident.
5. 'knowledge': For specialist/forensic roles (e.g. pathologist, coroner, medical examiner), provide preliminary examination findings relevant to the cause of death. Null for all other characters.
"""

    tries = 1
    while tries <= max_tries:
        if progress:
            progress(
                f"Creating character backgrounds ({len(narrative.characters)} characters) [#{tries}]..."
            )
        result = _generate(
            model,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            AllCharacters,
            progress,
        )

        to_delete: List[str] = []
        for ch in result.characters:
            if ch not in narrative.characters:
                to_delete.append(ch)
        for ch in to_delete:
            del result.characters[ch]
        if validate_characters(narrative.characters.keys(), result.characters.keys()):
            return result

        tries += 1
    raise ValueError(f"Failed to create character backgrounds after {max_tries} trues")


def generate_character_voice(
    character: FullCharacterModel,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
) -> bool:
    if progress:
        progress(f"Creating character voice '{character.name}' ... ")
    system_prompt = """You are an elite character designer.
Your goal is to characterize a voice for a given character.
Key Guidelines:
- Pay attention to specific characteristics of te character that will reflect their voice.
- Pay attention to mental state.
- Pay attention to age and sex.
"""

    user_prompt = f"""For this Character:
{character.model_dump_json(indent=2, by_alias=True, exclude={"voice_tone"})}

characterize a voice tone using these parameters
- Pitch & Weight (0.0 = Lightest/Thinnest -> 1.0 = Deepest/Thickest)
- Acoustic Texture (0.0 = Sharp/Pristine -> 1.0 = Heavily Frictioned)
- Legibility (0.0 = Crisp/Clear -> 1.0 = Muffled)
- Energy & Dynamics (0.0 = Subdued -> 1.0 = Explosive/High Intensity)
- Emotional Valence (0.0 = Somber/Dark, 0.3 = Calm, -> 1.0 = Upbeat/Bright)
- Interpersonal Demeanor (0.0 = Strict/Harsh -> 1.0 = Highly Warm/Nurturing)
- Speech Cadence (0.0 = Broken/Halting -> 1.0 = Seamlessly Fluent)
- Intellect & Sophistication (0.0 = Casual/Unrefined -> 1.0 = Refined/Intellectual)
- Somatic Tension & State (0.0 = Soft/Weak -> 1.0 = Highly Tensed/Rigid)
- Perceived Age (0.0 = Very Young -> 1.0 = Elderly/Old)
- Gender Spectrum (0.0 = Strongly Feminine -> 1.0 = Strongly Masculine)
- Stylistic Affect & Expression (0.0 = Sweet -> 1.0 = Sexy)
"""

    character.voice_tone = _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        SpeakerTone,
        progress,
    )
    return True


def generate_timeline(
    narrative: Narrative,
    characters: AllCharacters,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
    max_tries: int = 10,
) -> Timeline:
    system_prompt = """You are a timeline designer for detective fiction.
Your goal is to create a general timeline of interactions and events involving given characters.
The events must feel native and follow the nerrative of the events including character motives and inner thoughts.

Key Guidelines:
- First event should be AT LEAST three hours before the investigation starts
- events MUST be chronologically sound
- Pay attention to the time the investigation starts and the time of death
- Pay attention to character plausible locations.
- separate each action to a distinct event for example: starting a meeting and anding should be two different events.
- Take into account travel times if characters change locations.
- all events MUST adhere to the nerrative guidelines and characters' properties.
- any events after the start of the investigation should involve a single person ( i.e. finished pathology report)
"""

    user_prompt = f"""Based on this narrative:
{narrative.general.model_dump_json(indent=2, by_alias=True)}

Generate A timeline involving these characters:
{characters.model_dump_json(indent=2, by_alias=True)}

The timeline should have important character interactions and key events, where several characters had interaction.
Personal and unrelated events will be filled up in the next phases of the story generation
"""
    tries = 1
    while tries <= max_tries:
        if progress:
            progress(f"Generating event timeline [{tries}]...")
        result = _generate(
            model,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            Timeline,
            progress,
        )

        result.events = sorted(
            result.events,
            key=lambda x: datetime.datetime.strptime(x.time, "%Y-%m-%d %H:%M"),
        )

        valid = True

        if valid:
            return result
        tries += 1
    raise ValueError(f"Failed to create a timeline {max_tries} trues")


def generate_complete_characters_and_items(
    narrative: Narrative,
    all_characters: AllCharacters,
    timeline: Timeline,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
    max_retries: int = 10,
) -> Tuple[Dict[str, CharacterModel], Dict[str, ItemModel]]:

    tries = 1
    valid = True
    while tries <= max_retries:
        if progress:
            progress(f"Finilizing scenario [{tries}]...")
        characters: Dict[str, CharacterModel] = {}
        items: Dict[str, ItemModel] = {}

        victims: Set[str] = set(narrative.victims.keys())

        for ch in all_characters.characters:
            ch_m = all_characters.characters[ch]

            victim_relationship: Optional[Dict[str, RelationshipModel]] = None
            relationships: Optional[Dict[str, RelationshipModel]] = None
            if ch_m.relationships:
                victim_relationship = dict(
                    filter(lambda x: x[0] in victims, ch_m.relationships.items())
                )
                relationships = dict(
                    filter(lambda x: x[0] not in victims, ch_m.relationships.items())
                )

            characters[ch] = CharacterModel(
                name=ch_m.name,
                description=ch_m.description,
                victim_relationship=victim_relationship,
                relationships=relationships,
                inner_voice=ch_m.inner_voice,
                timeline=[],
                knowledge=ch_m.knowledge,
                events=[],
                voice_tone=ch_m.voice_tone,
                gender=ch_m.gender,
            )

        times = [e.time for e in timeline.events]
        times.append(narrative.general.start_time)

        for idx, time in enumerate(times, 1):
            if progress:
                progress(f"  generating for: {time}")
            # TODO: for events after the start of the investigation, create events
            system_prompt = """You are a master mystery worldbuilder, timeline coordinator, and physical evidence designer.
Your task is to synthesize synchronized, timestamped character movements and a rich network of tangible physical clues that are appropriate to the specific setting and crime described by the narrative for the provided general timeline.
- timeline: a Dictionary mapping character snake_case keys to a list of events associated with them.
- items: a Dictionary mapping item snake_case keys to their complete, detailed descriptions.

You will be provided with the events lates events of each character and a timeframe to generate for.
You will also be provided with a list of items that will be discovered during the investigation, you MAY add, if relevant, additional items.
MANDATORY REQUIREMENT FOR TIMELINES:
- Every single timestamp must strictly follow 'YYYY-MM-DD HH:MM' format matching the scenario date.
- Actions and locations across characters must be synchronized: if Character A meets Character B at a specific place and time, BOTH timelines must reflect that encounter.
- Items can be empty for a particular timeframe.
- ONLY add items that are relevant to be considered as relevant items to inspect during an investigation, add some red herrings to make the investigation interesting.
- Items should not be reports or summary made by the investigating parties
"""

            last_timeline = ""
            last_events = dict(
                [
                    (
                        ch,
                        characters[ch]
                        .timeline[-1]
                        .model_dump_json(indent=2, by_alias=True),
                    )
                    for ch in characters
                    if len(characters[ch].timeline) > 0
                ]
            )
            if len(last_events) > 0:
                last_timeline = f"\nThe latest known timeline event for each character is:\n{last_events}\n"

            user_prompt = f"""Based on this narrative:
{narrative.general.model_dump_json(indent=2, by_alias=True)}

For these characters:
{all_characters.model_dump_json(indent=2, by_alias=True)}

With this general timeline:
{timeline.model_dump_json(indent=2, by_alias=True)}

Having already established the existance of these items:
{dict([(item,items[item].model_dump_json(indent=2, by_alias=True)) for item in items])}

Create a timeline from {times[idx-1]} until {time}
{last_timeline}
The timeline should have important character interactions and key events, where several characters had interaction.
Personal and unrelated events will be filled up in the next phases of the story generation.
Pay attention to character keys being snake case: 'first_last'.
"""
            result = _generate(
                model,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                CharacterEventsAndItems,
                progress,
            )
            items.update(result.items)
            for ch in result.character_entries:
                if ch not in narrative.characters:
                    valid = False
                    break
            for ch in result.character_entries:
                if ch not in characters:
                    continue
                characters[ch].timeline.extend(result.character_entries[ch])
                characters[ch].timeline = list(
                    sorted(
                        characters[ch].timeline,
                        key=lambda x: datetime.datetime.strptime(
                            x.time, "%Y-%m-%d %H:%M"
                        ),
                    )
                )

        if valid:
            return characters, items
        tries += 1
    raise ValueError(f"Failed to detailed scenario {max_retries} tries")


def generate_scenario(
    setting: str,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
) -> Optional[ScenarioModel]:
    narrative = generate_narative(setting, model, progress)
    all_characters = generate_full_characters(narrative, model, progress)
    for ch in all_characters.characters:
        generate_character_voice(all_characters.characters[ch], model, progress)
    timeline = generate_timeline(narrative, all_characters, model, progress)
    characters, items = generate_complete_characters_and_items(
        narrative, all_characters, timeline, model, progress
    )

    return ScenarioModel(general=narrative.general, characters=characters, items=items)
