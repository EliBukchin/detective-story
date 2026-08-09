from typing import List, Optional

from textual.app import App, ComposeResult
from textual.screen import Screen, ModalScreen
from textual.containers import Container, Vertical, VerticalScroll, Grid
from textual.widgets import Button, Static, Input, ListItem, ListView, Label

from pygame import mixer

from game.game import Game, InteractableType, Interactable

class QuitScreen(ModalScreen[bool]):
    CSS = """QuitScreen {
                align: center middle;
            }

            #dialog {
                grid-size: 2;
                grid-gutter: 1 2;
                grid-rows: 1fr 3;
                padding: 0 1;
                width: 60;
                height: 11;
                border: thick $background 80%;
                background: $surface;
            }

            #question {
                column-span: 2;
                height: 1fr;
                width: 1fr;
                content-align: center middle;
            }

            Button {
                width: 100%;
            }
    """


    def compose(self) -> ComposeResult:
        yield Grid(
            Label("Are you sure you want to quit?", id="question"),
            Button("Quit", variant="error", id="quit"),
            Button("Cancel", variant="primary", id="cancel"),
            id="dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "quit":
            self.dismiss(True)
        else:
            self.dismiss(False)

class PauseScreen(ModalScreen[bool]):
    CSS = """
        PauseScreen {
            layout: vertical; 
        }

        #menu-container {
            height: 50%;
            width: 100%;
            align: center middle; 
        }

        #menu-container > Vertical {
            width: 30; 
            height: auto;
        }

        Button {
            width: 100%;
            margin-bottom: 1;
        }
    """

    BINDINGS = [("escape", "pause", "Quit Application")]

    def compose(self) -> ComposeResult:
            with Container(id="menu-container"):
                with Vertical():
                    yield Button("Resume", id="resume")
                    yield Button("Maun menu", id="main_menu")

    
    def on_button_pressed(self, event : Button.Pressed) -> None:
        if event.button.id == "resume":
            self.dismiss(False)
        else:
            self.dismiss(True)

    def action_pause(self) -> None:
        self.dismiss(False)

    def on_mount(self) -> None:
            self.query_one("#resume").focus()

class MainMenu(Screen[int]):
    CSS = """
        MainMenu {
            layout: vertical; 
        }

        #title-container {
            height: 50%;
            width: 100%;
            align: center middle; 
        }

        #title-container Label {
            text-style: bold;
        }

        #menu-container {
            height: 50%;
            width: 100%;
            align: center middle; 
        }

        #menu-container > Vertical {
            width: 30; 
            height: auto;
        }

        Button {
            width: 100%;
            margin-bottom: 1;
        }
    """

    def compose(self) -> ComposeResult:
        with Container(id="title-container"):
            yield Label("Detective Story")
        with Container(id="menu-container"):
            with Vertical():
                yield Button("Solve A case!", id="play")
                yield Button("Exit", id="exit")

    

    def on_button_pressed(self, event : Button.Pressed) -> None:
        if event.button.id == 'play':
            self.app.push_screen("game") # pyright: ignore[reportUnknownMemberType]
        elif event.button.id == 'exit':
            # TODO: just quit if no game is playing
            def quit_callback(quit: Optional[bool]) -> None:
                if quit:
                    self.app.exit(0) # pyright: ignore[reportUnknownMemberType]

            self.app.push_screen(QuitScreen(), quit_callback) # pyright: ignore[reportUnknownMemberType]

class GameScreen(Screen[int]):
    CSS = """
    #main-container {
        layout: grid;
        grid-size: 2 2;
        grid-columns: 3fr 1fr;
    }
    #top-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
        height: 3;
    }
    #info-holder {
        row-span: 2;
    }
    #info {
        border: tall $primary;
        background: $surface;
        padding: 0 1;
    }
    #user-list { border: tall $secondary; }
    #item-list { border: tall $secondary; }
    #header-area { height: 3; content-align: center middle; }
    #clock { height: 3; content-align: center middle;  border: round lightblue; }
    #input-area { dock: bottom; }

    .highlighted {
        background: $accent
    }
    """

    BINDINGS = [("escape", "pause", "Pause game")]

    def __init__(self):
        super().__init__()

        mixer.init()

        self.game = Game("Detective")
        if not self.game.load_level("case01"):
            print("Failed to load level")
            exit(-1)

        self.characters = self.game.get_characters()
        self.items = self.game.get_items()
        self.chat_data: dict[Interactable, List[str]] = {}
        for c in self.characters:
            self.chat_data[Interactable(c, InteractableType.PERSON)] = []
        for c in self.items:
            self.chat_data[Interactable(c, InteractableType.ITEM)] = []

        self.sounds = {
            "type": mixer.Sound("data/audio/type.wav"),
            "new_msg": mixer.Sound("data/audio/new_msg.wav"),
        }

        self.sounds["type"].set_volume(0.2)

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Static("Interrigation Rooms", id="header-area")
            yield Static("22:00", id="clock")
        with Container(id="main-container"):
            with VerticalScroll(id="info-holder"):
                yield Static(id="info", content=self.game.introduction, expand=True)
            yield ListView(
                *[
                    ListItem(Label(self.characters[id][0]), id=f"char_{id}")
                    for id in self.characters.keys()
                ],
                id="user-list",
            )
            yield ListView(
                *[
                    ListItem(Label(self.items[id]), id=f"item_{id}")
                    for id in self.items.keys()
                ],
                id="item-list",
            )
        yield Input(placeholder="Type message...", id="input-area")

    def on_mount(self) -> None:
        self.query_one("#user-list").focus()
        self.update_clock = self.set_interval(0.1, self.update)

    def action_pause(self) -> None:
        def pause_callback(quit: Optional[bool]) -> None:
            if quit:
                self.update_clock.stop()
                self.app.pop_screen() # pyright: ignore[reportUnknownMemberType]

        self.app.push_screen(PauseScreen(), pause_callback) # pyright: ignore[reportUnknownMemberType]

    def on_list_view_selected(self, event: ListView.Selected):
        """Switch chat view when a name is clicked"""
        user_id = event.item.id or ""
        history_log = self.query_one("#info", Static)

        if user_id.startswith("char_"):
            self.game.speak_to(user_id[5:])
        elif user_id.startswith("item_"):
            self.game.inspect_item(user_id[5:])

        target = self.game.get_interacting_with()
        if target:
            event.item.remove_class("highlighted")
            for ch in event.item.children:
                if isinstance(ch, Label):
                    if target.type == InteractableType.PERSON:
                        ch.update(self.characters[target.key][0])
                    elif target.type == InteractableType.ITEM:
                        ch.update(self.items[target.key])
                    break

            full_text = "\n".join(self.chat_data[target]) + "\n"
            history_log.update(full_text)

            title = self.query_one("#header-area", Static)
            if target.type == InteractableType.PERSON:
                title.content = f"[bold red]{self.characters[target.key][0]}[/bold red] {self.characters[target.key][1]}"
            elif target.type == InteractableType.ITEM:
                title.content = (
                    f"Inspecting [bold red]{self.items[target.key]}[/bold red]"
                )
            inp = self.query_one("#input-area", Input)
            inp.focus()

    async def on_input_submitted(self, event: Input.Submitted):
        """Append 'Me' in green when sending a message"""
        if event.value.strip():
            question = event.value
            event.input.value = ""
            self.run_worker(self.task_interact(question), exclusive=True)

    async def task_interact(self, question: str):
        target = self.game.get_interacting_with()
        if target:
            inp = self.query_one("#input-area", Input)
            inp.disabled = True
            history_log = self.query_one("#info", Static)
            history_scroll = self.query_one("#info-holder", VerticalScroll)

            formatted_msg = f"[bold green]Me:[/bold green] {question}"
            if target.type == InteractableType.PERSON:
                formatted_answer_start = (
                    f"[bold red]{self.characters[target.key][0]}:[/bold red]"
                )
            elif target.type == InteractableType.ITEM:
                formatted_answer_start = "[bold red] => [/bold red]"
            else:
                inp.disabled = True
                return

            self.chat_data[target].append(formatted_msg)
            self.chat_data[target].append(formatted_answer_start)
            history_log.update(
                history_log.content.__str__()
                + formatted_msg
                + "\n"
                + formatted_answer_start
                + " "
            )
            async for part in self.game.interact(question):
                history_log.update(history_log.content.__str__() + part)
                self.chat_data[target][-1] += part
                self.sounds["type"].play()
            history_log.update(history_log.content.__str__() + "\n")
            self.chat_data[target][-1] += "\n"
            inp.disabled = False
            inp.focus()
            history_scroll.scroll_end()

    async def update(self):
        clock = self.query_one("#clock", Static)
        time_s, entries = self.game.update()
        if len(entries) > 0:
            for e in entries:
                item = self.query_one(f"#{e.source.key}", ListItem)
                if item:
                    if e.source.type == InteractableType.PERSON:
                        if e.source.key in self.characters:
                            for ch in item.children:
                                if isinstance(ch, Label):
                                    ch.update(self.characters[e.source.key][0] + "*")
                                    break
                            item.add_class("highlighted")
                            self.chat_data[e.source].append(
                                f"[bold red]{self.characters[e.source.key][0]}:[/bold red] {e.content}"
                            )
                            self.sounds["new_msg"].play()
                    # TODO: add for ITEM
        clock.update(time_s)

class TheApp(App[int]):
    SCREENS = {
        "main": MainMenu,
        "game": GameScreen,
        "quit": QuitScreen,
        "pause": PauseScreen
    }

    def on_mount(self) -> None:
        self.title = "Detective Story"
        self.push_screen("main")

if __name__ == "__main__":
    app = TheApp()
    app.run()
