"""Refresh only the academic block and bibliography from the published site."""

import json
import re
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://huoziqiang.github.io/sync.json"
START = "<!-- academic:start -->"
END = "<!-- academic:end -->"
MAX_BYTES = 2_000_000


def get_feed():
    with urlopen(SOURCE, timeout=30) as response:
        if response.geturl() != SOURCE or response.status != 200:
            raise ValueError("Unexpected response from academic site")
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Feed exceeds size limit")
    return json.loads(body)


def refresh(feed, root=ROOT):
    readme = root / "README.md"
    bibliography = root / "publications.bib"
    old = readme.read_text(encoding="utf-8")
    if old.count(START) != 1 or old.count(END) != 1 or old.index(START) > old.index(END):
        raise ValueError("Missing or invalid README markers")
    count = feed["count"]
    md, bib = feed["readme"].strip(), feed["bibtex"].strip()
    if feed["schema"] != 1 or type(count) is not int or count < 1:
        raise ValueError("Unexpected schema or empty publication list")
    keys = re.findall(r"(?m)^@article\{([^,\n]+),", bib)
    if len(keys) != count or len(set(keys)) != count or not bib.endswith("}"):
        raise ValueError("Incomplete or duplicate bibliography entries")
    if (START in md or END in md or "{%" in md or "{{" in md
            or "https://huoziqiang.github.io/" not in md
            or len(re.findall(r"(?m)^\*\*\[.+\]\(https?://.+\)\*\*<br>$", md)) != min(count, 5)):
        raise ValueError("Unexpected or incomplete profile")
    before, _, remainder = old.partition(START)
    _, _, after = remainder.partition(END)
    new = f"{before}{START}\n\n{md}\n\n{END}{after}"
    if old != new:
        readme.write_text(new, encoding="utf-8")
    if not bibliography.exists() or bibliography.read_text(encoding="utf-8") != bib + "\n":
        bibliography.write_text(bib + "\n", encoding="utf-8")
    print(f"Validated {count} publications from the academic site.")


if __name__ == "__main__":
    refresh(get_feed())
