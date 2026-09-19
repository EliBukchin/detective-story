from typing import Callable, Dict, Optional, List, Type, TypeVar
from pydantic import BaseModel, Field
import ollama
import json

from .level import (
    DATE_TIME_PATTERN,
    RelationshipModel,
    ScenarioModel,
    GeneralInfo,
)


class Narrative(BaseModel):
    general: GeneralInfo = Field(
        description="Core case overview, initial timestamp, background lore, and canonical solution."
    )
    characters: Dict[str, str] = Field(
        description="Key-value pairs mapping (minimum 5) character snake_case identifiers (e.g., 'first_last'), excluding the victim, to their narrative role or title (e.g., 'Office Manager', 'Street vendor', 'Consulting Pathologist')."
    )
    victims: Dict[str, str] = Field(
        description="Key-value pairs mapping (minimum 1) victims' snake_case identifiers (e.g., 'first_last'), to their narrative role or title (e.g., 'Office Manager', 'Street vendor', 'Consulting Pathologist')."
    )


class FullCharacterModel(BaseModel):
    name: str = Field(
        description="Full display name of the character (e.g., 'Claire Smith')."
    )
    description: str = Field(
        description="Relevant role (i.e. Secretary, Bystander, Boss etc...)."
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
        description="Optional specialized or professional domain findings unique to this character (e.g., initial physical examination findings by a medical examiner or pathologist).",
    )


class TimelineEvent(BaseModel):
    time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="the exact time of the event 'YYYY-MM-DD HH:MM' format.",
    )
    involved_characters: List[str] = Field(
        description="A list of character keys (first_last) that are involved in the event"
    )
    description: str = Field(description="A shor description of the intaraction")


T = TypeVar("T", bound=BaseModel)


def _generate(
    model: str,
    messages: List[Dict[str, str]],
    response_schema: Type[T],
    retries: int = 10,
) -> T:
    for attempt in range(retries):
        try:
            res = ollama.chat(  # pyright: ignore[reportUnknownMemberType]
                model=model,
                messages=messages,
                format=response_schema.model_json_schema(),
                options={"temperature": 0.6, "num_ctx": 65536},
            )
            return response_schema.model_validate_json(res["message"]["content"])
        except Exception as e:
            if attempt == retries - 1:
                raise RuntimeError(
                    f"Failed schema generation after {retries} attempts: {e}"
                )
    raise RuntimeError(f"Failed schema generation after {retries} attempts")


def generate_narative(
    setting: Optional[str] = None, model: str = "gemma4:e2b"
) -> Narrative:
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
1. 'start_time': String strictly formatted as 'YYYY-MM-DD HH:MM', set shortly af
the victim's death or discovery when the detective begins the investigation.
2. 'knowledge': 2 to 3 paragraphs of PURELY FACTUAL, CONCRETE briefing lore.
(DO NOT write literary descriptions, tropes, or novel blurbs)
    - The setting: specific location name, its purpose, and the reason the relevant people were presen
    - The context of the day: any event, gathering, shift, or activity that was underway
    - The victim: full name, role or relationship to the place, and any relevant personal circumstance
    - The incident chronology: time of death or discovery, emergency services arrival, and the initial public account.
3. 'solution': The complete canonical truth of the crime, for the game's internal reference only
    - The exact perpetrator and their specific motiv
    - The step-by-step account of how the crime was carried out and why it was possible in this settin
    - Where and how incriminating evidence was hidden, discarded, or disguise
    - Why each key suspect appears suspicious but is actually innocent.
4. 'introduction': The in-game case briefing read to the detective on arriv
who is dead, where, the current status of the scene, who is being held for questioning, and what forensic work is pending.
5. 'character_roles': A dictionary of at least 6 snake_case character keys (format: 'first_last')
mapped to a short description of each person's role in the story and their connection to the victim or scene.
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
    )


def generate_full_characters(
    narrative: Narrative, model: str = "gemma4:e2b"
) -> Dict[str, FullCharacterModel]:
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
{narrative.general.model_dump_json(indent=2)}

Generate Full character models for these characters:
{json.dumps(narrative.characters, indent=2)}

and these victims:
{json.dumps(narrative.victims, indent=2)}

Generate a complete character profile for EVERY defined character key with:
1. 'name': Full realistic display name appropriate to the setting.
2. 'description': Exact role, title, or social position and how they connect to the setting.
3. 'inner_voice': Rich multi-paragraph internal monologue revealing:
   - Their genuine personality, personal background, and hidden agenda or secret.
   - Concrete details from the day of the incident: what they were doing, where they were, who they interacted with — specific enough to serve as an alibi or place them under suspicion.
   - Something they are desperate to hide or are defensive about when questioned.
   - If guilty: their internal panic, rationalization of the act, and plan to deflect suspicion.
4. 'relationships': Cross-character relationship matrix for non-victim peers:
   - MUST include an entry for EVERY other character.
   - 'attitude': First-person ('I ...') emotional stance, shared history, and level of trust or friction.
   - 'known_facts': Concrete, objective observations about that person's behavior or whereabouts on the day of the incident.
5. 'knowledge': For specialist/forensic roles (e.g. pathologist, coroner, medical examiner), provide preliminary examination findings relevant to the cause of death. Null for all other characters.
"""

    class CharacterDictWrapper(BaseModel):
        characters: Dict[str, FullCharacterModel] = Field(
            description="Dictionary mapping character snake_case keys to their complete, detailed character persona models."
        )

    return _generate(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        CharacterDictWrapper,
    ).characters


def generate_timeline(
    narrative: Narrative,
    characters: Dict[str, FullCharacterModel],
    model: str = "gemma4:e2b",
) -> List[TimelineEvent]:
    return []


def generage_scenario(
    setting: str,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
) -> Optional[ScenarioModel]:
    narrative = generate_narative(setting, model)
    print(narrative.model_dump_json(indent=2))

    full_characters = generate_full_characters(narrative)
    for ch in full_characters:
        print(f"======= {ch} ======")
        print(full_characters[ch].model_dump_json(indent=2))
    return None
