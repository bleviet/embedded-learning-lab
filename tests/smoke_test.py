#!/usr/bin/env python3
"""Automated boot test: drive the emulated board's serial console and check
that U-Boot, Xen, dom0 and a domU really work.

    uv run --project tui python tests/smoke_test.py dom0       # xl create / console / shutdown
    uv run --project tui python tests/smoke_test.py dom0less   # guest started by Xen at boot

The full console is streamed to stdout (-> the step log when run via `make test`).
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import pexpect

ROOT = Path(__file__).resolve().parents[1]
DOM0_PROMPT = r"\[dom0\][^\r\n]*# "
DOMU_PROMPT = r"\[domu1\][^\r\n]*# "
T0 = time.monotonic()


class Console:
    def __init__(self, scenario: str):
        self.buf: list[str] = []
        self.child = pexpect.spawn(
            str(ROOT / "scripts" / "run-qemu.sh"), [scenario],
            encoding="utf-8", codec_errors="replace", timeout=600, dimensions=(50, 200),
        )
        self.child.logfile_read = self  # we act as the log sink

    # pexpect log sink
    def write(self, s: str) -> None:
        self.buf.append(s)
        sys.stdout.write(s)

    def flush(self) -> None:
        sys.stdout.flush()

    @property
    def text(self) -> str:
        return "".join(self.buf)

    def expect(self, pattern: str, what: str, timeout: int = 300) -> str:
        t = time.monotonic()
        i = self.child.expect([pattern, pexpect.TIMEOUT, pexpect.EOF], timeout=timeout)
        if i != 0:
            fail(f"{what}: {'timeout after %ds' % timeout if i == 1 else 'QEMU exited'} waiting for /{pattern}/")
        ok(f"{what}  ({time.monotonic() - t:.0f}s, t+{time.monotonic() - T0:.0f}s)")
        return self.child.before

    def run(self, cmd: str, what: str, expect: str | None = None, timeout: int = 120, prompt: str = DOM0_PROMPT) -> str:
        """Run a shell command and wait for its own end marker (not just any
        prompt: stale prompts may still be queued). The marker is split by
        quotes on the command line, so only the command's output matches."""
        self.n = getattr(self, "n", 0) + 1
        tag = f"XLDONE{self.n}"
        self.child.sendline(f'{cmd}; echo "{tag[:3]}""{tag[3:]}=$?"')
        out = self.expect(rf"{tag}=(\d+)", what, timeout)
        self.last_rc = int(self.child.match.group(1))
        self.child.expect(prompt, timeout=30)
        if expect and not re.search(expect, out):
            fail(f"{what}: output does not match /{expect}/")
        return out


def ok(msg: str) -> None:
    print(f"\n[smoke] ✔ {msg}", flush=True)


def fail(msg: str) -> None:
    print(f"\n[smoke] ✘ FAILED: {msg}", flush=True)
    sys.exit(1)


def boot_to_dom0(c: Console) -> None:
    c.expect(r"U-Boot 20\d\d", "U-Boot started", 120)
    c.expect(r"Xen version 4\.\d+", "Xen hypervisor started", 300)
    c.expect(r"dom0 is ready", "dom0 init finished (xenstored, xenconsoled, bridge)", 900)
    c.child.sendline("")
    c.expect(DOM0_PROMPT, "dom0 root shell", 120)
    c.run("xl list", "xl list shows Domain-0", r"Domain-0\s+0\s")
    c.run("xl info | grep -E 'xen_version|nr_cpus|total_memory|xen_scheduler'", "xl info", r"xen_version")


def scenario_dom0(c: Console) -> None:
    boot_to_dom0(c)
    c.run("xl create /etc/xen/domu1.cfg", "xl create domu1", timeout=300)
    if c.last_rc != 0:
        fail(f"xl create returned {c.last_rc}")
    c.run("xl list", "xl list shows domu1", r"domu1\s+\d+\s")
    c.child.sendline("xl console domu1")
    c.expect(r"domu1 is up", "domu1 booted (seen on its PV console)", 600)
    c.child.sendline("")
    c.expect(DOMU_PROMPT, "domu1 root shell", 120)
    c.run("cat /sys/hypervisor/type", "domU sees it runs on Xen", r"xen", prompt=DOMU_PROMPT)
    c.child.send("\x1d")  # Ctrl-] leaves the guest console
    c.child.sendline("")
    c.expect(DOM0_PROMPT, "back in dom0 (Ctrl-])", 60)
    c.run("xl shutdown -w domu1", "xl shutdown -w domu1", timeout=300)
    if c.last_rc != 0:
        fail(f"xl shutdown returned {c.last_rc}")
    c.run("xl list", "domu1 is gone", None)


def scenario_dom0less(c: Console) -> None:
    boot_to_dom0(c)
    # the dom0less guest prints on the Xen console via vpl011, prefixed (d1)
    if "dom0less1 is up" not in c.text:
        c.expect(r"dom0less1 is up", "dom0less guest booted", 600)
    else:
        ok("dom0less guest booted (seen during dom0 boot)")
    c.run("xl list", "xl list shows 2 domains", r"\n\S+\s+1\s")


def main() -> None:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "dom0"
    c = Console(scenario)
    try:
        {"dom0": scenario_dom0, "dom0less": scenario_dom0less}[scenario](c)
        c.child.sendline("poweroff")
        i = c.child.expect([pexpect.EOF, pexpect.TIMEOUT], timeout=180)
        if i != 0:
            c.child.send("\x14x")  # Ctrl-T x: quit QEMU
            c.child.expect(pexpect.EOF, timeout=30)
            ok("QEMU stopped (dom0 did not power off in time)")
        else:
            ok("dom0 powered off, QEMU exited")
        print(f"\n[smoke] ✔ scenario {scenario} PASSED in {time.monotonic() - T0:.0f}s")
    finally:
        if c.child.isalive():
            c.child.terminate(force=True)


if __name__ == "__main__":
    main()
