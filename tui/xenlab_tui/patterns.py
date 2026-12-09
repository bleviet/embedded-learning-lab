"""Line classification. Keep ERR/EXCL in sync with XL_ERR_RE in scripts/lib/common.sh."""

import re

ERR_RE = re.compile(
    r"error|fatal|undefined reference|no such file or directory|permission denied"
    r"|command not found|failed|traceback \(most recent|make(\[[0-9]+\])?: \*\*\*",
    re.IGNORECASE,
)
# things that look like errors but are not: -Werror flags, error.o / foo_error.c, "0 errors"
EXCL_RE = re.compile(r"-W(no-)?error|error\.[a-z]\b|_error|error_|\b0 errors?\b|errors?=0", re.IGNORECASE)
WARN_RE = re.compile(r"\bwarning\b", re.IGNORECASE)
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)")

NORMAL, WARN, ERROR, META = 0, 1, 2, 3


def clean(line: str) -> str:
    """Strip ANSI codes, resolve carriage-return progress lines, expand tabs."""
    line = ANSI_RE.sub("", line)
    if "\r" in line:
        parts = [p for p in line.split("\r") if p]
        line = parts[-1] if parts else ""
    return line.expandtabs(8)


def classify(line: str) -> int:
    if line.startswith("###"):
        return ERROR if "status=failed" in line else META
    if ERR_RE.search(EXCL_RE.sub("", line)):
        return ERROR
    if WARN_RE.search(line):
        return WARN
    return NORMAL
