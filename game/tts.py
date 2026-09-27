from typing import Dict, Iterable, List
from pydantic import BaseModel, Field

from piper import AudioChunk, PiperVoice, SynthesisConfig
import numpy as np
import json

TONE_WEIGHT = {
    "pitch_weight": 1.0,
    "texture": 1.0,
    "legibility": 1.0,
    "dynamics": 1.0,
    "emotion": 2.0,
    "demeanor": 1.0,
    "cadance": 1.0,
    "intellect": 2.0,
    "tension": 1.0,
    "age": 4.0,
    "gender": 10.0,
    "style": 1.0,
}


class SpeakerTone(BaseModel):
    pitch_weight: float = Field(
        default=-1,
        description="Pitch & Weight (0.0 = Lightest/Thinnest -> 1.0 = Deepest/Thickest)",
    )
    texture: float = Field(
        default=-1,
        description="Acoustic Texture (0.0 = Sharp/Pristine -> 1.0 = Heavily Frictioned)",
    )
    legibility: float = Field(
        default=-1,
        description="Legibility (0.0 = Crisp/Clear -> 1.0 = Muffled)",
    )
    dynamics: float = Field(
        default=-1,
        description="Energy & Dynamics (0.0 = Subdued -> 1.0 = Explosive/High Intensity)",
    )
    emotion: float = Field(
        default=-1,
        description="Emotional Valence (0.0 = Somber/Dark, 0.3 = Calm, -> 1.0 = Upbeat/Bright)",
    )
    demeanor: float = Field(
        default=-1,
        description="Interpersonal Demeanor (0.0 = Strict/Harsh -> 1.0 = Highly Warm/Nurturing)",
    )
    cadance: float = Field(
        default=-1,
        description="Speech Cadence (0.0 = Broken/Halting -> 1.0 = Seamlessly Fluent)",
    )
    intellect: float = Field(
        default=-1,
        description="Intellect & Sophistication (0.0 = Casual/Unrefined -> 1.0 = Refined/Intellectual)",
    )
    tension: float = Field(
        default=-1,
        description="Somatic Tension & State (0.0 = Soft/Weak -> 1.0 = Highly Tensed/Rigid)",
    )
    age: float = Field(
        description="Perceived Age (0.0 = Very Young -> 1.0 = Elderly/Old)",
    )
    gender: float = Field(
        description="Gender Spectrum (0.0 = Strongly Feminine -> 1.0 = Strongly Masculine)",
    )
    style: float = Field(
        default=-1,
        description="Stylistic Affect & Expression (0.0 = Sweet -> 1.0 = Sexy)",
    )


