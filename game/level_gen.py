from typing import Callable, Dict, Optional, List, Type, TypeVar
from pydantic import BaseModel, Field
import ollama

from .level import ScenarioModel, GeneralInfo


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


def generage_scenario(
    setting: str,
    model: str = "gemma4:e2b",
    progress: Optional[Callable[[str], None]] = None,
) -> Optional[ScenarioModel]:
    narrative = generate_narative(setting, model)
    print(narrative.model_dump_json(indent=2))
    return None
