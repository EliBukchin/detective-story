from datetime import datetime
from typing import Callable, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel, Field, field_validator

import ollama
import json

DATE_TIME_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$"


# TODO: the cases correlate to much with poisoning

def validate_case_datetime(v: str) -> str:
    try:
        datetime.strptime(v, "%Y-%m-%d %H:%M")
    except ValueError as e:
        raise ValueError(
            f"Invalid datetime '{v}'. Must be formatted strictly as 'YYYY-MM-DD HH:MM' with valid calendar date and time: {e}"
        )
    return v


# --- General Information ---


class GeneralInfo(BaseModel):
    start_time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="Starting timestamp of the investigation in 'YYYY-MM-DD HH:MM' format, set shortly after the incident occurred.",
    )
    knowledge: str = Field(
        description="Strictly factual, objective background briefing known to all characters and the detective. Must NOT be poetic, literary, or thematic prose. State concrete facts: organization names, project/merger details, victim identity and title, exact timeline of collapse/death, known health conditions/medications, and public workplace rumors.",
    )
    solution: str = Field(
        description="The complete objective truth and canonical solution of the crime: who did it, their motive, the precise physical, chemical, or mechanical chain reaction or method of death/crime, and where key evidence was discarded.",
    )
    introduction: str = Field(
        description="Opening briefing narrative presented to the detective at the start of the investigation, summarizing the setting, the sudden incident, the lockdown state, and initial directives.",
    )

    @field_validator("start_time")
    @classmethod
    def check_start_time(cls, v: str) -> str:
        return validate_case_datetime(v)

    @field_validator("knowledge")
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


# --- Character Sub-Models ---


class RelationshipModel(BaseModel):
    attitude: str = Field(
        description="First-person statement ('I ...') detailing this character's personal feelings, emotional bias, trust level, or grievances toward the other character."
    )
    known_facts: str = Field(
        description="Objective facts, specific observations, or shared interactions that this character personally knows regarding the other character on the day of the incident (e.g., role, meals, meetings, arguments observed)."
    )


class TimelineEntry(BaseModel):
    time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="Timestamp in 'YYYY-MM-DD HH:MM' format indicating when the action occurred, strictly chronological throughout the character's day.",
    )
    action: str = Field(
        description="First-person statement ('I ...') recounting the character's physical action, movement, observation, or conversation at this time."
    )
    thought: str = Field(
        description="First-person internal monologue revealing the character's private emotions, anxieties, hidden motives, or reactions to the action."
    )

    @field_validator("time")
    @classmethod
    def check_time(cls, v: str) -> str:
        return validate_case_datetime(v)


class EventContent(BaseModel):
    entry: Optional[str] = Field(
        default=None,
        description="Short notification headline or alert message displayed to the detective when this update triggers during gameplay (e.g., 'I have the autopsy results').",
    )
    content: str = Field(
        description="Detailed narrative revelation, forensic report, or dialogue update delivered when the event triggers."
    )


class CharacterEvent(BaseModel):
    time: str = Field(
        pattern=DATE_TIME_PATTERN,
        description="Scheduled in-game timestamp in 'YYYY-MM-DD HH:MM' format when this narrative event triggers during the investigation (must occur after start_time).",
    )
    effects: Dict[str, EventContent] = Field(
        description="Dictionary mapping character snake_case keys (e.g., 'first_last') to the EventContent delivered to them when the event fires."
    )

    @field_validator("time")
    @classmethod
    def check_time(cls, v: str) -> str:
        return validate_case_datetime(v)


