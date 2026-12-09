"""xenlab-tui — watch an embedded-learning-lab build live.

    left  : stages and steps (status, duration, error count)
    right : output of the selected step, vim navigation, errors highlighted

    xenlab-tui                 attach to the newest run (follows new runs)
    xenlab-tui --run [args]    start scripts/build-all.sh [args] and watch it
    xenlab-tui --run-dir DIR   open one specific run
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Footer, Input, OptionList, Static
from textual.widgets.option_list import Option

from .logview import LogView
from .model import RunModel, Step, count_errors

ROOT = Path(__file__).resolve().parents[2]
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
ICONS = {
    "pending": ("○", "grey50"),
    "ok": ("✔", "green"),
    "skipped": ("↷", "yellow"),
    "failed": ("✘", "bold red"),
    "aborted": ("■", "yellow"),
}
RUN_BADGE = {
    "waiting": ("◌ WAITING", "grey62"),
    "running": ("● RUNNING", "bold cyan"),
    "ok": ("✔ SUCCESS", "bold green"),
    "failed": ("✘ FAILED", "bold red"),
    "aborted": ("■ ABORTED", "bold yellow"),
}
LEFT_W = 50


def fmt_dur(sec: float | None) -> str:
    if sec is None:
        return ""
    s = int(sec)
    if s >= 3600:
        return f"{s // 3600}h{s % 3600 // 60:02d}m{s % 60:02d}s"
    if s >= 60:
        return f"{s // 60}m{s % 60:02d}s"
    return f"{sec:.1f}s"


def lab_log_dir() -> Path:
    """Ask the shell config for LOG_DIR, so config/local.env overrides apply."""
    try:
        out = subprocess.run(
            ["bash", "-c", f'source "{ROOT}/scripts/lib/common.sh" >/dev/null 2>&1; echo "$LOG_DIR"'],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        if out:
            return Path(out)
    except (OSError, subprocess.SubprocessError):
        pass
    return ROOT / "work" / "logs"


HELP = """\
[b]embedded-learning-lab build monitor[/b]

[b]anywhere[/b]
  [cyan]e[/] / [cyan]E[/]        jump to next / previous error (across all steps)
  [cyan]tab[/]          switch panel        [cyan]/[/]  search in output
  [cyan]a[/]            auto-track the running step (on by default)
  [cyan]x x[/]          abort the build (press twice)
  [cyan]?[/]            this help           [cyan]q[/]  quit (build keeps running)

[b]steps panel[/b]
  [cyan]j k[/] ↓ ↑       move                [cyan]g G[/] first / last
  [cyan]l enter[/]      go to output

[b]output panel[/b]
  [cyan]j k[/]          line down / up      [cyan]ctrl-d ctrl-u[/] half page
  [cyan]ctrl-f ctrl-b[/] page down / up    [cyan]gg G[/] top / bottom (G = follow)
  [cyan]n N[/]          next / prev match   [cyan]f[/]  toggle follow
  [cyan]← →  0[/]      scroll sideways     [cyan]h[/]  back to steps

