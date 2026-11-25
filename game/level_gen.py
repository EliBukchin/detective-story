import functools
from typing import (
    Awaitable,
    Callable,
    Dict,
    Optional,
    List,
    Set,
    Tuple,
    Type,
    TypeVar,
)
from pydantic import BaseModel, Field, field_validator
from itertools import groupby
import ollama
import json
import datetime

from game.game_types import Progress
from game.tts import SpeakerTone

from .level import (
    DATE_TIME_PATTERN,
    CharacterEvent,
    CharacterModel,
    ItemModel,
    RelationshipModel,
    ScenarioModel,
    GeneralInfo,
    TimelineEntry,
    validate_case_datetime,
    validate_key,
)


class Victim(BaseModel):
    name: str = Field(
        description="Full display name of the suspect (e.g., 'Claire Smith')."
    )
    label: str = Field(
        description="A brief, NO ADJECTIVE ,objective noun phrase describing the victims's role, profession, or relationship context. Examples: 'Father', 'Bystander', 'Cheating husband'."
    )
    time_of_death: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="Time of death in 'YYYY-MM-DD HH:MM' format.",
    )

    @field_validator("time_of_death")
    @classmethod
    def check_start_time(cls, v: str) -> str:
        return validate_case_datetime(v)


class Narrative(BaseModel):
    general: GeneralInfo = Field(
        description="Core case overview, initial timestamp, background lore, and canonical solution."
    )
    suspects: Dict[str, str] = Field(
        description="Key-value pairs mapping (minimum 5) suspects' snake_case identifiers (e.g., 'first_last'), to their narrative role or title (e.g., 'Office Manager', 'Street vendor')."
    )
    officials: Dict[str, str] = Field(
        default={},
        description=(
            "Key-value pairs mapping official technical/scientific consultants' snake_case identifiers "
            "(e.g., 'dr_mark_busch') to their technical specialty (e.g., 'Forensic Pathologist', "
            "'Toxicology Specialist', 'CSI Lead', 'Ballistics Expert'). "
            "STRICTLY FORBIDDEN: Detectives, police officers, lead investigators, or interrogators."
        ),
    )
    victims: Dict[str, Victim] = Field(
        description="Key-value pairs mapping (minimum 1) victims' snake_case identifiers (e.g., 'first_last'), to their name, narrative label and time of death in 'YYYY-MM-DD HH:MM' format."
    )

    @field_validator("suspects", "officials")
    @classmethod
    def validate_dictionary_keys(cls, v: dict[str, str]) -> dict[str, str]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v

    @field_validator("victims")
    @classmethod
    def validate_victim_dictionary_keys(cls, v: dict[str, Victim]) -> dict[str, Victim]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v


class SuspectModel(BaseModel):
    name: str = Field(
        description="Full display name of the suspect (e.g., 'Claire Smith')."
    )
    label: str = Field(
        description="A brief, NO ADJECTIVE ,objective noun phrase describing the suspect's role, profession, or relationship context. Examples: 'Support analyst', 'Next-door neighbor', 'Project manager', 'Eyewitness'."
    )
    relationships: Dict[str, RelationshipModel] = Field(
        description=(
            "Dictionary mapping another suspects' and victims' snake_case keys to this character's relationship perspectives and known facts about them."
        ),
    )
    inner_voice: str = Field(
        description="Private internal monologue and thoughts defining the suspects's personality, secrets, hidden guilt or innocence, alibi details (e.g., what they specifically ate, did, or noticed), and what they conceal or focus on during interrogation."
    )
    investigative_leads: Optional[str] = Field(
        default=None,
        description=(
            "Key unobserved evidence or factual details this suspect knows regarding the crime scene or timeline "
            "that could help investigators uncover the truth. "
            "Strictly objective facts (e.g., 'Noticed the victim's watch was stopped at 9:00', 'Saw a dark sedan leave'). "
            "DO NOT write personal feelings, inner monologues, or character backstories here."
        ),
    )
    gender: str = Field(description="The suspects's gender.")
    voice_tone: SpeakerTone = Field(
        description="The person's tone of voice to be used for text-to-speach rendering.",
    )

    @field_validator("label")
    @classmethod
    def limit_length(cls, v: str) -> str:
        # Pydantic validation safeguard to catch LLM wordiness
        if len(v.split()) > 6:
            raise ValueError("label must be a brief phrase (5 words or fewer)")
        return v.strip()


