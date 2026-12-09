"""Run model: replays <run>/events.jsonl written by scripts/lib/common.sh."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from .patterns import ERROR, classify, clean


@dataclass
class Step:
    stage: str
    idx: int
    title: str
    status: str = "pending"  # pending running ok skipped failed aborted
    log: str | None = None
    start: float | None = None
    dur: float | None = None  # seconds
    err_count: int | None = None

    @property
    def key(self) -> str:
        return f"{self.stage}:{self.idx}"

    def elapsed(self, now: float) -> float | None:
        if self.dur is not None:
            return self.dur
        return now - self.start if self.start else None


@dataclass
class Stage:
    id: str
    title: str
    status: str = "pending"
    steps: list[Step] = field(default_factory=list)
    start: float | None = None
    dur: float | None = None


def _pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def count_errors(path: Path) -> int:
    try:
        with path.open(errors="replace") as f:
            return sum(1 for line in f if classify(clean(line.rstrip("\n"))) == ERROR)
    except OSError:
        return 0


class RunModel:
    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.run_id = run_dir.name
        self.title = ""
        self.status = "waiting"  # waiting running ok failed aborted
        self.start: float | None = None
        self.dur: float | None = None
        self.pid: int | None = None
        self.stages: dict[str, Stage] = {}
        self.structure_version = 0
        self._offset = 0
        self._partial = ""

    # ---- event ingestion -------------------------------------------------------
    def poll(self) -> bool:
        path = self.run_dir / "events.jsonl"
        try:
            with path.open(errors="replace") as f:
                f.seek(self._offset)
                data = f.read()
                self._offset = f.tell()
        except OSError:
            return False
        if not data:
            self._check_alive()
            return False
        data = self._partial + data
        lines = data.split("\n")
        self._partial = lines.pop()
        for line in lines:
            if line.strip():
                try:
                    self._apply(json.loads(line))
                except (ValueError, KeyError):
                    pass
        return True

    def _stage(self, sid: str, title: str = "") -> Stage:
        st = self.stages.get(sid)
        if st is None:
            st = self.stages[sid] = Stage(sid, title or sid)
            self.structure_version += 1
        elif title:
            st.title = title
        return st

    def _apply(self, ev: dict) -> None:
        kind, t = ev["ev"], ev.get("t")
        if kind == "run_start":
            self.title, self.start, self.pid, self.status = ev.get("title", ""), t, ev.get("pid"), "running"
        elif kind == "plan":
            for s in ev.get("stages", []):
                self._stage(s["id"], s.get("title", ""))
        elif kind == "stage_start":
            st = self._stage(ev["stage"], ev.get("title", ""))
            st.status, st.start = "running", t
            st.steps = [Step(st.id, i + 1, title) for i, title in enumerate(ev.get("steps", []))]
            self.structure_version += 1
        elif kind in ("step_start", "step_end"):
            st = self._stage(ev["stage"])
            idx = ev["step"]
            while len(st.steps) < idx:  # a step that was not announced in stage_start
                st.steps.append(Step(st.id, len(st.steps) + 1, ev.get("title", "?")))
                self.structure_version += 1
            step = st.steps[idx - 1]
            if kind == "step_start":
                step.title, step.log, step.status, step.start = ev.get("title", step.title), ev.get("log"), "running", t
            else:
                step.status, step.dur = ev.get("status", "ok"), ev.get("dur", 0) / 1e6
                if step.log:
                    step.err_count = count_errors(self.run_dir / step.log)
        elif kind == "stage_end":
            st = self._stage(ev["stage"])
            st.status, st.dur = ev.get("status", "ok"), ev.get("dur", 0) / 1e6
        elif kind == "run_end":
            self.status, self.dur = ev.get("status", "ok"), ev.get("dur", 0) / 1e6

    def _check_alive(self) -> None:
        """A run whose process died without writing run_end (kill -9, crash) is aborted."""
        if self.status == "running" and self.pid and not _pid_alive(self.pid):
            self.status = "aborted"
            for st in self.stages.values():
                if st.status == "running":
                    st.status = "aborted"
                for step in st.steps:
                    if step.status == "running":
                        step.status = "aborted"

    # ---- queries -----------------------------------------------------------------
    def steps(self) -> list[Step]:
        return [s for st in self.stages.values() for s in st.steps]

    def find(self, key: str) -> Step | None:
        return next((s for s in self.steps() if s.key == key), None)

    def running_step(self) -> Step | None:
        return next((s for s in self.steps() if s.status == "running"), None)

    def error_log_count(self) -> int:
        try:
            with (self.run_dir / "errors.log").open(errors="replace") as f:
                return sum(1 for line in f if line.startswith("["))
        except OSError:
            return 0

    @property
    def alive(self) -> bool:
        return self.status == "running" and _pid_alive(self.pid)
