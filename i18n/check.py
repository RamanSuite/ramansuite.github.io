"""Check the translation tables against the English units: known ids, the same icon and link tokens,
the same closing link tags, and no dashes used as punctuation.
    python i18n/check.py            (from the website folder)"""
import io
import json
import re
import sys
from pathlib import Path

out = io.open(sys.stdout.fileno(), "w", encoding="utf-8", closefd=False)
here = Path(__file__).resolve().parent
src = dict(l.split("\t", 1) for l in (here / "work.txt").read_text(encoding="utf-8").splitlines() if "\t" in l)
for f in sorted(here.glob("*.json")):
    if f.name == "source.json":
        continue
    d = json.loads(f.read_text(encoding="utf-8"))
    unknown = [k for k in d if k not in src]
    bad = [k for k, v in d.items() if k in src and (
        sorted(re.findall(r"⟦\d+⟧", src[k])) != sorted(re.findall(r"⟦\d+⟧", v))
        or src[k].count("</a>") != v.count("</a>"))]
    dashes = [k for k, v in d.items() if re.search(r"—|–| -- ", v)]
    out.write(f"{f.stem}: {len(d)} of {len(src)} translated; unknown {unknown}; token mismatches {bad}; dashes {dashes}\n")