class OfficialModel(BaseModel):
    name: str = Field(
        description="Full display name of the official figure (e.g., 'Claire Smith', 'Dr. Mark Busch')."
    )
    label: str = Field(
        description="A brief, NO ADJECTIVE, objective noun phrase describing the person's role, profession, or relationship context. Examples: 'CSI Expert', 'Medical Examiner', 'Forensic Pathologist'."
    )
    forensic_evidence_findings: str = Field(
        description=(
            "Objective, technical, or scientific evidence findings discovered by this official "
            "(e.g., 'Toxicology report shows presence of water in the lungs', 'Blood spatter analysis indicates a blunt object was used'). "
            "STRICTLY FORBIDDEN: Personal feelings, backstories, character secrets, inner thoughts, physical descriptions, or relationship drama."
        )
    )
    relationships: Optional[Dict[str, RelationshipModel]] = Field(
        default=None,
        description=(
            "Dictionary mapping suspects' and victims' snake_case keys to this character's relationship perspectives and known facts about them, if relevant."
        ),
    )
    gender: str = Field(description="The person's gender.")
    voice_tone: SpeakerTone = Field(
        description="The person's tone of voice to be used for text-to-speach rendering.",
    )

    @field_validator("label")
    @classmethod
    def limit_length(cls, v: str) -> str:
        # Pydantic validation safeguard to catch LLM wordiness
        if len(v.split()) > 5:
            raise ValueError("identity_label must be a brief phrase (5 words or fewer)")
        return v.strip()


class AllCharacters(BaseModel):
    suspects: Dict[str, SuspectModel] = Field(
        description="Dictionary mapping suspects snake_case keys to their complete, detailed persona models."
    )
    officials: Dict[str, OfficialModel] = Field(
        description="Dictionary mapping officials' snake_case keys to their complete, detailed persona models."
    )

    @field_validator("suspects")
    @classmethod
    def validate_suspect_keys(
        cls, v: dict[str, SuspectModel]
    ) -> dict[str, SuspectModel]:
        for key in v.keys():
            if not validate_key(key):
                raise ValueError(
                    f"Dictionary key '{key}' is not in valid snake_case. "
                    f"Keys must be lowercase alphanumeric with underscores."
                )
        return v

    @field_validator("officials")
    @classmethod
    def validate_official_keys(
        cls, v: dict[str, OfficialModel]
    ) -> dict[str, OfficialModel]:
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
        description="A list of suspects' and victims' keys (first_last) that are involved in the event"
    )
    description: str = Field(description="A shor description of the intaraction")


class Timeline(BaseModel):
    events_timeline: List[TimelineEvent] = Field(
        description="events happened leading up to the murder and after."
    )


class SuspectActivityAndSceneItems(BaseModel):
    suspect_activity: Dict[str, List[TimelineEntry]] = Field(
        description="Dictionary mapping suspect's snake_case keys to a list of events associated with them."
    )
    items: Dict[str, ItemModel] = Field(
        description="Dictionary mapping item's snake_case keys to their complete, detailed descriptions"
    )

    @field_validator("suspect_activity", "items")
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


class TimedEvents(BaseModel):
    events: List[CharacterEvent] = Field(
        description="A list of event fired after the investigation started."
    )


