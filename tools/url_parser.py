"""Parse a flexible GitHub repo identifier into (owner, repo).

Accepts any of:
  - https://github.com/torvalds/linux
  - https://github.com/torvalds/linux/pulls
  - https://github.com/torvalds/linux.git
  - git@github.com:torvalds/linux.git
  - torvalds/linux
Returns (None, None) when the input can't be confidently parsed."""

import re

# Matches `github.com/<owner>/<repo>` or `github.com:<owner>/<repo>` (SSH form).
# Repo segment stops at the first `/`, `.`, or end-of-string.
_GITHUB_URL = re.compile(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git|/|$)")

# Bare `owner/repo` shorthand — letters, digits, dots, dashes, underscores.
_BARE_SHORTHAND = re.compile(r"^([\w.-]+)/([\w.-]+?)(?:\.git)?$")


def parse_github_url(text: str) -> tuple[str | None, str | None]:
    text = (text or "").strip()
    if not text:
        return None, None

    match = _GITHUB_URL.search(text)
    if match:
        return match.group(1), match.group(2)

    match = _BARE_SHORTHAND.match(text)
    if match:
        return match.group(1), match.group(2)

    return None, None
