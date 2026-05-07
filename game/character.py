import ollama

CHAR_PROMPT = "You are a character in a Detective game, you are talking to the lead detective on the case. output only speach"
MODEL = "gemma4:e2b"


class Character:
    def __init__(self, name: str, description: str, general_knowledge: str, pov: str):
        self.name = name
        self.description = description
        self.general_knowledge = general_knowledge
        self.pov = pov
        self.messages = [
            {"role": "system", "content": CHAR_PROMPT},
            {"role": "system", "content": f"This is you: {name},{description}."},
            {
                "role": "system",
                "content": f"This is what you generaly know: {general_knowledge}",
            },
            {
                "role": "system",
                "content": f"This is your point of view of the events: {pov}",
            },
        ]

    def speak(self, statement: str) -> str:
        self.messages.append({"role": "user", "content": statement})
        response = ollama.chat(  # pyright: ignore[reportUnknownMemberType]
            model=MODEL, messages=self.messages, think="low"
        )
        result = response.message.content
        if result:
            self.messages.append({"role": "assistant", "content": result})
            return result
        return ""

    def __repr__(self) -> str:
        return f"{self.name},{self.description}."