def async_retry(attempts: int, exceptions: Tuple[Type[Exception], ...] = (Exception,) ) -> Callable[[Callable[[int], Awaitable[bool]]], Callable[[], Awaitable[bool]]]:
    def decorator(func: Callable[[int],Awaitable[bool]]) -> Callable[[],Awaitable[bool]]:
        @functools.wraps(func)
        async def wrapper() -> bool:
            for i in range(1,attempts+1):
                result = await func(i)
                if result:
                    return True                
            return False
        return wrapper
    return decorator


T = TypeVar("T", bound=BaseModel)

async def _generate(
    model: str,
    messages: List[Dict[str, str]],
    response_schema: Type[T],
    progress: Progress,
    retries: int = 10,
) -> T:
    for attempt in range(retries):
        progress.push(f"[{attempt+1}]")
        try:
            progress.post(" ###")
            res = await ollama.AsyncClient().chat(  # pyright: ignore[reportUnknownMemberType]
                model=model,
                messages=messages,
                format=response_schema.model_json_schema(),
                think="high",
                options={"temperature": 0.6, "num_ctx": 16384},
            )

            input_tokens = res.get("prompt_eval_count")
            output_tokens = res.get("eval_count")
            progress.post(f"{input_tokens} -> {output_tokens}")
            progress.pop()
            # TODO: maybe add context and move some validatin there
            return response_schema.model_validate_json(res["message"]["content"])
        except Exception as e:
            progress.post(f" - {e}")  # TODO: extract the message
            progress.pop()
            if attempt == retries - 1:
                raise RuntimeError(
                    f"Failed schema generation after {retries} attempts: {e}"
                )
    raise RuntimeError(f"Failed schema generation after {retries} attempts")


async def generate_narative(
    setting: str,
    model: str,
    progress: Progress,
) -> Narrative:
    progress.push("Narrative")
    system_prompt = """You are an expert detective mystery author and master puzzle architect.
Your mission is to construct a sophisticated, multi-layered mystery blueprint with a rich ensemble of characters
strictly factual lore about the setting, and a fair-play puzzle structure to be solved by the player.
CRITICAL REQUIREMENT FOR 'common_knowledge':
- The 'common_knowledge' field MUST be purely factual, concrete, and objective briefing information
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
plus one forensic or medical professional consulted by the player.
4. Strict Format: All dates and timestamps must strictly adhere to 'YYYY-MM-DD HH:MM' format.
5. Strict Format: All keys hav to be in snake case.
"""
    user_prompt = """Construct a detailed mystery plot blueprint with the following comprehensive components:
1. 'start_time': String strictly formatted as 'YYYY-MM-DD HH:MM', set shortly after the victim's death or discovery when the player begins the investigation.
2. 'title': a short title to identify the scenario, without spoliting the solution.
3. 'common_knowledge': 2 to 3 paragraphs of PURELY FACTUAL, CONCRETE briefing lore.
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
5. 'introduction': The in-game case briefing presented to the player on arrival: who is dead, where, the current status of the scene, who is being held for questioning, and what forensic work is pending.
6. 'suspects': A dictionary of at least 6 snake_case keys (format: 'first_last') mapped to a short description of each suspect's role in the story and their connection to the victim or scene.
7. 'officials': A dictionary of snake_case keys ('first_last') mapped ONLY to technical or medical specialists assisting the investigation (e.g., 'Forensic Pathologist', 'Toxicologist', 'CSI Technician'). DO NOT generate detectives, police officers, or lead investigators.
8. 'victims': A dictionary of at least 1 snake_case keys (format: 'first_last') mapped to a short description of each victims's story and role before the murder.
9. IMPORTANT: do not generate detectives or investigators as officials
10. Do not use formatting characters in the introduction as it will be read out lout by a TTS engine.
"""

    if setting:
        user_prompt += "\n\nSetting: " + setting

    result = await _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        Narrative,
        progress,
    )
    progress.pop()
    return result


