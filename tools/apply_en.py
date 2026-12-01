#!/usr/bin/env python3
"""Re-apply the English drafts in tools/en_draft.json to data/*.json after a rebuild.

Usage: python3 tools/apply_en.py
The drafts were machine-translated on 1 Dec 2026 and are to be checked by the language team.
ML words get "en"; TL items without a department English meaning get "meaning_en" plus "en_draft": 1.
"""
import glob, json
from pathlib import Path
root = Path(__file__).resolve().parent.parent
en = json.loads((root / "tools/en_draft.json").read_text(encoding="utf-8"))
for f in sorted(glob.glob(str(root / "data/*.json"))):
    if "registry" in f:
        continue
    d = json.loads(Path(f).read_text(encoding="utf-8"))
    n = 0
    for L in d["levels"]:
        for u in L["units"]:
            for c in u["components"]:
                for w in c.get("words", []):
                    e = en.get(w["w"])
                    if not e:
                        continue
                    if "jenis" in w:
                        w["en"] = e
                    elif not w.get("meaning_en") or w.get("en_draft"):
                        w["meaning_en"], w["en_draft"] = e, 1
                    else:
                        continue
                    n += 1
    Path(f).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(Path(f).name, n)
