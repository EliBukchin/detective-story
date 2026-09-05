import os

from platformdirs import user_data_dir

from pygame import mixer

from game.game import Settings


class AppBase:
    def __init__(self):
        self.game_dir = user_data_dir("Detective Story")
        os.makedirs(self.game_dir, exist_ok=True)

        self.settings_file = self.game_dir + "/settings.json"
        self.settings = Settings()
        if os.path.exists(self.settings_file):
            with open(self.settings_file) as f:
                self.settings = Settings.model_validate_json(f.read())
        else:
            with open(self.settings_file, "w") as f:
                f.write(Settings.model_dump_json(self.settings))
        mixer.init()
        self.audio = {
            "type": mixer.Sound("data/audio/type.wav"),
            "new_msg": mixer.Sound("data/audio/new_msg.wav"),
            "theme": mixer.Sound("data/audio/theme.mp3"),
        }

        self.audio["type"].set_volume(0.2)       
        self.audio["theme"].play(-1) 