async def generate_full_characters(
    narrative: Narrative,
    model: str,
    progress: Progress,
    max_tries: int = 10,
) -> AllCharacters:
    system_prompt = """You are an elite character designer and psychological profiler for detective fiction.
Your goal is to create a deeply realized, multi-dimensional ensemble where every character feels authentic, flawed, and distinctive.
The characters must feel native to the setting described in the blueprint.

Key Guidelines:
- Distinct Voice & Perspective: Avoid generic personalities. Give suspects and victims specific habits, speech patterns, and personal stressors.
- Layered Psychological Stakes: Suspects are not saints; they have petty secrets, past mistakes, social tensions, or conflicts of interest.
- The Culprit: Should have believable self-preservation instincts, internal rationalizations, and a calculated strategy to deflect suspicion.
- Official/Technical Figures: Officials (e.g., Pathologists, CSI experts) are objective technical consultants. Their primary findings field must contain ONLY factual forensic evidence or lab results—NO personal secrets, internal monologues, or character backstories.
- Inner Voice: Should be in first person (for suspects/victims).
- Label: Very short, identifying the main OBJECTIVE distinguishing factor of the character known to the investigator (no subjective or emotional description), max 5 words (e.g., 'Mother of Rick', 'Pathologist on case', 'Local bartender').
- 360-Degree Relationships: Characters should have explicit relationship attitudes and known facts toward other characters.
"""

    user_prompt = f"""Based on this narrative:
{narrative.general.model_dump_json(indent=2, by_alias=True)}

Generate Full character models for these suspects:
{json.dumps(narrative.suspects, indent=2)}
and these officials:
{json.dumps(narrative.officials, indent=2)}

These are the victims:
{dict([(item,narrative.victims[item].model_dump_json(indent=2, by_alias=True)) for item in narrative.victims])}

Generate a complete profile for EVERY defined character (excluding victims).
"""

    tries = 1
    while tries <= max_tries:
        progress.push(f"Characters[{tries}]")
        try:
            result = await _generate(
                model,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                AllCharacters,
                progress,
            )

            to_delete: List[str] = []
            for ch in result.suspects:
                if ch not in narrative.suspects:
                    to_delete.append(ch)
            for ch in to_delete:
                del result.suspects[ch]

            to_delete: List[str] = []
            for ch in result.officials:
                if ch not in narrative.officials:
                    to_delete.append(ch)
            for ch in to_delete:
                del result.officials[ch]

            progress.pop()
            return result
        except:
            pass
        progress.pop()
        tries += 1
    raise ValueError(f"Failed to create character backgrounds after {max_tries} tries")


async def generate_character_voice(
    character: SuspectModel | OfficialModel,
    model: str,
    progress: Progress,
) -> bool:
    progress.push(f"{character.name}'s voice")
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

    character.voice_tone = await _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        SpeakerTone,
        progress,
    )
    progress.pop()
    return True


async def generate_timeline_up_to_investigation_start(
    narrative: Narrative,
    characters: AllCharacters,
    model: str,
    progress: Progress,
    max_tries: int = 10,
) -> Timeline:
    system_prompt = f"""You are a timeline designer for detective fiction.
Your goal is to create a general timeline of interactions and events involving given characters.
The events must feel native and follow the narrative of the events including character motives and inner thoughts.

CRITICAL TIME BOUNDARY:
- All events MUST occur strictly BEFORE the investigation start time: {narrative.general.investigation_start_time}
- Events MUST be chronologically sound.
- Include Characters arrival at the location.
- Account for plausible travel times if characters change locations.
- ALL keys must be int snakecase.

Key Guidelines:
- separate each action to a distinct event for example: starting a meeting and the ending should be two different events.
- all events MUST adhere to the narrative guidelines and characters' properties.

"""

    user_prompt = f"""Based on this narrative:
{narrative.general.model_dump(by_alias=True)}

Generate A timeline involving these characters leading up to the investigation start and including the murder:
{characters.model_dump(by_alias=True)}

The timeline should have important character interactions and key events, where several characters had interaction.
Personal and unrelated events will be filled up in the next phases of the story generation
"""
    tries = 1
    while tries <= max_tries:
        progress.push(f"World timeline [{tries}]")
        result = await _generate(
            model,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            Timeline,
            progress,
        )

        result.events_timeline = sorted(
            result.events_timeline,
            key=lambda x: datetime.datetime.strptime(x.time, "%Y-%m-%d %H:%M"),
        )

        valid = (
            len(
                [
                    e
                    for e in result.events_timeline
                    if datetime.datetime.strptime(e.time, "%Y-%m-%d %H:%M")
                    > datetime.datetime.strptime(
                        narrative.general.investigation_start_time, "%Y-%m-%d %H:%M"
                    )
                ]
            )
            == 0
        )
        progress.pop()
        if valid:
            return result
        tries += 1
    raise ValueError(f"Failed to create a timeline {max_tries} tries")


