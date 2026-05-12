from typing import List

from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Static, Input, ListItem, ListView, Label, RichLog
from game.game import Game

# Mock data with Rich formatting tags
CHAT_DATA = {
    "Alice": [
        "[bold cyan]Alice:[/bold cyan] Hey there!",
        "[bold green]Me:[/bold green] Hi Alice, how's it going?",
    ],
    "Bob": [
        "[bold yellow]Bob:[/bold yellow] Did you see the game?",
        "[bold green]Me:[/bold green] Not yet!",
    ],
    "Charlie": [
        "[bold magenta]Charlie:[/bold magenta] Project update is due.",
        "[bold magenta]Charlie:[/bold magenta] You there?",
    ],
}


class ChatApp(App[int]):
    CSS = """
    #main-container {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 3fr 1fr;
    }
    #chat-history {
        border: tall $primary;
        background: $surface;
    }
    #user-list { border: tall $secondary; }
    #header-area { height: 3; content-align: center middle; }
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
        yield Static("Terminal Chat v1.0", id="header-area")
        with Container(id="main-container"):
            # Use RichLog for better history management
            yield RichLog(id="chat-history", highlight=True, markup=True, wrap=True)
            yield ListView(
                *[
                    ListItem(Label(self.characters[id][0]), id=id)
                    for id in self.characters.keys()
                ],
                id="user-list",
            )
        yield Input(placeholder="Type message...", id="input-area")

    def on_list_view_selected(self, event: ListView.Selected):
        """Switch chat view when a name is clicked"""
        user_id = event.item.id or ""
        history_log = self.query_one("#chat-history", RichLog)
        history_log.clear()
        self.game.speak_to(user_id)

        talking_to = self.game.get_talking_to()
        if talking_to:
            for m in self.chat_data[talking_to]:
                history_log.write(m)

            title = self.query_one("#header-area", Static)
            title.content = f"[bold red]{self.characters[talking_to][0]}[/bold red] {self.characters[talking_to][1]}"

    def on_input_submitted(self, event: Input.Submitted):
        """Append 'Me' in green when sending a message"""
        if event.value.strip():
            history_log = self.query_one("#chat-history", RichLog)
            question = event.value
            formatted_msg = f"[bold green]Me:[/bold green] {question}"
            history_log.write(formatted_msg)
            event.input.value = ""

            talking_to = self.game.get_talking_to()
            if talking_to:
                self.chat_data[talking_to].append(formatted_msg)
                response = self.game.talk(question)
                if response:
                    formated_response = f"[bold red]{self.characters[talking_to][0]}:[/bold red] {response}"
                    history_log.write(formated_response)
                    self.chat_data[talking_to].append(formated_response)


if __name__ == "__main__":
    app = ChatApp()
    app.run()


# print("people")
# people = game.get_characters()
# for p in people:
#     print(p)

# while 1:
#     talking_to = game.get_talking_to()
#     if talking_to:
#         print(" => talking to: ", people[talking_to])
#     q = input(":: ")
#     if q.startswith(">"):
#         game.speak_to(q[1:].strip())
#     else:
#         print(">>> ", game.talk(q))
