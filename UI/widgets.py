from textual import on
from textual import events
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.events import MouseDown, MouseMove
from textual.reactive import reactive
from textual.widget import Widget
from textual.message import Message
from textual.widgets import Static


class TinyButton(Static):
    can_focus = True  # Allows Tab navigation and Enter key presses

    DEFAULT_CSS = """
    TinyButton {
        width: 1;
        height: 1;
        background: $error;
        color: $text;
        content-align: center middle;
    }
    TinyButton:hover {
        background: $error-lighten-1;
    }
    TinyButton:focus {
        text-style: bold reverse;
    }
    """

    class Pressed(Message):
        def __init__(self, button: "TinyButton") -> None:
            super().__init__()
            self.button: TinyButton = button

        @property
        def control(self) -> "TinyButton":
            return self.button

    def on_click(self, event: events.Click) -> None:
        self.post_message(self.Pressed(self))


class SliderTrack(Widget, can_focus=True):
    DEFAULT_CSS = """
    SliderTrack {
        width: 1fr;
        height: 1;
        content-align: center middle;
        color: $text;
    }
    """

    value: reactive[float] = reactive(0.5)

    class Changed(Message):
        def __init__(self, track: "SliderTrack", value: float) -> None:
            self.track = track
            self.value = value
            super().__init__()

    def __init__(
        self,
        *children: Widget,
        value: float,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
        markup: bool = True,
    ) -> None:
        super().__init__(
            *children,
            name=name,
            id=id,
            classes=classes,
            disabled=disabled,
            markup=markup,
        )
        self.value = value
        self.step = 0.0

    def render(self) -> str:
        track_width = max(1, self.size.width)
        ratio = max(0, min(1, self.value))
        thumb_pos = round(ratio * (track_width - 1))

        left = "─" * thumb_pos
        right = "─" * (track_width - 1 - thumb_pos)
        self.step = 1.0 / track_width
        return f"{left}█{right}"

    def _update_from_x(self, x: int) -> None:
        track_width = max(1, self.size.width)
        clamped_x = max(0, min(track_width - 1, x))
        ratio = clamped_x / max(1, track_width - 1)
        self.value = ratio

    def on_mouse_down(self, event: MouseDown) -> None:
        self._update_from_x(event.x)

    def on_mouse_move(self, event: MouseMove) -> None:
        if event.button == 1:
            self._update_from_x(event.x)

    def watch_value(self, new_value: float) -> None:
        if self._is_mounted:
            self.refresh()
            self.post_message(self.Changed(self, new_value))

    def action_step_down(self) -> None:
        self.value = max(0, self.value - self.step)

    def action_step_up(self) -> None:
        self.value = min(1, self.value + self.step)


class Slider(Horizontal):
    DEFAULT_CSS = """
    Slider {
        height: 1;
        align: left middle;
        content-align: center middle;
    }
    SliderTrack{
        content-align: center middle;
        align: center middle;
    }

    .zeroed {
        color: $error;
    }

    Slider TinyButton {
        border: none;
        padding: 0;
        background: $surface;
        color: $text;
    }
    Slider TinyButton:hover {
        background: $accent;
        color: $text;
        text-style: bold;
    }
    """

    class Changed(Message):
        def __init__(self, slider: "Slider", value: float) -> None:
            super().__init__()
            self.slider = slider
            self.value = value

    def __init__(
        self,
        *children: Widget,
        value: float,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
        markup: bool = True,
    ) -> None:
        super().__init__(
            *children,
            name=name,
            id=id,
            classes=classes,
            disabled=disabled,
            markup=markup,
        )
        self._initial_value = value

    @property
    def value(self) -> float:
        return self.query_one(SliderTrack).value

    @value.setter
    def value(self, new_val: float) -> None:
        self.query_one(SliderTrack).value = new_val

    def compose(self) -> ComposeResult:
        yield TinyButton("◄", id="dec")
        yield SliderTrack(value=self._initial_value)
        yield TinyButton("►", id="inc")

    @on(TinyButton.Pressed, "#dec")
    def handle_dec(self) -> None:
        self.query_one(SliderTrack).action_step_down()

    @on(TinyButton.Pressed, "#inc")
    def handle_inc(self) -> None:
        self.query_one(SliderTrack).action_step_up()

    @on(SliderTrack.Changed)
    def handle_track_changed(self, event: SliderTrack.Changed) -> None:
        event.stop()
        if event.value < 1e-3:
            event.track.add_class("zeroed")
        elif event.track.has_class("zeroed"):
            event.track.remove_class("zeroed")
        self.refresh()
        self.post_message(self.Changed(self, event.value))