async def aggrgate_items(
    items: Dict[str, ItemModel],
    model: str,
    progress: Progress,
) -> Dict[str, ItemModel]:
    progress.push("Aggrgating items")
    system_prompt = """You are an item aggrgator.
You are given a list of items found at a crime scene (in a detective game).
Some of those items are duplicates under different keys or with slightly different name or fields.
You task is to aggrgate those discriptions and names to create a consistent non repeating item list.
"""

    class AggregatedItems(BaseModel):
        items: Dict[str, ItemModel] = Field(
            description="Dictionary mapping item's snake_case keys to their complete, detailed descriptions"
        )

    user_prompt = (
        f"The items: \n{dict([(i,items[i].model_dump_json(indent=4)) for i in items])}"
    )
    result = await _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        AggregatedItems,
        progress,
    )
    progress.pop()
    return result.items


async def aggrgate_events(
    events: List[TimelineEntry],
    model: str,
    progress: Progress,
) -> TimelineEntry:

    progress.push(f"Aggrgating events at {events[0].time}")
    system_prompt = """You are an event time aggrgator.
You are given duplicate event entries and you need to generate an aggrgated version of these events.
Use strict date format: All dates and timestamps must strictly adhere to 'YYYY-MM-DD HH:MM' format
"""

    user_prompt = "The events: \n" + "\n".join(
        [e.model_dump_json(indent=4) for e in events]
    )
    result = await _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        TimelineEntry,
        progress,
    )
    progress.pop()
    return result


