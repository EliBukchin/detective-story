from typing import Callable, List, Optional

import ollama
from pydantic import BaseModel

from game.game_types import SpeakerTone

class Settings(BaseModel):
    preffered_model: str = "gemma4:e2b"
    audio_input_device: int = -2
    audio_output_device: int = -2
    audio_input_level: float = 1.0
    audio_music_output_level: float = 1.0
    audio_sfx_output_level: float = 1.0
    audio_speach_output_level: float = 1.0
    narrator_voice: SpeakerTone = SpeakerTone(
        pitch_weight=0.9,
        texture=0.7,
        legibility=0.0,
        emotion=0.0,
        demeanor=0.0,
        intellect=1.0,
        age=0.5,
        gender=1.0,
    )

    @staticmethod
    def list_models() -> List[str]:
        return [m.model for m in ollama.list().models if m.model is not None]

    @staticmethod
    def download_model(
        model: str, progress: Optional[Callable[[str], None]] = None
    ) -> bool:
        try:
            if progress:
                progress(f"downloading '{model}' model")
            for res in ollama.pull(model, stream=True):
                if progress:
                    progress(f"'{model}': {res.completed}/{res.total}")
        except ollama.ResponseError:
            return False
        return True
