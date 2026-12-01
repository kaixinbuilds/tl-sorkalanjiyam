#!/usr/bin/env python3
"""Read the 'Units and teaching weeks' row of the four 2027 TL SOW workbooks.

Usage:  python3 tools/read_sow.py "<.../2027/02 SOW and Guides/SOW>" <out_dir>
Writes <out_dir>/sow.json: {course: {level: {"<book>|<unit>": {term, domain, title, domain_en, title_en}}}}
Needs openpyxl. The workbooks stay on the department drive; only unit names and terms are copied.
"""
import json, re, sys
from pathlib import Path
import openpyxl

src, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
out = {}
for c in ["G1", "G2", "G3", "HTL"]:
    ws = openpyxl.load_workbook(src / f"2027 SOW TL {c} S1-4.xlsx", read_only=True, data_only=True)["S1-S4 SOW"]
    for r in ws.iter_rows(values_only=True):
        if not (r and len(r) > 1 and r[1] and "Units and teaching weeks" in str(r[1])):
            continue
        lvl = int(str(r[0])[1])
        for term, cell in enumerate(r[2:6], 1):
            lines = str(cell or "").split("\n")
            for i, l in enumerate(lines):
                m = re.match(r"^\s*(?:([12][AB])\s+)?U(\d)\s+(.*)$", l)
                if not m:
                    continue
                book, u, ta = m.group(1) or str(lvl), int(m.group(2)), m.group(3).strip()
                en = lines[i + 1].strip() if i + 1 < len(lines) and not re.match(r"^\s*(?:[12][AB]\s+)?U\d", lines[i + 1]) else ""
                rec = {"term": term}
                if "not in the roadmap" in ta:
                    rec.update(domain="", title="", title_en="")
                else:
                    p = [x.strip() for x in ta.split("/")]
                    e = [x.strip() for x in en.split("/")]
                    rec.update(domain=p[0], title=p[-1], domain_en=e[0] if e else "", title_en=e[-1] if e else "")
                out.setdefault(c, {}).setdefault(str(lvl), {})[f"{book}|{u}"] = rec
(out_dir / "sow.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print({c: {l: len(v) for l, v in out[c].items()} for c in out})