async def generate_complete_characters_and_items(
    narrative: Narrative,
    all_characters: AllCharacters,
    timeline: Timeline,
    model: str,
    progress: Progress,
    max_retries: int = 10,
) -> Tuple[Dict[str, CharacterModel], Dict[str, ItemModel], bool]:

    victims: Set[str] = set(narrative.victims.keys())

    async def do_work(
        attempt: int,
    ) -> Tuple[Dict[str, CharacterModel], Dict[str, ItemModel], bool]:
        progress.post(f"Finilizing scenario [{attempt}]")
        characters: Dict[str, CharacterModel] = {}
        items: Dict[str, ItemModel] = {}

        @async_retry(10)
        async def do_timelines_and_items(attempt: int) -> bool:
            progress.push(f"Timelines and Items [{attempt}]")
            for k in all_characters.suspects:                
                suspect = all_characters.suspects[k]

                victim_relationship: Optional[Dict[str, RelationshipModel]] = None
                suspect_relationships: Optional[Dict[str, RelationshipModel]] = None
                if suspect.relationships:
                    victim_relationship = dict(
                        filter(lambda x: x[0] in victims, suspect.relationships.items())
                    )
                    suspect_relationships = dict(
                        filter(
                            lambda x: x[0] not in victims, suspect.relationships.items()
                        )
                    )

                characters[k] = CharacterModel(
                    name=suspect.name,
                    character_type="suspect",
                    label=suspect.label,
                    relation_towards_victims=victim_relationship,
                    relation_towards_suspects=suspect_relationships,
                    inner_voice=suspect.inner_voice,
                    timeline=[],
                    knowledge=suspect.investigative_leads,
                    events=[],
                    voice_tone=suspect.voice_tone,
                    gender=suspect.gender,
                )

            times = [e.time for e in timeline.events_timeline]
            times.append(narrative.general.investigation_start_time)

            for idx, time in enumerate(times, 1):
                progress.push(time)
                system_prompt = """You are a master mystery worldbuilder, timeline coordinator, and physical evidence designer.
Your task is to synthesize synchronized, timestamped character movements and a rich network of tangible physical clues that are appropriate to the specific setting and crime described by the narrative for the provided general timeline.
- suspect_activity: a Dictionary mapping suspects' snake_case keys to a list of events associated with them.
- items: a Dictionary mapping item snake_case keys to their complete, detailed descriptions.

You will be provided with the events lates events of each suspect and a timeframe to generate for.
You will also be provided with a list of items that will be discovered during the investigation, you MAY add, if relevant, additional items.
MANDATORY REQUIREMENT FOR TIMELINES:
- Every single timestamp must strictly follow 'YYYY-MM-DD HH:MM' format matching the scenario date.
- Actions and locations across suspects must be synchronized: if Character A meets Character B at a specific place and time, BOTH timelines must reflect that encounter.
- Each suspect CANOT have two events on the same time!
- Do not generate copies of events.

MANDATORY REQUIREMENT FOR ITEMS
- Items can be empty for a particular timeframe.
- ONLY add items that are relevant to be considered as relevant items to inspect during an investigation, add some red herrings to make the investigation interesting.
- Items should not be reports or summary made by the officials
- do not repeat items
- do not place information in the items that will point at the killer explicitly (that might be added later. for example: a cup with unkown residue)
- If an item should have relevant information inside ( for example : a book, a diary etc.) you may add that information in the description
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

For these suspects:
{dict([ (k,all_characters.suspects[k].model_dump_json(indent=4, by_alias=True)) for k in all_characters.suspects])}

With this general timeline:
{timeline.model_dump_json(indent=2, by_alias=True)}

Having already established the existance of these items:
{dict([(item,items[item].model_dump_json(indent=2, by_alias=True)) for item in items])}

Create a timeline from {times[idx-1]} and up until (not including) {time}.
{last_timeline}
The timeline should have important character interactions and key events, where several characters had interaction.
Personal and unrelated events will be filled up in the next phases of the story generation.
Pay attention to character keys being snake case: 'first_last'.
"""
                activity_and_items = await _generate(
                    model,
                    [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    SuspectActivityAndSceneItems,
                    progress,
                )
                items.update(activity_and_items.items)
                for ch in activity_and_items.suspect_activity:
                    if ch not in narrative.suspects:
                        progress.pop()
                        progress.pop()
                        return False
                for ch in activity_and_items.suspect_activity:
                    if ch not in characters:
                        continue
                    characters[ch].timeline.extend(
                        activity_and_items.suspect_activity[ch]
                    )
                    characters[ch].timeline = list(
                        sorted(
                            characters[ch].timeline,
                            key=lambda x: datetime.datetime.strptime(
                                x.time, "%Y-%m-%d %H:%M"
                            ),
                        )
                    )
                    if datetime.datetime.strptime(
                        characters[ch].timeline[-1].time, "%Y-%m-%d %H:%M"
                    ) >= datetime.datetime.strptime(
                        narrative.general.investigation_start_time, "%Y-%m-%d %H:%M"
                    ):
                        progress.pop()
                        progress.pop()
                        return False
                progress.pop()
            progress.pop()

            progress.push("Cleaning timelines")
            for ch in characters:
                new_timeline: List[TimelineEntry] = []
                for _, timeline_events in groupby(
                    characters[ch].timeline, key=lambda x: x.time
                ):
                    event_list = list(timeline_events)
                    if len(event_list) > 1:
                        new_timeline.append(
                            await aggrgate_events(event_list, model, progress)
                        )
                    elif len(event_list) == 1:
                        new_timeline.append(event_list[0])
    
                characters[ch].timeline = new_timeline

            progress.pop()
            return True


        @async_retry(10)
        async def do_officials(attempt: int) -> bool:
            progress.push("Officials")
            for k in all_characters.officials:
                official = all_characters.officials[k]
                progress.push(official.name)

                victim_relationship: Optional[Dict[str, RelationshipModel]] = None
                suspect_relationships: Optional[Dict[str, RelationshipModel]] = None
                if official.relationships:
                    victim_relationship = dict(
                        filter(lambda x: x[0] in victims, official.relationships.items())
                    )
                    suspect_relationships = dict(
                        filter(
                            lambda x: x[0] not in victims, official.relationships.items()
                        )
                    )

                system_prompt = """You are a master mystery worldbuilder, and physical evidence designer.
Your task is to synthesize synchronized, timestamped discoveries that will be made by officials investigating a murder case.
These discoveries will be in the form of timed events, signaling progress in investigative forensic processes such as substance ananysis, pathology report etc...

You will be provided with the general narrative, a timeline of events and information about the officeils' plans.
Event 'chat_entry' must be short, up to 6 wordsm to hint towards the event.
Event 'content' must be in first person as internal monologue.
Events MUST be set for a reasonable time 1-5 hours after investigation start.
Events can contain a reference to an item. doing so, the content of an event will be appended to the description of the item."""
                user_prompt = f"""Based on this narrative:
{narrative.general.model_dump_json(indent=2, by_alias=True)}

For these suspects:
{dict([ (k,all_characters.suspects[k].model_dump_json(indent=4, by_alias=True, exclude={"suspects": {"voice_tone"}, "officials": {"voice_tone"}})) for k in all_characters.suspects])}

With this general timeline:
{timeline.model_dump_json(indent=2, by_alias=True)}

Having established the existance of these items:
{dict([(item,items[item].model_dump_json(indent=2, by_alias=True)) for item in items])}

Create findings for these officials:
{dict([ (k,all_characters.officials[k].model_dump_json(indent=4, by_alias=True, exclude={"suspects": {"voice_tone"}, "officials": {"voice_tone"}})) for k in all_characters.officials])}
"""
                timed_events = await _generate(
                    model,
                    [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    TimedEvents,
                    progress,
                )

                characters[k] = CharacterModel(
                    name=official.name,
                    character_type="official",
                    label=official.label,
                    relation_towards_victims=victim_relationship,
                    relation_towards_suspects=suspect_relationships,
                    inner_voice="I am a professional and performing my duty in this investigation",
                    timeline=[],
                    knowledge=official.forensic_evidence_findings,
                    events=timed_events.events,
                    voice_tone=official.voice_tone,
                    gender=official.gender,
                )
            return True

        if not await do_timelines_and_items():
            return {},{}, False
        
        items = await aggrgate_items(items, model, progress)

        if not await do_officials():
            return {},{}, False        

        progress.pop()
        return characters, items, True

    attempt = 1
    while attempt <= max_retries:
        a, b, success = await do_work(attempt)
        if success:
            return a, b, True
        attempt += 1
    progress.post(f"Failed to detailed scenario {max_retries} tries")
    return {},{}, False
    


async def generate_scenario(
    setting: str,
    model: str,
    progress: Progress,
) -> Optional[ScenarioModel]:
    narrative = await generate_narative(setting, model, progress)
    all_characters = await generate_full_characters(narrative, model, progress)
    for ch in all_characters.suspects:
        await generate_character_voice(all_characters.suspects[ch], model, progress)
    for ch in all_characters.officials:
        await generate_character_voice(all_characters.officials[ch], model, progress)

    timeline = await generate_timeline_up_to_investigation_start(
        narrative, all_characters, model, progress
    )

    characters, items, _ = await generate_complete_characters_and_items(
        narrative, all_characters, timeline, model, progress
    )

    return ScenarioModel(general=narrative.general, characters=characters, items=items)