class CharacterModel(BaseModel):
    name: str = Field(
        description="Full display name of the character (e.g., 'Claire Smith')."
    )
    description: str = Field(
        description="Professional job title, role, and organizational affiliation (e.g., 'Office Manager and Executive Secretary, MKO')."
    )
    is_victim: bool = Field(
        default=False,
        description=(
            "Set to True ONLY for the victim of the crime. "
            "The victim character is included for cross-referencing but is NOT interactable during the investigation. "
            "Exactly one character in the case must have is_victim=true."
        ),
    )
    victim_relationship: Optional[RelationshipModel] = Field(
        default=None,
        description=(
            "This character's personal attitude toward and factual knowledge of the victim on the day of the incident. "
            "MUST be filled for every non-victim character. "
            "Do NOT include the victim as an entry in 'relationships'; put that info here instead."
        ),
    )
    relationships: Optional[Dict[str, RelationshipModel]] = Field(
        default=None,
        description=(
            "Dictionary mapping OTHER (non-victim) character snake_case keys to this character's relationship perspectives and known facts about them. "
            "Do NOT include the victim's key here — use 'victim_relationship' for that."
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


# --- Item Model ---


class ItemModel(BaseModel):
    name: str = Field(
        description="Descriptive, human-readable name of the physical item or piece of evidence (e.g., 'Salami Wrapper', 'Empty Prescription Bottle')."
    )
    found_at: str = Field(
        description="Specific physical location, container, or room where the item can be discovered and examined (e.g., 'Bathroom trashcan', 'CEO's Desk Drawer', 'Kitchen Floor Bin')."
    )
    properties: str = Field(
        description="Detailed sensory and physical inspection description of the item when examined by the detective, including physical condition, markings, timestamps, handwriting, subtle forensic clues, or plausible red herrings."
    )


# --- Root Case Model ---


class CaseModel(BaseModel):
    general: GeneralInfo = Field(
        description="General scenario briefing, timeline start, global lore, and canonical solution."
    )
    characters: Dict[str, CharacterModel] = Field(
        description="Dictionary mapping character snake_case identifiers (e.g., 'john_smith') to their full character profile."
    )
    items: Dict[str, ItemModel] = Field(
        description="Dictionary mapping item snake_case identifiers (e.g., 'salami_wrapper', 'stained_napkin') to their detailed item definition."
    )


# ----- Helper models --------


class NarrativeBlueprint(BaseModel):
    general: GeneralInfo = Field(
        description="Core case overview, initial timestamp, background lore, and canonical solution."
    )
    character_roles: Dict[str, str] = Field(
        description="Key-value pairs mapping (minimum 5) character snake_case identifiers (e.g., 'first_last') to their narrative role or title (e.g., 'Office Manager', 'Project Manager', 'Consulting Pathologist')."
    )


class AuditReport(BaseModel):
    is_logically_sound: bool = Field(
        description="True if cause of death, timelines, locations, and clues are 100% consistent."
    )
    timeline_contradictions: List[str] = Field(
        description="List of timestamp or character location mismatches."
    )
    clue_gaps: List[str] = Field(
        description="List of clues that are missing, placed illogically, or lack clear connection to the crime."
    )
    suggested_corrections: List[str] = Field(
        description="Specific instructions to fix plot holes during re-synthesis."
    )


class WorldStatePayload(BaseModel):
    items: Dict[str, ItemModel] = Field(
        description="Dictionary mapping item snake_case keys (e.g. 'salami_wrapper', 'trash_receipts', 'desk_calendar', 'empty_pill_bottle') to their detailed ItemModel definitions."
    )
    timelines: Dict[str, List[TimelineEntry]] = Field(
        description="Dictionary mapping EVERY character's snake_case key to their chronological list of more than 8 TimelineEntry items."
    )
    events: Optional[Dict[str, List[CharacterEvent]]] = Field(
        default=None,
        description="Optional dictionary mapping character snake_case keys (e.g. 'maer_ghordi') to scheduled dynamic narrative events (such as autopsy/toxicology reports/postponed reaction).",
    )


T = TypeVar("T", bound=BaseModel)


def call_ollama_structured(
    model: str,
    messages: List[Dict[str, str]],
    response_schema: Type[T],
    retries: int = 3,
) -> T:
    for attempt in range(retries):
        try:
            res = ollama.chat(  # pyright: ignore[reportUnknownMemberType]
                model=model,
                messages=messages,
                format=response_schema.model_json_schema(),
                options={"temperature": 0.6, "num_ctx": 8192},
            )
            return response_schema.model_validate_json(res["message"]["content"])
        except Exception as e:
            if attempt == retries - 1:
                raise RuntimeError(
                    f"Failed schema generation after {retries} attempts: {e}"
                )
    raise RuntimeError(f"Failed schema generation after {retries} attempts")


# --- Step 1: Core Blueprint Pass ---
def pass_1_generate_blueprint(
    model: str, theme_hint: Optional[str] = None
) -> NarrativeBlueprint:
    system_prompt = (
        "You are an expert detective mystery author and master puzzle architect. "
        "Your mission is to construct a sophisticated, multi-layered mystery blueprint with a rich ensemble of characters, "
        "strictly factual institutional lore, and a fair-play puzzle structure.\n\n"
        "CRITICAL REQUIREMENT FOR 'knowledge':\n"
        "- The 'knowledge' field MUST be purely factual, concrete, and objective briefing information. "
        "DO NOT write literary descriptions, atmospheric mood words, poetic tropes, or novelistic prose (e.g. do NOT write 'Slow-burn psychological dread; aesthetic obsession...').\n"
        "- Write 2 to 3 substantive paragraphs of hard factual background modeled after a real-world corporate or institutional incident:\n"
        "  * Concrete organization names and industry (e.g., 'MKO is a premier military security firm specializing in satellite communications...').\n"
        "  * The specific high-stakes business deal, technical presentation, audit, or merger occurring today.\n"
        "  * The victim: full name, executive role, known chronic medical conditions or daily prescription medications (e.g., 'managed bipolar disorder with Lithium'), and reputation.\n"
        "  * The incident: exact timestamp when victim collapsed, ambulance arrival, hospital pronouncement of death, and office rumors of food poisoning or illness.\n\n"
        "Key Design Principles:\n"
        "1. Realism & Nuance: Avoid cartoonish villains. Motives should stem from authentic human pressures: desperate panic over an impending deadline, fear of career destruction, cover-ups of corner-cutting, financial ruin, or toxic professional rivalry.\n"
        "2. Multi-Stage Causal Chain: The cause of death or crime must involve a realistic, plausible chain reaction or fatal synergy (e.g., deliberate tampering or spoiled food triggering severe dehydration and fatal toxicity with pre-existing medication, chemical cross-reactions, or subtle mechanical sabotage masked as an accident).\n"
        "3. Ensemble Cast (6 to 8 Roles): Design a rich workplace or institutional ecosystem featuring leadership, engineering/specialists, administrative staff, support/cleaning staff, external partners or clients, and a consulting medical examiner/pathologist.\n"
        "4. Strict Format: All dates and timestamps must strictly adhere to 'YYYY-MM-DD HH:MM' format."
    )
    user_prompt = (
        "Construct a detailed mystery plot blueprint with the following comprehensive components:\n\n"
        "1. 'start_time': String strictly formatted as 'YYYY-MM-DD HH:MM' (e.g., '2026-09-20 20:13'), set shortly after the victim's collapse/death when the detective begins the investigation.\n\n"
        "2. 'knowledge': 2 to 3 paragraphs of PURELY FACTUAL, CONCRETE briefing lore (DO NOT write literary descriptions, tropes, or novel blurbs):\n"
        "   - Formal names of organizations, departments, and specific technologies/products involved.\n"
        "   - The critical business milestone or presentation scheduled for today.\n"
        "   - The victim's exact name, job title, and known chronic medical conditions or daily prescriptions.\n"
        "   - The exact timeline of the collapse: time of incident, ambulance transport time, death pronouncement, and initial public rumors.\n\n"
        "3. 'solution': The complete canonical truth of the crime for the game's internal solution:\n"
        "   - The exact perpetrator and their specific, desperate or calculated motive.\n"
        "   - The step-by-step physical and biological chain reaction of how the crime occurred (how seemingly minor actions or tampering escalated into a lethal event).\n"
        "   - Exact disposal of evidence: where incriminating packaging, tools, tampered food, or altered notes were hidden or discarded.\n"
        "   - Why key suspects look guilty but are actually innocent (explaining their suspicious behavior).\n\n"
        "4. 'introduction': Atmospheric case briefing delivered to the player/detective summarizing the scene, lockdown status, suspect holding room, and incoming autopsy.\n\n"
        "5. 'character_roles': A dictionary mapping minimum of 5 character snake_case keys (e.g. 'first_last') to their specific job title and role narrative."
    )
    if theme_hint:
        user_prompt += f"\n\nTheme & Setting Hint: {theme_hint}"

    return call_ollama_structured(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        NarrativeBlueprint,
    )


# --- Step 2: Characters & Relationships Pass ---
def pass_2_generate_characters(
    model: str, blueprint: NarrativeBlueprint
) -> Dict[str, CharacterModel]:
    system_prompt = (
        "You are an elite character designer and psychological profiler for detective fiction. "
        "Your goal is to create a deeply realized, multi-dimensional ensemble where every character feels authentic, flawed, and distinctive.\n\n"
        "Key Character Guidelines:\n"
        "- Distinct Voice & Perspective: Avoid generic personalities. Give each character specific habits, speech tendencies, occupational pride, and personal stressors.\n"
        "- Layered Psychological Stakes: Innocent characters are not saints; they have petty secrets, shameful mistakes, office gossip, or conflicts of interest that make them anxious or defensive during questioning.\n"
        "- The Culprit: Should have believable self-preservation instincts, internal rationalizations, panic, and a calculated strategy to deflect suspicion onto others.\n"
        "- 360-Degree Relationships: Every character must have an explicit relationship attitude and known facts toward every other character in the cast."
    )
    user_prompt = (
        f"Based on this plot blueprint:\n{blueprint.general.model_dump_json(indent=2)}\n\n"
        f"Roles to generate ({len(blueprint.character_roles)} characters): {json.dumps(blueprint.character_roles, indent=2)}\n\n"
        "Generate a complete character profile for EVERY defined character key with:\n\n"
        "1. 'name': Full realistic display name.\n"
        "2. 'description': Exact professional role, title, and organizational affiliation.\n"
        "3. 'inner_voice': Rich multi-paragraph internal monologue revealing:\n"
        "   - Their genuine personality, background, and secret agenda.\n"
        "   - Concrete day-of-incident details: their specific lunch or coffee order, personal tasks, errands, and what they ate or drank (essential for alibis).\n"
        "   - Specific suspicious interactions they witnessed or arguments they overheard today.\n"
        "   - What they are desperate to hide or defensive about during interrogation.\n"
        "   - If guilty, their internal panic, frantic rationalization of their actions, and deflection plan.\n"
        "4. 'relationships': Comprehensive cross-character relationship matrix:\n"
        "   - MUST include an entry for EVERY other character in the case.\n"
        "   - 'attitude': First-person ('I ...') emotional stance, interpersonal history, and level of trust or friction.\n"
        "   - 'known_facts': Concrete, objective observations about that person's actions, whereabouts, or behavior today.\n"
        "5. 'knowledge': For specialist roles (e.g. consulting pathologist / medical examiner), provide rich preliminary examination findings (e.g. dehydration signs, body temperature, burns, lack of blunt trauma). Null for general characters.\n"
        "6. 'timeline': Set to empty list [] (timelines will be synthesized in Step 3)."
    )

    class CharacterDictWrapper(BaseModel):
        characters: Dict[str, CharacterModel] = Field(
            description="Dictionary mapping character snake_case keys to their complete, detailed character persona models."
        )

    result = call_ollama_structured(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        CharacterDictWrapper,
    )

    # Validate character profiles
    for char_key, char_data in result.characters.items():
        if len(char_data.inner_voice.strip().split()) < 25:
            raise ValueError(
                f"Character '{char_key}' has too short an inner voice. Must be a detailed multi-paragraph monologue."
            )

    return result.characters


# --- Step 3: Timelines & Items Pass ---
def pass_3_generate_world_state(
    model: str,
    blueprint: NarrativeBlueprint,
    characters: Dict[str, CharacterModel],
    corrections: Optional[List[str]] = None,
) -> CaseModel:
    system_prompt = (
        "You are a master mystery worldbuilder, timeline coordinator, and physical evidence designer. "
        "Your task is to synthesize synchronized, timestamped character movements and a rich network of tangible physical clues.\n\n"
        "MANDATORY REQUIREMENT FOR TIMELINES:\n"
        "- You MUST generate a detailed chronological timeline (8 to 14 TimelineEntry items) for EVERY single character listed below.\n"
        "- Timelines must NEVER be empty. Do NOT skip any character.\n"
        "- Every single timestamp must strictly follow 'YYYY-MM-DD HH:MM' format matching the scenario date.\n"
        "- Actions and locations across characters must be synchronized (if Character A meets Character B at 11:30 in the kitchen, both characters' timelines must reflect that meeting)."
    )
    user_prompt = (
        f"Case Blueprint:\n{blueprint.general.model_dump_json(indent=2)}\n\n"
        f"Characters to generate timelines for ({len(characters)} total):\n"
        f"{json.dumps({k: {'name': v.name, 'role': v.description, 'inner_voice_summary': v.inner_voice[:200]} for k, v in characters.items()}, indent=2)}\n\n"
        "Synthesize the complete physical world state and timelines:\n\n"
        "1. Synchronized Character Timelines ('timelines'):\n"
        "   - You MUST provide an entry in the 'timelines' dictionary for EVERY character key above.\n"
        "   - For each character, provide 8 to 14 chronological 'TimelineEntry' items throughout the day leading up to and after the incident.\n"
        "   - 'time': MUST strictly follow 'YYYY-MM-DD HH:MM' format matching the scenario date.\n"
        "   - 'action': First-person ('I ...') describing concrete physical movements, specific rooms/locations visited, interactions with colleagues, errands run, and food/drinks consumed.\n"
        "   - 'thought': First-person internal monologue revealing the character's real-time mindset, hidden motives, anxieties, or suspicious observations.\n"
        "   - Strict Cross-Timeline Synchronization: If Character A visits the kitchen or meets Character B at 11:30, Character B's timeline MUST record being at the kitchen or meeting Character A at 11:30! Characters cannot be in two places at once.\n\n"
        "2. Rich Physical Evidence & Items ('items'):\n"
        "   - Generate 10 to 16 diverse physical items using snake_case keys (e.g., 'discarded_wrapper', 'trash_receipts', 'desk_calendar', 'empty_pill_bottle', 'water_tumbler', 'cleaning_log').\n"
        "   - Include evidence from multiple complementary categories:\n"
        "     * Incriminating evidence: Discarded packaging, tampered items, chemical/toxic residue, hidden wrappers.\n"
        "     * Motive evidence: Personal calendars with circled deadlines/handwritten notes, denied request forms, aggressive email printouts, invitation cards.\n"
        "     * Alibi & routine records: Food delivery receipts with itemized orders and timestamps, shared calendar exports, sign-in sheets, maintenance checklists.\n"
        "     * Victim condition clues: Rapidly emptied water glasses (indicating severe dehydration/thirst), empty prescription bottles with dosage instructions.\n"
        "     * Plausible red herrings: Dropped antacids, white powder residue from dropped pills, misplaced equipment.\n"
        "   - 'found_at': Specific, believable room or container where characters actually traveled (e.g., 'Bathroom trashcan under paper towels', 'Kitchen Floor Bin', 'Conference Room table near Dave's seat').\n"
        "   - 'properties': Detailed sensory inspection text including physical condition, manufacturer markings, expiration dates, timestamps, handwriting, subtle clues, and forensic hints.\n\n"
        "3. Dynamic Forensic Events ('events'):\n"
        "   - For specialist roles (e.g. pathologist / medical examiner), include a scheduled 'CharacterEvent' with 'time' set in 'YYYY-MM-DD HH:MM' strictly after 'start_time'.\n"
        "   - The event's 'effects' must map to the specialist key with 'entry' (e.g. 'I have the autopsy results') and 'content' providing the definitive toxicological/autopsy findings that confirm the biological mechanism of death."
    )
    if corrections:
        user_prompt += (
            f"\n\nCRITICAL FIXES REQUIRED FROM PREVIOUS AUDIT:\n"
            + "\n".join(f"- {c}" for c in corrections)
        )

    payload = call_ollama_structured(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        WorldStatePayload,
    )

    # Validate that every character has a populated timeline
    missing_or_empty_timelines: list[str] = []
    for char_key in characters:
        char_timeline = payload.timelines.get(char_key, [])
        if len(char_timeline) == 0:
            missing_or_empty_timelines.append(char_key)
        else:
            characters[char_key].timeline = char_timeline

    if missing_or_empty_timelines:
        raise ValueError(
            f"The following characters are missing timeline entries: {missing_or_empty_timelines}. Every character must have 8 to 14 timeline entries."
        )

    # Attach dynamic events
    if payload.events:
        for char_key, events_list in payload.events.items():
            if char_key in characters:
                characters[char_key].events = events_list

    if len(payload.items) == 0:
        raise ValueError("No physical evidence items were generated.")

    return CaseModel(
        general=blueprint.general,
        characters=characters,
        items=payload.items,
    )


# --- Step 4: Verification & Logical Audit Pass ---
def pass_4_audit_scenario(model: str, case: CaseModel) -> AuditReport:
    system_prompt = (
        "You are an exacting forensic mystery auditor, timeline verification specialist, and fair-play critic. "
        "Your task is to relentlessly scrutinize the complete case for logical consistency, temporal contradictions, "
        "forensic feasibility, and puzzle solvability. Flag any plot holes or discrepancies so they can be fixed."
    )
    user_prompt = (
        f"Audit this complete detective case for logical consistency and depth:\n{case.model_dump_json(indent=2)}\n\n"
        "Perform an exhaustive forensic review across all 6 core criteria:\n"
        "1. Date & Time Validation: Ensure every timestamp in 'general.start_time', character timelines, and events is strictly formatted as 'YYYY-MM-DD HH:MM' in ascending chronological order.\n"
        "2. Cast Breadth & Depth: Confirm 6 to 8 distinct characters exist, each with a complete relationship matrix, rich inner voice, and detailed timeline.\n"
        "3. Timeline Synchronization & Location Coherence: Ensure characters never teleport or appear in two places at once. Interacting characters must mutually record shared sightings, meetings, and arguments at the exact same timestamp.\n"
        "4. Causal & Forensic Mechanism: Verify that the cause of death or lethal chain reaction is scientifically and medically plausible, fully explained in the solution, and supported by the autopsy report and physical evidence.\n"
        "5. Evidence Placement & Connectivity: Verify that 10 to 16 items exist in locations characters legitimately visited, with clues linking motive, opportunity, and method to the true culprit without contradictions.\n"
        "6. Fair-Play Solvability: Confirm the player/detective can logically deduce the true culprit, motive, and method solely through character interrogations and item inspections without guesswork or unmentioned facts."
    )

    return call_ollama_structured(
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        AuditReport,
    )


# --- Main Pipeline Orchestrator ---
def generate_case(
    model: str,
    theme_hint: Optional[str] = None,
    max_audit_iterations: int = 2,
    progress: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> CaseModel:
    """Generates a validated mystery case using a multi-pass process with optional progress logging[cite: 2]."""

    def notify(message: str):
        if progress:
            print(f"[CaseGenerator] {message}")
        if progress_callback:
            progress_callback(message)

    notify("Step 1/4: Generating narrative blueprint...")
    blueprint = pass_1_generate_blueprint(model, theme_hint)

    notify(
        f"Step 2/4: Generating characters ({len(blueprint.character_roles)} roles defined)..."
    )
    characters = pass_2_generate_characters(model, blueprint)

    notify("Step 3/4: Synthesizing world state, items, and character timelines...")
    case = pass_3_generate_world_state(model, blueprint, characters)

    for iteration in range(1, max_audit_iterations + 1):
        notify(
            f"Step 4/4 (Audit Pass {iteration}/{max_audit_iterations}): Checking scenario validity..."
        )
        audit = pass_4_audit_scenario(model, case)

        if audit.is_logically_sound:
            notify("Audit complete: Scenario is logically sound.")
            break

        notify(
            f"Audit flagged issues ({len(audit.timeline_contradictions)} timeline mismatches, "
            f"{len(audit.clue_gaps)} clue gaps). Applying fixes..."
        )
        corrections = audit.suggested_corrections + audit.timeline_contradictions

        notify("Regenerating world state with audit feedback...")
        case = pass_3_generate_world_state(
            model, blueprint, characters, corrections=corrections
        )

    notify("Case generation finished successfully.")
    return case


if __name__ == "__main__":

    def progress(msg: str):
        print(msg)

    the_case = generate_case(
        "gemma4:e2b",
        "murder at the art gallery",
        10,
        True,
        progress_callback=progress,
    )

    with open("data/case01.json", "w") as f:
        f.write(the_case.model_dump_json())
