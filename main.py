from typing import List, Tuple

from textual.app import App, ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Static, Input, ListItem, ListView, Label

from pygame import mixer

from game.game import Game, InteractableType


class ChatApp(App[int]):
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

    def __init__(self):
        super().__init__()

        mixer.init()

        self.game = Game("Detective")
        if not self.game.load_level("case01"):
            print("Failed to load level")
            exit(-1)

        self.characters = self.game.get_characters()
        self.items = self.game.get_items()
        self.chat_data: dict[Tuple[str, InteractableType], List[str]] = {}
        for c in self.characters:
            self.chat_data[(c, InteractableType.PERSON)] = []
        for c in self.items:
            self.chat_data[(c, InteractableType.ITEM)] = []

        self.sounds = {
            "type": mixer.Sound("data/audio/type.wav"),
            "new_msg": mixer.Sound("data/audio/new_msg.wav"),
        }

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Static("Terminal Chat v1.0", id="header-area")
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
        self.set_interval(0.1, self.update)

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
                    if target[1] == InteractableType.PERSON:
                        ch.update(self.characters[target[0]][0])
                    elif target[1] == InteractableType.ITEM:
                        ch.update(self.items[target[0]])
                    break

            full_text = "\n".join(self.chat_data[target]) + "\n"
            history_log.update(full_text)

            title = self.query_one("#header-area", Static)
            if target[1] == InteractableType.PERSON:
                title.content = f"[bold red]{self.characters[target[0]][0]}[/bold red] {self.characters[target[0]][1]}"
            elif target[1] == InteractableType.ITEM:
                title.content = (
                    f"Inspecting [bold red]{self.items[target[0]]}[/bold red]"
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
            if target[1] == InteractableType.PERSON:
                formatted_answer_start = (
                    f"[bold red]{self.characters[target[0]][0]}:[/bold red]"
                )
            elif target[1] == InteractableType.ITEM:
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
        time_s, events = self.game.update()
        if len(events) > 0:
            for e in events:
                item = self.query_one(f"#{e.source[0]}", ListItem)
                if item:
                    if e.source[1] == InteractableType.PERSON:
                        if e.source[0] in self.characters:
                            for ch in item.children:
                                if isinstance(ch, Label):
                                    ch.update(self.characters[e.source[0]][0] + "*")
                                    break
                            item.add_class("highlighted")
                            self.chat_data[e.source].append(
                                f"[bold red]{self.characters[e.source[0]][0]}:[/bold red] {e.message}"
                            )
                            self.sounds["new_msg"].play()
                    # TODO: add for ITEM
        clock.update(time_s)


if __name__ == "__main__":
    app = ChatApp()
    app.run()
