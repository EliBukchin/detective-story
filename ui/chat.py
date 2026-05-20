from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing_extensions import Self

from textual.strip import Strip
from textual.visual import Visual, visualize
from textual.scroll_view import ScrollView

from rich.text import Text
from rich.segment import Segment
from textual.geometry import Size

class Chat(ScrollView, can_focus=True):
    DEFAULT_CSS = """
    Chat {
        background: $surface;
        color: $foreground;
        overflow-y: scroll;
        &:focus {
            background-tint: $foreground 5%;
        }
    }
    """

    def __init__(
        self,
        content: str = "",
        *,
        expand: bool = False,
        shrink: bool = False,
        markup: bool = True,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
    ) -> None:
        super().__init__(
            name=name, id=id, classes=classes, disabled=disabled
        )
        self.markup = markup
        self.set_reactive(ScrollView.expand, expand)
        self.set_reactive(ScrollView.shrink, shrink)
        self.__content = content
        self.__lines: list[Strip] = []

    @property
    def content(self) -> str:
        """The original content set in the constructor."""
        return self.__content

    @content.setter
    def content(self, content: str) -> None:
        self.__content = content
        self.__visual = visualize(self, content, markup=self._render_markup)
        self.clear_cached_dimensions()
        self.refresh(layout=True)

    def render_line(self, y: int) -> Strip:
        scroll_x, scroll_y = self.scroll_offset
        line = self._render_line(
            scroll_y + y, scroll_x, self.scrollable_content_region.width
        )
        strip = line.apply_style(self.rich_style)
        return strip

    def _render_line(self, y: int, scroll_x: int, width: int) -> Strip:
        if y >= len(self.__lines):
            return Strip.blank(width, self.rich_style)

        line = self.__lines[y].crop_extend(scroll_x, scroll_x + width, self.rich_style)
        return line
    
    def _recalculate_lines(self):
        width = self.scrollable_content_region.width
        renderable = Text.from_markup(self.__content) if self.markup else Text(self.__content)
        console = self.app.console
        render_options = console.options
        render_options = render_options.update_width(width)
        segments = self.app.console.render(renderable, render_options)
        lines = list(Segment.split_lines(segments))
        strips = Strip.from_lines(lines)
        for strip in strips:
            strip.adjust_cell_length(width)
        self.__lines = strips
        self.virtual_size = Size(width, len(self.__lines))

    def update(self, content: str = "", *, layout: bool = True) -> None:
        self.__content = content
        self._recalculate_lines()
        self.refresh(layout=layout)
        self.scroll_end(animate=False, immediate=False, x_axis=False)

    def append(self, content: str, *, layout: bool = True, end="\n") -> None:
        self.__content += content + end
        self._recalculate_lines()
        self.refresh(layout=layout)
        self.scroll_end(animate=True, immediate=False, x_axis=False)
