import os
from typing import Callable, Optional
import ollama
from platformdirs import user_data_dir
from textual import work

from game.mixer import Mixer
from game.settings import Settings


class AppBase:
    @work(exclusive=True)
    async def load(self, on_finish: Callable[[bool], None]):
        try:
            self.game_dir = user_data_dir("Detective Story")
            os.makedirs(self.game_dir, exist_ok=True)

            self.settings_file = self.game_dir + "/settings.json"
            self.settings = Settings()
            if os.path.exists(self.settings_file):
                with open(self.settings_file, encoding="utf-8") as f:
                    self.settings = Settings.model_validate_json(f.read())
                self.validate_settings()
            else:
                self.validate_settings()
                with open(self.settings_file, "w", encoding="utf-8") as f:
                    f.write(Settings.model_dump_json(self.settings))

            self.mixer = Mixer(self.settings)

            self.narrator_voice_id = self.mixer.tts.find_speaker(
                self.settings.narrator_voice
            )

            self.mixer.play("music", "theme")
            await ollama.AsyncClient().generate(self.settings.preffered_model, "")
            on_finish(True)
        except:
            on_finish(False)

    def validate_settings(self, progress: Optional[Callable[[str], None]] = None):
        found_input = False
        found_output = False
        audio = Mixer.get_devices()

        for audio_api in audio:
            if self.settings.audio_input_device in audio[audio_api].devices:
                found_input = True
            if self.settings.audio_output_device in audio[audio_api].devices:
                found_output = True

        if not found_input and self.settings.audio_input_device != -1:
            self.settings.audio_input_device = Mixer.get_default_input_device()
        if not found_output and self.settings.audio_output_device != -1:
            self.settings.audio_output_device = Mixer.get_default_output_device()

        if self.settings.preffered_model not in Settings.list_models():
            if not Settings.download_model(self.settings.preffered_model, progress):
                if progress:
                    progress(
                        f"Prefered model '{self.settings.preffered_model}' not found, reverting to: '{Settings().preffered_model}'"
                    )
                self.settings.preffered_model = Settings().preffered_model
                if self.settings.preffered_model not in Settings.list_models():
                    if not Settings.download_model(
                        self.settings.preffered_model, progress
                    ):
                        raise ValueError(
                            f"Model not found (online): '{self.settings.preffered_model}'"
                        )
