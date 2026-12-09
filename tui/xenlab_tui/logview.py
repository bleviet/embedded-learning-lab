"""A fast, vim-navigable log viewer built on Textual's line API.

Keys: j/k ↓/↑ line · ctrl-d/ctrl-u half page · ctrl-f/ctrl-b page · gg / G top / bottom
      ←/→ scroll sideways · 0 back to column 0 · n/N next/prev search match · f follow
Error / warning lines are colored; the cursor line is highlighted.
"""

from __future__ import annotations

import time

from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual.binding import Binding
from textual.geometry import Size
from textual.message import Message
from textual.scroll_view import ScrollView
from textual.strip import Strip

from .patterns import ERROR, META, WARN, classify, clean

STYLE_KIND = {
    ERROR: Style(color="bright_red", bold=True),
    WARN: Style(color="yellow"),
    META: Style(color="cyan", dim=True),
}
STYLE_GUTTER = Style(color="grey42")
STYLE_GUTTER_ERR = Style(color="bright_red", bold=True)
STYLE_CURSOR = Style(bgcolor="grey23")
STYLE_MATCH = Style(color="black", bgcolor="yellow")


class LogView(ScrollView, can_focus=True):
    BINDINGS = [
        Binding("j,down", "move(1)", "down", show=False),
        Binding("k,up", "move(-1)", "up", show=False),
        Binding("ctrl+d", "page(0.5)", "½ page ↓", show=False),
        Binding("ctrl+u", "page(-0.5)", "½ page ↑", show=False),
        Binding("ctrl+f,pagedown,space", "page(1)", "page ↓", show=False),
        Binding("ctrl+b,pageup", "page(-1)", "page ↑", show=False),
        Binding("g", "gg", "gg top", show=False),
        Binding("home", "top", "top", show=False),
        Binding("G,end", "bottom", "G bottom"),
        Binding("left", "hscroll(-8)", "left", show=False),
        Binding("right", "hscroll(8)", "right", show=False),
        Binding("0", "hhome", "col 0", show=False),
        Binding("n", "search(1)", "next match", show=False),
        Binding("N", "search(-1)", "prev match", show=False),
        Binding("f", "toggle_follow", "follow"),
    ]

    DEFAULT_CSS = """
    LogView { background: $surface; scrollbar-gutter: stable; }
    """

    class Changed(Message):
        """Cursor / follow / content changed (for the status line)."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.lines: list[str] = []
        self.kinds: list[int] = []
        self.errors: list[int] = []
        self.cursor = 0
        self.follow = True
        self.query_text = ""
        self._max_w = 0
        self._g_armed = 0.0

    # ---- content -------------------------------------------------------------------
    @property
    def gutter_w(self) -> int:
        return len(str(max(1, len(self.lines)))) + 2

    def clear(self) -> None:
        self.lines, self.kinds, self.errors = [], [], []
        self.cursor, self._max_w = 0, 0
        self._update_size()
        self.scroll_to(0, 0, animate=False)
        self.refresh()

    def append(self, raw_lines: list[str]) -> None:
        if not raw_lines:
            return
        for raw in raw_lines:
            line = clean(raw)
            kind = classify(line)
            if kind == ERROR:
                self.errors.append(len(self.lines))
            self.lines.append(line)
            self.kinds.append(kind)
            if len(line) > self._max_w:
                self._max_w = len(line)
        self._update_size()
        if self.follow:
            self.cursor = len(self.lines) - 1
            self.call_after_refresh(self.scroll_end, animate=False)
        self.refresh()
        self.post_message(self.Changed())

    def _update_size(self) -> None:
        self.virtual_size = Size(self._max_w + self.gutter_w + 1, len(self.lines))

    # ---- rendering --------------------------------------------------------------------
    def render_line(self, y: int) -> Strip:
        sx, sy = self.scroll_offset
        width = self.scrollable_content_region.width
        idx = sy + y
        if idx >= len(self.lines):
            return Strip.blank(width, self.rich_style)
        gw = self.gutter_w
        kind = self.kinds[idx]
        is_cursor = idx == self.cursor and self.has_focus_within_app()
        line_style = STYLE_CURSOR if idx == self.cursor else Style()

        # note: Text.render() ignores a Text's base style, so styles go in as spans
        gutter = Text(f"{idx + 1:>{gw - 2}}  ", end="")
        gutter.stylize(STYLE_GUTTER_ERR if kind == ERROR else STYLE_GUTTER)
        text = Text(self.lines[idx], end="")
        if kind in STYLE_KIND:
            text.stylize(STYLE_KIND[kind])
        if self.query_text:
            text.highlight_words([self.query_text], STYLE_MATCH, case_sensitive=False)
        text.pad_right(max(0, sx + width - gw - text.cell_len))
        text.stylize(line_style)
        gutter.stylize(line_style)
        if is_cursor:
            gutter.stylize(Style(color="bright_white", bold=True), 0, gw - 2)

        console = self.app.console
        g = Strip(list(gutter.render(console)), gw)
        c = Strip(list(text.render(console))).crop_extend(sx, sx + max(0, width - gw), self.rich_style)
        return Strip.join([g, c])

    def has_focus_within_app(self) -> bool:
        return self.has_focus

    def on_focus(self) -> None:
        self.refresh()

    def on_blur(self) -> None:
        self.refresh()

    # ---- cursor helpers ---------------------------------------------------------------
    def _set_cursor(self, idx: int, center: bool = False) -> None:
        if not self.lines:
            return
        self.cursor = max(0, min(idx, len(self.lines) - 1))
        h = self.scrollable_content_region.height or 1
        top = int(self.scroll_offset.y)
        if center:
            self.scroll_to(y=max(0, self.cursor - h // 2), animate=False)
        elif self.cursor < top:
            self.scroll_to(y=self.cursor, animate=False)
        elif self.cursor >= top + h:
            self.scroll_to(y=self.cursor - h + 1, animate=False)
        self.refresh()
        self.post_message(self.Changed())

    def jump(self, idx: int) -> None:
        self.follow = False
        self._set_cursor(idx, center=True)

    def next_error(self, direction: int = 1) -> bool:
        """Move to the next (or previous) error line after the cursor. False if none."""
        if direction > 0:
            cand = next((i for i in self.errors if i > self.cursor), None)
        else:
            cand = next((i for i in reversed(self.errors) if i < self.cursor), None)
        if cand is None:
            return False
        self.jump(cand)
        return True

    def set_query(self, q: str) -> int:
        self.query_text = q
        self.refresh()
        if not q:
            return 0
        n = sum(1 for line in self.lines if q.lower() in line.lower())
        if n:
            self.action_search(1, include_current=True)
        return n

    # ---- actions ---------------------------------------------------------------------
    def action_move(self, n: int) -> None:
        self.follow = False
        self._set_cursor(self.cursor + n)

    def action_page(self, fraction: float) -> None:
        self.follow = False
        h = self.scrollable_content_region.height or 1
        delta = int(h * fraction) or (1 if fraction > 0 else -1)
        self.scroll_to(y=max(0, self.scroll_offset.y + delta), animate=False)
        self._set_cursor(self.cursor + delta)

    def action_gg(self) -> None:
        now = time.monotonic()
        if now - self._g_armed < 1.0:
            self._g_armed = 0.0
            self.action_top()
        else:
            self._g_armed = now

    def action_top(self) -> None:
        self.follow = False
        self._set_cursor(0)

    def action_bottom(self) -> None:
        self.follow = True
        self._set_cursor(len(self.lines) - 1)
        self.scroll_end(animate=False)

    def action_hscroll(self, n: int) -> None:
        self.scroll_to(x=max(0, self.scroll_offset.x + n), animate=False)

    def action_hhome(self) -> None:
        self.scroll_to(x=0, animate=False)

    def action_toggle_follow(self) -> None:
        if self.follow:
            self.follow = False
            self.post_message(self.Changed())
        else:
            self.action_bottom()

    def action_search(self, direction: int, include_current: bool = False) -> None:
        q = self.query_text.lower()
        if not q or not self.lines:
            return
        n = len(self.lines)
        start = self.cursor if include_current else self.cursor + direction
        for k in range(n):
            i = (start + k * direction) % n
            if q in self.lines[i].lower():
                self.jump(i)
                return
