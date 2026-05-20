from typing import List

from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Static, Input, ListItem, ListView, Label
from game.game import Game
from ui.chat import Chat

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
        text-wrap: wrap;
        padding: 0 1;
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
            yield Chat(id="chat-history")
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

    def on_list_view_selected(self, event: ListView.Selected):
        """Switch chat view when a name is clicked"""
        user_id = event.item.id or ""
        history_log = self.query_one("#chat-history", Chat)
        self.game.speak_to(user_id)

        talking_to = self.game.get_talking_to()
        if talking_to:
            full_text = '\n'.join(self.chat_data[talking_to])
            history_log.update(full_text)

            title = self.query_one("#header-area", Static)
            title.content = f"[bold red]{self.characters[talking_to][0]}[/bold red] {self.characters[talking_to][1]}"

            inp = self.query_one("#input-area", Input)
            inp.focus()

    async def on_input_submitted(self, event: Input.Submitted):
        """Append 'Me' in green when sending a message"""
        if event.value.strip():
            question = event.value
            talking_to = self.game.get_talking_to()
            if talking_to:
                history_log = self.query_one("#chat-history", Chat)
                formatted_msg = f"[bold green]Me:[/bold green] {question}"
                formatted_answer_start = f"[bold red]{self.characters[talking_to][0]}:[/bold red]"

                event.input.value = ""

                self.chat_data[talking_to].append(formatted_msg)
                self.chat_data[talking_to].append(formatted_answer_start)
                history_log.append(formatted_msg)
                history_log.append(formatted_answer_start, end=' ')
                async for part in self.game.talk(question):                    
                    history_log.append(part, end='')
                    self.chat_data[talking_to][-1] += part
                history_log.append("")
                self.chat_data[talking_to][-1] += '\n'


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
