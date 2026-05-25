from typing import List

from textual.app import App, ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Static, Input, ListItem, ListView, Label
from game.game import Game


class ChatApp(App[int]):
    CSS = """
    #main-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
    }
    #top-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
        height: 3;
    }
    #info {
        border: tall $primary;
        background: $surface;
        padding: 0 1;
        height: 100%
    }
    #user-list { border: tall $secondary; }
    #header-area { height: 3; content-align: center middle; }
    #clock { height: 3; content-align: center middle;  border: round lightblue; }
    #input-area { dock: bottom; }
    """

    def __init__(self):
        super().__init__()

        self.game = Game("Detective")
        if not self.game.load_level("case01"):
            print("Failed to load level")
            exit(-1)

        self.characters = self.game.get_characters()
        self.chat_data: dict[str, List[str]] = {}
        for c in self.characters:
            self.chat_data[c] = []

    def compose(self) -> ComposeResult:
        with Container(id="top-container"):
            yield Static("Terminal Chat v1.0", id="header-area")
            yield Static("22:00", id="clock")
        with Container(id="main-container"):
            with VerticalScroll(id="info-holder"):
                yield Static(id="info", content=self.game.introduction)
            yield ListView(
                *[
                    ListItem(Label(self.characters[id][0]), id=id)
                    for id in self.characters.keys()
                ],
                id="user-list",
            )
        yield Input(placeholder="Type message...", id="input-area")

    def on_mount(self) -> None:
        self.query_one("#user-list").focus()
        self.set_interval(0.1, self.update)

    def on_list_view_selected(self, event: ListView.Selected):
        """Switch chat view when a name is clicked"""
        user_id = event.item.id or ""
        history_log = self.query_one("#info", Static)
        self.game.speak_to(user_id)

        talking_to = self.game.get_talking_to()
        if talking_to:
            full_text = "\n".join(self.chat_data[talking_to])
            history_log.update(full_text)

            title = self.query_one("#header-area", Static)
            title.content = f"[bold red]{self.characters[talking_to][0]}[/bold red] {self.characters[talking_to][1]}"

            inp = self.query_one("#input-area", Input)
            inp.focus()

    async def on_input_submitted(self, event: Input.Submitted):
        """Append 'Me' in green when sending a message"""
        if event.value.strip():
            question = event.value
            event.input.value = ""
            self.run_worker(self.task_talk(question), exclusive=True)

    async def task_talk(self, question: str):
        talking_to = self.game.get_talking_to()
        if talking_to:
            inp = self.query_one("#input-area", Input)
            inp.disabled = True
            history_log = self.query_one("#info", Static)
            formatted_msg = f"[bold green]Me:[/bold green] {question}"
            formatted_answer_start = (
                f"[bold red]{self.characters[talking_to][0]}:[/bold red]"
            )

            self.chat_data[talking_to].append(formatted_msg)
            self.chat_data[talking_to].append(formatted_answer_start)
            history_log.update(
                history_log.content.__str__()
                + formatted_msg
                + "\n"
                + formatted_answer_start
                + " "
            )
            async for part in self.game.talk(question):
                history_log.update(history_log.content.__str__() + part)
                self.chat_data[talking_to][-1] += part
            history_log.update(history_log.content.__str__() + "\n")
            self.chat_data[talking_to][-1] += "\n"
            inp.disabled = False
            inp.focus()

    async def update(self):
        clock = self.query_one("#clock", Static)
        clock.update(self.game.get_time())


if __name__ == "__main__":
    app = ChatApp()
    app.run()