PROP_VALUES = {
    "slightly thin": ("pitch_weight", 0.04999999999999999),
    "thin": ("pitch_weight", 0.0),
    "very thin": ("pitch_weight", -0.050000000000000044),
    "slightly light": ("pitch_weight", 0.275),
    "light": ("pitch_weight", 0.25),
    "very light": ("pitch_weight", 0.22499999999999998),
    "slightly soft": ("pitch_weight", 0.5),
    "soft": ("pitch_weight", 0.5),
    "very soft": ("pitch_weight", 0.5),
    "slightly thick": ("pitch_weight", 0.95),
    "thick": ("pitch_weight", 1.0),
    "very thick": ("pitch_weight", 1.05),
    "slightly clear": ("legibility", 0.04999999999999999),
    "clear": ("legibility", 0.0),
    "very clear": ("legibility", -0.050000000000000044),
    "slightly sharp": ("texture", 0.05),
    "sharp": ("texture", 0.0),
    "very sharp": ("texture", -0.05),
    "slightly muffled": ("legibility", 0.95),
    "muffled": ("legibility", 1.0),
    "very muffled": ("legibility", 1.05),
    "slightly raspy": ("texture", 0.95),
    "raspy": ("texture", 1.0),
    "very raspy": ("texture", 1.05),
    "slightly refreshing": ("dynamics", 0.22999999999999998),
    "refreshing": ("dynamics", 0.2),
    "very refreshing": ("dynamics", 0.16999999999999998),
    "slightly lively": ("dynamics", 0.5),
    "lively": ("dynamics", 0.5),
    "very lively": ("dynamics", 0.5),
    "slightly intense": ("dynamics", 0.725),
    "intense": ("dynamics", 0.75),
    "very intense": ("dynamics", 0.775),
    "slightly powerful": ("dynamics", 0.8600000000000001),
    "powerful": ("dynamics", 0.9),
    "very powerful": ("dynamics", 0.9400000000000001),
    "slightly wild": ("dynamics", 0.95),
    "wild": ("dynamics", 1.0),
    "very wild": ("dynamics", 1.05),
    "slightly dark": ("emotion", 0.04999999999999999),
    "dark": ("emotion", 0.0),
    "very dark": ("emotion", -0.050000000000000044),
    "slightly relaxed": ("emotion", 0.5),
    "relaxed": ("emotion", 0.5),
    "very relaxed": ("emotion", 0.5),
    "slightly bright": ("emotion", 0.95),
    "bright": ("emotion", 1.0),
    "very bright": ("emotion", 1.05),
    "slightly strict": ("demeanor", 0.04999999999999999),
    "strict": ("demeanor", 0.0),
    "very strict": ("demeanor", -0.050000000000000044),
    "slightly modest": ("demeanor", 0.41000000000000003),
    "modest": ("demeanor", 0.4),
    "very modest": ("demeanor", 0.39),
    "slightly sincere": ("demeanor", 0.59),
    "sincere": ("demeanor", 0.6),
    "very sincere": ("demeanor", 0.61),
    "slightly friendly": ("demeanor", 0.77),
    "friendly": ("demeanor", 0.8),
    "very friendly": ("demeanor", 0.8300000000000001),
    "slightly kind": ("demeanor", 0.8600000000000001),
    "kind": ("demeanor", 0.9),
    "very kind": ("demeanor", 0.9400000000000001),
    "slightly reassuring": ("demeanor", 0.95),
    "reassuring": ("demeanor", 1.0),
    "very reassuring": ("demeanor", 1.05),
    "slightly halting": ("cadance", 0.04999999999999999),
    "halting": ("cadance", 0.0),
    "very halting": ("cadance", -0.050000000000000044),
    "slightly fluent": ("cadance", 0.95),
    "fluent": ("cadance", 1.0),
    "very fluent": ("cadance", 1.05),
    "slightly cool": ("intellect", 0.5),
    "cool": ("intellect", 0.5),
    "very cool": ("intellect", 0.5),
    "slightly elegant": ("intellect", 0.815),
    "elegant": ("intellect", 0.85),
    "very elegant": ("intellect", 0.885),
    "slightly intellectual": ("intellect", 0.95),
    "intellectual": ("intellect", 1.0),
    "very intellectual": ("intellect", 1.05),
    "slightly weak": ("tension", 0.04999999999999999),
    "weak": ("tension", 0.0),
    "very weak": ("tension", -0.050000000000000044),
    "slightly calm": ("emotion", 0.35),
    "calm": ("emotion", 0.3),
    "very calm": ("emotion", 0.25),
    "slightly hard": ("tension", 0.725),
    "hard": ("tension", 0.75),
    "very hard": ("tension", 0.775),
    "slightly tensed": ("tension", 0.95),
    "tensed": ("tension", 1.0),
    "very tensed": ("tension", 1.05),
    "slightly young": ("age", 0.04999999999999999),
    "young": ("age", 0.0),
    "very young": ("age", -0.050000000000000044),
    "slightly adult-like": ("age", 0.41000000000000003),
    "adult-like": ("age", 0.4),
    "very adult-like": ("age", 0.39),
    "slightly mature": ("age", 0.59),
    "mature": ("age", 0.6),
    "very mature": ("age", 0.61),
    "slightly middle-aged": ("age", 0.725),
    "middle-aged": ("age", 0.75),
    "very middle-aged": ("age", 0.775),
    "slightly old": ("age", 0.95),
    "old": ("age", 1.0),
    "very old": ("age", 1.05),
    "slightly feminine": ("gender", 0.04999999999999999),
    "feminine": ("gender", 0.0),
    "very feminine": ("gender", -0.050000000000000044),
    "slightly gender-neutral": ("gender", 0.5),
    "gender-neutral": ("gender", 0.5),
    "very gender-neutral": ("gender", 0.5),
    "slightly masculine": ("gender", 0.95),
    "masculine": ("gender", 1.0),
    "very masculine": ("gender", 1.05),
    "slightly sweet": ("style", 0.22999999999999998),
    "sweet": ("style", 0.2),
    "very sweet": ("style", 0.16999999999999998),
    "slightly cute": ("style", 0.41000000000000003),
    "cute": ("style", 0.4),
    "very cute": ("style", 0.39),
    "slightly unique": ("style", 0.6799999999999999),
    "unique": ("style", 0.7),
    "very unique": ("style", 0.72),
    "sexy": ("style", 1.0),
    "very sexy": ("style", 1.05),
    "slightly sexy": ("style", 0.95),
}


class TTS:
    def __init__(self) -> None:
        self.voice = PiperVoice.load(
            "data/tts/en_US-libritts-high.onnx",
            config_path="data/tts/en_US-libritts-high.onnx.json",
            include_alignments=True,
        )
        self.speakers: Dict[int, SpeakerTone] = {}
        speaker_map: Dict[int, int] = {}
        with open("data/tts/en_US-libritts-high.onnx.json", encoding="utf-8") as f:
            data = json.load(f)
            for code, s_id in data["speaker_id_map"].items():
                if isinstance(code, str) and isinstance(s_id, int):
                    speaker_map[int(code[1:])] = s_id
        with open("data/tts/df3_en.csv", encoding="utf-8") as f:
            for l in f.readlines():
                key, props = l.strip().split("|")

                key = int(key)
                props = props.split(",")
                bp: Dict[str, List[float]] = {}
                for p in props:
                    cat, val = PROP_VALUES[p]
                    if cat not in bp:
                        bp[cat] = []
                    bp[cat].append(val)
                tones = dict([(k, float(np.average(bp[k]))) for k in bp])
                if "age" not in tones:
                    tones["age"] = 0.5
                if "gender" not in tones:
                    tones["gender"] = 0.5
                if key in speaker_map:
                    self.speakers[speaker_map[key]] = SpeakerTone(**tones)

    def find_speaker(self, tone: SpeakerTone) -> int:
        best_score: float = 0.0
        result: int = 0
        for s in self.speakers:
            speaker = self.speakers[s]
            diffs: List[float] = []
            for k in speaker.__dict__:
                t_val = float(tone.__dict__[k])
                s_val = float(speaker.__dict__[k])
                if t_val > -0.5 and s_val > -0.5:
                    diffs.append(TONE_WEIGHT[k] * abs(t_val - s_val))
            score = len(diffs) / (np.sum(diffs) + 1)
            if score > best_score:
                best_score = score
                result = s
        return result

    def generate(self, text: str, speaker: int) -> Iterable[AudioChunk]:
        syn_config = SynthesisConfig(
            noise_scale=0.3,
            noise_w_scale=0.2,
            normalize_audio=True,
            speaker_id=speaker,
        )
        return self.voice.synthesize(text, syn_config, include_alignments=True)
