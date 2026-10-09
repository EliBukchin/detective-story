import os
from platformdirs import user_data_dir

from game.game import Settings
from game.mixer import Mixer


class AppBase:
    def __init__(self):
        self.game_dir = user_data_dir("Detective Story")
        os.makedirs(self.game_dir, exist_ok=True)

        self.settings_file = self.game_dir + "/settings.json"
        self.settings = Settings()
        if os.path.exists(self.settings_file):
            with open(self.settings_file, encoding="utf-8") as f:
                self.settings = Settings.model_validate_json(f.read())
        else:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                f.write(Settings.model_dump_json(self.settings))
        self.mixer = Mixer()
        self.mixer.start()
        self.mixer.play("theme",volume=0.3)
