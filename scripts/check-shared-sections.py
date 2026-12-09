#!/usr/bin/env python3
"""Check that CLAUDE.md and AGENTS.md keep identical line-anchored shared sections."""
from pathlib import Path
import re
import sys

BLOCK = re.compile(r"^<!-- shared:begin -->\r?\n(.*?)^<!-- shared:end -->[ \t]*$", re.MULTILINE | re.DOTALL)
FILES = ("CLAUDE.md", "AGENTS.md")


def main(root: str) -> int:
    blocks = {}
    for name in FILES:
        text = Path(root, name).read_text(encoding="utf-8")
        if text.count("<!-- shared:begin -->") != text.count("<!-- shared:end -->"):
            print(f"shared-sections: {name} has unbalanced markers", file=sys.stderr)
            return 1
        blocks[name] = BLOCK.findall(text)
    if not blocks[FILES[0]]:
        print(f"shared-sections: {FILES[0]} has no shared section", file=sys.stderr)
        return 1
    if blocks[FILES[0]] != blocks[FILES[1]]:
        print(f"shared-sections: {FILES[0]} and {FILES[1]} differ inside shared markers", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