[dim]esc / q / ? closes this help[/]
"""


class HelpScreen(ModalScreen):
    BINDINGS = [Binding("escape,q,question_mark", "app.pop_screen", "close")]
    DEFAULT_CSS = """
    HelpScreen { align: center middle; }
    HelpScreen > Static { width: 72; height: auto; padding: 1 2; border: round $accent; background: $panel; }
    """

    def compose(self) -> ComposeResult:
        yield Static(HELP)


class StepList(OptionList):
    """Only real user navigation switches auto-tracking off (programmatic
    highlight changes also emit OptionHighlighted, but later)."""

    BINDINGS = [
        Binding("j", "cursor_down", show=False),
        Binding("k", "cursor_up", show=False),
        Binding("g", "first", show=False),
        Binding("G", "last", show=False),
        Binding("l", "app.focus_log", "output", show=False),
    ]

    def _manual(self) -> None:
        self.app.auto_track = False

    def action_cursor_down(self) -> None:
        self._manual(); super().action_cursor_down()

    def action_cursor_up(self) -> None:
        self._manual(); super().action_cursor_up()

    def action_first(self) -> None:
        self._manual(); super().action_first()

    def action_last(self) -> None:
        self._manual(); super().action_last()

    def action_page_down(self) -> None:
        self._manual(); super().action_page_down()

    def action_page_up(self) -> None:
        self._manual(); super().action_page_up()

    def on_click(self) -> None:
        self._manual()


class XenLabTUI(App):
    TITLE = "embedded-learning-lab"
    CSS = f"""
    Screen {{ layout: vertical; }}
    #hdr {{ height: 1; background: $boost; padding: 0 1; }}
    #main {{ height: 1fr; }}
    #left {{ width: {LEFT_W}; border: round $primary-darken-2; }}
    #right {{ width: 1fr; border: round $primary-darken-2; }}
    #left:focus-within, #right:focus-within {{ border: round $accent; }}
    #left > .ptitle, #right > .ptitle {{ height: 1; padding: 0 1; color: $text-muted; }}
    StepList {{ border: none; height: 1fr; background: $surface; }}
    LogView {{ height: 1fr; }}
    #search {{ dock: bottom; display: none; }}
    #search.visible {{ display: block; }}
    """
    BINDINGS = [
        Binding("q", "quit", "quit"),
        Binding("e", "error(1)", "next error"),
        Binding("E", "error(-1)", "prev error", show=False),
        Binding("tab", "toggle_focus", "switch panel"),
        Binding("h", "focus_steps", show=False),
        Binding("slash", "search", "search"),
        Binding("a", "toggle_track", "auto-track"),
        Binding("x", "abort", "abort", show=False),
        Binding("question_mark", "help", "help"),
    ]

    def __init__(self, log_dir: Path, run_dir: Path | None, follow_latest: bool, launched_pid: int | None = None):
        super().__init__()
        self.log_dir = log_dir
        self.follow_latest = follow_latest
        self.launched_pid = launched_pid
        self.model: RunModel | None = None
        self._pending_run_dir = run_dir
        self._structure = -1
        self._tick = 0
        self.auto_track = True
        self._suppress_highlight = False
        # currently displayed log
        self.cur_key: str | None = None
        self.cur_path: Path | None = None
        self._log_off = 0
        self._log_partial = ""
        self._abort_armed = 0.0

    # ---- layout --------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield Static(id="hdr")
        with Horizontal(id="main"):
            with Vertical(id="left"):
                yield Static("Steps", classes="ptitle", id="ltitle")
                yield StepList(id="steps")
            with Vertical(id="right"):
                yield Static("Output", classes="ptitle", id="rtitle")
                yield LogView(id="log")
        yield Input(placeholder="search (enter = find, esc = cancel)", id="search")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(StepList).focus()
        if self._pending_run_dir:
            self.open_run(self._pending_run_dir)
        self.refresh_all()
        self.set_interval(0.4, self.refresh_all)

    # ---- run handling ----------------------------------------------------------------
    def latest_run_dir(self) -> Path | None:
        link = self.log_dir / "latest"
        try:
            return link.resolve(strict=True) if link.exists() else None
        except OSError:
            return None

    def open_run(self, run_dir: Path) -> None:
        self.model = RunModel(run_dir)
        self._structure = -1
        self.cur_key = None
        self.cur_path = None
        self.auto_track = True
        self.query_one(LogView).clear()

    # ---- periodic refresh --------------------------------------------------------------
    def refresh_all(self) -> None:
        self._tick += 1
        if self.follow_latest:
            latest = self.latest_run_dir()
            if latest and (self.model is None or latest != self.model.run_dir):
                # switch to a newer run (e.g. you started `make all` in another terminal)
                if self.model is None or self.model.status != "running" or not self.model.alive:
                    self.open_run(latest)
        m = self.model
        if m is not None:
            m.poll()
            m._check_alive()
            self.update_step_list()
            if self.auto_track:
                running = m.running_step()
                target = running or (m.steps()[-1] if m.steps() and m.status != "waiting" else None)
                if running is None and m.status == "failed":
                    target = next((s for s in m.steps() if s.status == "failed"), target)
                if target and target.key != self.cur_key and target.log:
                    self.select_step(target.key, from_tracking=True)
            self.tail_log()
        self.update_header()
        self.update_titles()

    def step_prompt(self, s: Step, now: float) -> Text:
        if s.status == "running":
            icon, color = SPINNER[self._tick % len(SPINNER)], "bold cyan"
        else:
            icon, color = ICONS.get(s.status, ("?", "white"))
        dur = fmt_dur(s.elapsed(now))
        badge = ""
        if s.err_count and s.status in ("failed", "aborted"):
            badge = f" !{s.err_count}"
        room = LEFT_W - 10 - 9 - len(badge)   # borders, padding, scrollbar, icon
        title = s.title if len(s.title) <= room else s.title[: room - 1] + "…"
        t = Text(no_wrap=True)
        t.append(f" {icon} ", style=color)
        t.append(title.ljust(room), style="bold" if s.status == "running" else ("grey62" if s.status == "pending" else ""))
        t.append(badge, style="bold red")
        t.append(dur.rjust(9), style="grey62")
        return t

    def stage_prompt(self, st, now: float) -> Text:
        icon, color = ICONS.get(st.status, (SPINNER[self._tick % len(SPINNER)], "bold cyan"))
        if st.status == "running":
            icon, color = "▶", "bold cyan"
        t = Text(no_wrap=True)
        t.append(f"{icon} ", style=color)
        dur = fmt_dur(st.dur if st.dur is not None else (now - st.start if st.start else None))
        room = LEFT_W - 8 - 9
        title = st.title if len(st.title) <= room else st.title[: room - 1] + "…"
        t.append(title.ljust(room), style="bold magenta")
        t.append(dur.rjust(9), style="grey62")
        return t

    def update_step_list(self) -> None:
        m = self.model
        ol = self.query_one(StepList)
        now = time.time()
        if m.structure_version != self._structure:
            self._structure = m.structure_version
            keep = ol.highlighted_option.id if ol.highlighted_option else None
            self._suppress_highlight = True
            ol.clear_options()
            opts: list[Option] = []
            for st in m.stages.values():
                opts.append(Option(self.stage_prompt(st, now), id=f"stage:{st.id}", disabled=True))
                for s in st.steps:
                    opts.append(Option(self.step_prompt(s, now), id=f"step:{s.key}"))
            ol.add_options(opts)
            target = keep or (f"step:{self.cur_key}" if self.cur_key else None)
            if target:
                try:
                    ol.highlighted = ol.get_option_index(target)
                except Exception:
                    pass
            self._suppress_highlight = False
            return
        for st in m.stages.values():
            ol.replace_option_prompt(f"stage:{st.id}", self.stage_prompt(st, now))
            for s in st.steps:
                ol.replace_option_prompt(f"step:{s.key}", self.step_prompt(s, now))

    def update_header(self) -> None:
        hdr = self.query_one("#hdr", Static)
        m = self.model
        t = Text(no_wrap=True)
        t.append(" embedded-learning-lab ", style="bold reverse magenta")
        if m is None:
            t.append("  no run yet — start one with ", style="grey62")
            t.append("make tui", style="bold")
            t.append(" or ", style="grey62")
            t.append("make all", style="bold")
            hdr.update(t)
            return
        badge, style = RUN_BADGE.get(m.status, (m.status, ""))
        t.append(f"  {badge}  ", style=style)
        t.append(f"{m.title or m.run_id}", style="bold")
        t.append(f"   run {m.run_id}", style="grey62")
        if m.start:
            t.append(f"   started {datetime.fromtimestamp(m.start):%H:%M:%S}", style="grey62")
            dur = m.dur if m.dur is not None else time.time() - m.start
            t.append(f"   {'took' if m.dur is not None else 'elapsed'} ", style="grey62")
            t.append(fmt_dur(dur), style="bold")
        steps = m.steps()
        done = sum(1 for s in steps if s.status in ("ok", "skipped"))
        t.append(f"   steps {done}/{len(steps)}", style="grey62")
        nerr = m.error_log_count()
        if nerr:
            t.append(f"   ✘ {nerr} in errors.log", style="bold red")
        if not self.auto_track:
            t.append("   [manual]", style="yellow")
        hdr.update(t)

    def update_titles(self) -> None:
        lv = self.query_one(LogView)
        rt = Text(no_wrap=True)
        step = self.model.find(self.cur_key) if (self.model and self.cur_key) else None
        if step:
            rt.append(step.title, style="bold")
            rt.append(f"  {step.log}", style="grey50")
        else:
            rt.append("Output", style="bold")
        if lv.lines:
            rt.append(f"   line {lv.cursor + 1}/{len(lv.lines)}", style="grey62")
        if lv.errors:
            rt.append(f"   ✘ {len(lv.errors)} error lines (e)", style="bold red")
        if lv.query_text:
            rt.append(f"   /{lv.query_text}", style="yellow")
        rt.append("   FOLLOW" if lv.follow else "   paused", style="green" if lv.follow else "yellow")
        self.query_one("#rtitle", Static).update(rt)

    # ---- log display -----------------------------------------------------------------
    def select_step(self, key: str, from_tracking: bool = False) -> None:
        m = self.model
        step = m.find(key) if m else None
        if step is None:
            return
        ol = self.query_one(StepList)
        if from_tracking:
            self._suppress_highlight = True
            try:
                ol.highlighted = ol.get_option_index(f"step:{key}")
            except Exception:
                pass
            self._suppress_highlight = False
        if key == self.cur_key:
            return
        self.cur_key = key
        lv = self.query_one(LogView)
        lv.clear()
        self.cur_path = (m.run_dir / step.log) if step.log else None
        self._log_off, self._log_partial = 0, ""
        lv.follow = step.status == "running" or step.status == "ok"
        self.tail_log()
        if step.status in ("failed", "aborted") and lv.errors:
            lv.jump(lv.errors[0])
        elif step.status not in ("running", "ok"):
            lv.action_bottom() if step.status != "pending" else None

    def tail_log(self) -> None:
        if not self.cur_path:
            return
        try:
            with self.cur_path.open("rb") as f:
                f.seek(self._log_off)
                data = f.read()
                self._log_off = f.tell()
        except OSError:
            return
        if not data:
            return
        text = self._log_partial + data.decode("utf-8", errors="replace")
        lines = text.split("\n")
        self._log_partial = lines.pop()
        self.query_one(LogView).append(lines)

    # ---- events ----------------------------------------------------------------------
    def on_option_list_option_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        if self._suppress_highlight or event.option_id is None or not event.option_id.startswith("step:"):
            return
        if self.auto_track:      # tracking owns the view; see StepList
            return
        key = event.option_id[5:]
        if key != self.cur_key:
            self.select_step(key)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.action_focus_log()

    def on_log_view_changed(self, _msg: LogView.Changed) -> None:
        self.update_titles()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        inp = self.query_one("#search", Input)
        inp.remove_class("visible")
        lv = self.query_one(LogView)
        n = lv.set_query(event.value.strip())
        lv.focus()
        if event.value.strip():
            self.notify(f"{n} matching lines" if n else "no match", severity="information" if n else "warning")

    def on_key(self, event) -> None:
        if event.key == "escape":
            inp = self.query_one("#search", Input)
            if inp.has_class("visible"):
                inp.remove_class("visible")
                self.query_one(LogView).focus()
                event.stop()

    # ---- actions ---------------------------------------------------------------------
    def action_focus_log(self) -> None:
        self.query_one(LogView).focus()

    def action_focus_steps(self) -> None:
        self.query_one(StepList).focus()

    def action_toggle_focus(self) -> None:
        if self.query_one(LogView).has_focus:
            self.action_focus_steps()
        else:
            self.action_focus_log()

    def action_toggle_track(self) -> None:
        self.auto_track = not self.auto_track
        self.notify("auto-track " + ("on: following the running step" if self.auto_track else "off"))
        if self.auto_track:
            self.cur_key = None  # force re-selection on next tick
            self.refresh_all()

    def action_search(self) -> None:
        inp = self.query_one("#search", Input)
        inp.add_class("visible")
        inp.value = self.query_one(LogView).query_text
        inp.focus()

    def action_help(self) -> None:
        self.push_screen(HelpScreen())

    def action_error(self, direction: int) -> None:
        """Next/previous error line in this log; then continue in other steps."""
        m = self.model
        lv = self.query_one(LogView)
        if m is None:
            return
        self.auto_track = False
        if lv.next_error(direction):
            lv.focus()
            return
        steps = m.steps()
        if not steps:
            return
        keys = [s.key for s in steps]
        start = keys.index(self.cur_key) if self.cur_key in keys else -1
        n = len(steps)
        for k in range(1, n + 1):
            s = steps[(start + k * direction) % n]
            if not s.log:
                continue
            if s.err_count is None and s.status != "pending":
                s.err_count = count_errors(m.run_dir / s.log)
            if s.err_count or s.status == "failed":
                self.select_step(s.key, from_tracking=True)
                if lv.errors:
                    lv.jump(lv.errors[0] if direction > 0 else lv.errors[-1])
                else:
                    lv.action_bottom()
                lv.focus()
                self.notify(f"errors in: {s.title}", severity="error", timeout=2)
                return
        self.notify("no errors found 🎉", timeout=2)

    def action_abort(self) -> None:
        m = self.model
        if m is None or not m.alive:
            self.notify("no running build to abort", severity="warning")
            return
        now = time.monotonic()
        if now - self._abort_armed > 3:
            self._abort_armed = now
            self.notify("press x again within 3 s to ABORT the build", severity="warning", timeout=3)
            return
        try:
            os.killpg(os.getpgid(m.pid), signal.SIGTERM)
            self.notify("abort requested", severity="error")
        except OSError as exc:
            self.notify(f"abort failed: {exc}", severity="error")


def main() -> None:
    ap = argparse.ArgumentParser(description="embedded-learning-lab build monitor")
    ap.add_argument("--run", nargs=argparse.REMAINDER, metavar="STAGE",
                    help="start scripts/build-all.sh with these stage prefixes and watch it")
    ap.add_argument("--run-dir", type=Path, help="open a specific run directory")
    args = ap.parse_args()

    log_dir = lab_log_dir()
    run_dir, follow_latest, pid = None, True, None
    if args.run_dir:
        run_dir, follow_latest = args.run_dir.resolve(), False
    elif args.run is not None:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-build-all"
        run_dir = log_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, XENLAB_RUN_ID=run_id, NO_COLOR="1")
        with open(run_dir / "stdout.log", "wb") as out:
            proc = subprocess.Popen(
                [str(ROOT / "scripts" / "build-all.sh"), *args.run],
                stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                env=env, start_new_session=True,  # survives quitting the TUI
            )
        pid = proc.pid
    app = XenLabTUI(log_dir, run_dir, follow_latest, pid)
    app.run()
    m = app.model
    if m is not None and m.alive:
        print(f"build still running in the background (pid {m.pid}) — re-attach with: make watch")
    elif m is not None:
        print(f"run {m.run_id}: {m.status}   logs: {m.run_dir}")
    sys.exit(0)


if __name__ == "__main__":
    main()
