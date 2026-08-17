from textual.app import App

from pygame import mixer

from UI.dialogs import PauseScreen, QuitScreen
from UI.main_menu import MainMenu
from UI.station import StationScreen
from game.game import Game


class TheApp(App[int]):
    @staticmethod
    def start_game() -> StationScreen:
        mixer.init()

        game = Game("Detective")
        if not game.load_level("case01"):
            print("Failed to load level")
            exit(-1)

        audio = {
            "type": mixer.Sound("data/audio/type.wav"),
            "new_msg": mixer.Sound("data/audio/new_msg.wav"),
        }

        audio["type"].set_volume(0.2)
        return StationScreen(game, audio)
    
    SCREENS = {
        "main": MainMenu,
        "game": start_game,
        "quit": QuitScreen,
        "pause": PauseScreen,
    }



    def on_mount(self) -> None:
        self.title = "Detective Story"
        self.push_screen("main")


if __name__ == "__main__":
    app = TheApp()
    app.run()
