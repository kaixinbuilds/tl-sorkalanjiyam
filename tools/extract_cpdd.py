#!/usr/bin/env python3
"""Catalogue what Tamil vocabulary BVSS students are meant to learn, and when.

Usage:
    python3 tools/extract_cpdd.py "<.../CPDD Resources (2021 Syllabus) - Evergreen/_Markdown>" "<scratch dir with school lists>"

Structure follows the ML catalogue (Lumbung Kata) and Vocab Summit (btvssclunit/VocabSummit):
    course -> level -> unit -> component (textbook section) -> item

Sources, in order of authority:
  1. 2021 TL syllabus, appendices 4 and 5: the mரபுத்தொடர் (idiom) and இணைமொழி (word pair)
     lists for each course and year. This fixes WHEN (the year) for every item.
  2. CPDD teacher guides (overview tables and lesson plans): used to find WHICH UNIT teaches
     an item. An item is placed in a unit only if it is named in exactly one unit of that
     course and year; otherwise it stays in the year under "unit not identified".
  3. Each unit's "சொற்பொருள் அறிவோம்" (word meaning) sections: the words themselves are in the
     student textbook, not in the guides, so the section is listed with status "not yet listed".
  4. BVSS-made lists: the 2026 TL PLT 50 high-frequency verbs (G1/G2), and the department's
     idiom lists, which supply meanings for syllabus items.

Writes data/<course>.json (g1, g2, g3, htl) and data/id_registry.json (stable IDs).
"""
import json, re, sys, unicodedata
from collections import OrderedDict, defaultdict, Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MD = Path(sys.argv[1])
SCHOOL = Path(sys.argv[2]) if len(sys.argv) > 2 else None
TG = MD / "TL Teachers Guide"
SYL = MD / "4. TL T&L Syllabus Secondary 2021.pdf.md"

COURSES = OrderedDict([
    ("G1", ("g1", "அடிப்படைத் தமிழ் · G1 (Basic Tamil)")),
    ("G2", ("g2", "தமிழ் (வழக்கநிலை ஏட்டுக்கல்வி) · G2 (Normal Academic)")),
    ("G3", ("g3", "தமிழ் (விரைவுநிலை) · G3 (Express)")),
    ("HTL", ("htl", "உயர்தமிழ் · Higher Tamil")),
])
SYL_COURSE = {"விரைவு": "G3", "வழக்கம்": "G2", "உயர்தமிழ்": "HTL"}
NOUNIT = "அலகு அடையாளம் காணப்படவில்லை · Unit not identified"
TYPE_IDIOM, TYPE_PAIR, TYPE_PROVERB, TYPE_VERB = "மரபுத்தொடர்", "இணைமொழி", "பழமொழி", "அடிப்படை வினைச்சொல்"
TYPE_EN = {TYPE_IDIOM: "idiom", TYPE_PAIR: "word pair", TYPE_PROVERB: "proverb", TYPE_VERB: "core verb"}


def tidy(s):
    s = unicodedata.normalize("NFC", s).replace("‌", "").replace("‍", "").replace("­", "")
    s = re.sub(r"\s+", " ", s).replace("அ முதமும்", "அமுதமும்")  # PDF conversion split
    s = re.sub(r"\s+,", ",", s)
    return s.strip(" .,;:'‘’\"“”()")


def key(s):
    """Match key: no spaces or punctuation, so ஓட்டம் பிடித்தல் == ஓட்டம்பிடித்தல்."""
    return re.sub(r"[\s\-–.,;:'‘’\"“”()/\\?!]", "", unicodedata.normalize("NFC", s).replace("‌", "").replace("‍", ""))


# ---------- 1. syllabus appendices ----------
def parse_syllabus():
    lines = SYL.read_text(encoding="utf-8").split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == "மரபுத்தொடர்கள்" and i > 1000)
    items = []  # dicts: type, course, level, no, w
    typ = course = None
    lvl = None
    for l in lines[start:start + 500]:
        s = l.strip()
        if s.startswith("மரபுத்தொடர்கள்"):
            typ = TYPE_IDIOM; continue
        if s.startswith("இணைமொழிகள்"):
            typ = TYPE_PAIR; continue
        if s.startswith("பின்னிணைப்பு 6") or s.startswith("பின்னிணைப்பு 7"):
            break
        for frag, c in SYL_COURSE.items():
            if s.startswith("தமிழ் (" + frag) or (frag == "உயர்தமிழ்" and s.startswith(frag)):
                course = c; lvl = None
        m = re.match(r"^உயர்நிலை ([1-5])", s)
        if m:
            lvl = int(m.group(1)); continue
        if not (typ and course and lvl) or s.startswith("##"):
            continue
        for no, w in re.findall(r"(?:^|\s)(\d{1,3})\s+([^\d]+?)(?=\s+\d{1,3}\s|$)", s):
            w = tidy(w)
            if w:
                items.append({"type": typ, "course": course, "level": lvl, "no": int(no), "w": w})
    return items


# ---------- 2. guides: units, titles, sections ----------
LEVEL_DIR = re.compile(r"^([1-4])(G1|G2|G3|HTL) TG$")


def book_of(name, level):
    m = re.search(r"(?<!\d)([12])\s?([AB])(?![a-zA-Z])", name)
    return f"{m.group(1)}{m.group(2)}" if m and int(m.group(1)) == level else ""


def unit_of_file(name):
    m = re.search(r"தொகுதி\s*(\d)\s*[–-]\s*பாடத்தயாரிப்பு", name)
    return int(m.group(1)) if m else None


ROW = re.compile(r"^\|\s*(\d)\.(\d{1,2})\s*\|")
UNIT_HDR = re.compile(r"^\|\s*தொகுதி\s*(\d)\b([^|]*)\|")
LESSON = re.compile(r"(?m)^\s*(\d)\.(\d{1,2})\s+\S")
TITLE = re.compile(r"தொகுதி\s*(\d)\s*[:：]\s*([^\n|<]{2,40})")


def guide_docs(course, level):
    d = TG / f"{level}{course} TG"
    if not d.exists():
        return []
    out = []
    for f in sorted(p for p in d.glob("*.md") if not p.name.startswith("._")):
        out.append((f, book_of(f.name, level), unit_of_file(f.name), f.read_text(encoding="utf-8")))
    return out


def scan_units(course, level, docs):
    """Return {(book, unit_no): {"title":..., "sections": Counter}} and a locator for text positions."""
    units = OrderedDict()
    titles = defaultdict(Counter)
    for f, book, fixed, text in docs:
        for m in TITLE.finditer(text):
            t = tidy(m.group(2))
            if 1 < len(t) < 40 and not re.search(r"\d", t):
                titles[(book, int(m.group(1)))][t] += 1
        cur = fixed
        for line in text.split("\n"):
            h = UNIT_HDR.match(line)
            if h:
                cur = int(h.group(1)); units.setdefault((book, cur), Counter()); continue
            r = ROW.match(line)
            if r:
                u = int(r.group(1)) if fixed is None else fixed
                units.setdefault((book, u), Counter())
                cells = [c.strip() for c in line.split("|")]
                names = [c for c in cells[3:] if c and not re.fullmatch(r"\d+", c)]
                if names:
                    for n in re.split(r"<br>", names[0]):
                        n = tidy(n)
                        if n:
                            units[(book, u)][n] += 1
        if fixed is not None:
            units.setdefault((book, fixed), Counter())
    # drop phantom units with no sections and a book that doesn't fit
    units = OrderedDict((k, v) for k, v in units.items() if v)
    return units, {k: v.most_common(1)[0][0] for k, v in titles.items()}


def positions(text, fixed):
    """List of (offset, unit_no) markers to locate which unit a text offset belongs to."""
    if fixed is not None:
        return [(0, fixed)]
    marks = []
    for m in re.finditer(r"(?m)^\|\s*தொகுதி\s*(\d)\b", text):
        marks.append((m.start(), int(m.group(1))))
    for m in re.finditer(r"(?m)^\|\s*(\d)\.\d{1,2}\s*\|", text):
        marks.append((m.start(), int(m.group(1))))
    for m in LESSON.finditer(text):
        marks.append((m.start(), int(m.group(1))))
    for m in re.finditer(r"தொகுதி\s*(\d)\s*[:：]", text):
        marks.append((m.start(), int(m.group(1))))
    return sorted(marks)


def unit_at(marks, off):
    u = None
    for p, n in marks:
        if p > off:
            break
        u = n
    return u


def locate(item_key, docs):
    """Units (book, unit) where an item is named in this course-year's guides."""
    found = Counter()
    for f, book, fixed, text in docs:
        flat = []
        idx = []
        for i, ch in enumerate(text):
            if ch in " \t\n\r-–.,;:'‘’\"“”()/\\‌‍":
                continue
            flat.append(ch); idx.append(i)
        flat = "".join(flat)
        if item_key not in flat:
            continue
        marks = positions(text, fixed)
        for m in re.finditer(re.escape(item_key), flat):
            u = unit_at(marks, idx[m.start()])
            if u:
                found[(book, u)] += 1
    return found


PROVERB_ROW = re.compile(r"‘([^’]{4,60})’")


# Quoted phrases near "பழமொழி" that are lesson titles or prompts, not proverbs (checked by hand, Dec 2026).
NOT_PROVERBS = {"பொய்த் தகவலைக் கண்டுபிடி", "அடுத்து என்ன நடைபெறும் என்று நினைக்கிறீர்கள்", "நண்பன் அளித்த ஊக்கம்",
                "கண்ணுக்குத் தெரியாத செலவு"}


def proverbs(docs):
    """Proverbs quoted near the word பழமொழி in the guides."""
    out = OrderedDict()
    stop = {key(x) for x in NOT_PROVERBS}
    for f, book, fixed, text in docs:
        marks = positions(text, fixed)
        for m in re.finditer(r"பழமொழி", text):
            base = max(0, m.start() - 600)
            seg = text[base: m.start() + 900]
            for q in PROVERB_ROW.finditer(seg):
                w = tidy(q.group(1))
                k = key(w)
                if len(w.split()) < 3 or k in stop:
                    continue
                u = unit_at(marks, base + q.start())
                if not u:
                    continue
                # merge spelling/spacing variants (e.g. ஆழ / அழ): same length, at most 2 letters differ
                hit = next((x for x in out if len(key(x)) == len(k) and sum(a != b for a, b in zip(key(x), k)) <= 2), None)
                out.setdefault(hit or w, set()).add((book, u))
    return out


# ---------- 4. school lists ----------
def school_meanings():
    """Idiom/pair meanings from the BVSS department lists (Tamil meaning, English if given)."""
    mean = {}
    if not SCHOOL:
        return mean
    for name, has_en in (("16.txt", True), ("8.txt", False), ("9.txt", False), ("10.txt", False)):
        p = SCHOOL / "txt" / name
        if not p.exists():
            continue
        L = [l.strip() for l in p.read_text(encoding="utf-8").split("\n") if l.strip() and l.strip() != "•"]
        L = [re.sub(r"^•\s*", "", l) for l in L]
        i = 0
        while i < len(L) - 1:
            if re.fullmatch(r"\d{1,3}", L[i]) and i + 2 < len(L):
                w, mn = L[i + 1], L[i + 2]
                en = L[i + 3] if has_en and i + 3 < len(L) and re.search(r"[A-Za-z]", L[i + 3]) else ""
                k = key(w)
                if k not in mean and not re.search(r"[A-Za-z]", mn):
                    mean[k] = {"m": tidy(mn), "en": tidy(en), "src": "BVSS TL idiom list (" + name + ")"}
                i += 4 if en else 3
                continue
            # bullet lists: word line then meaning line
            if not has_en and name == "10.txt" and not re.search(r"[A-Za-z0-9]", L[i] + L[i + 1]):
                k = key(L[i])
                if k not in mean and len(L[i]) < 30:
                    mean[k] = {"m": tidy(L[i + 1]), "en": "", "src": "BVSS TL idiom list (Sec 2 G2)"}
                i += 2
                continue
            i += 1
    return mean


SRC_NAME = {"16.txt": "Idioms Sec1-4 (Express) Tamil Sudar Syllabus.doc", "8.txt": "Idioms and Phrases Sec 1 Express List.docx",
            "9.txt": "Idioms and Phrases 4 Express List.docx", "10.txt": "IDIOMS SEC 2G2 List.docx"}


# ---------- build ----------
def main():
    syl = parse_syllabus()
    meanings = school_meanings()
    reg_path = DATA / "id_registry.json"
    registry = json.loads(reg_path.read_text()) if reg_path.exists() else {}
    next_no = defaultdict(int)
    for v in registry.values():
        c, n = v.rsplit("-", 1)
        next_no[c] = max(next_no[c], int(n))

    def new_id(course, k):
        if k in registry:
            return registry[k]
        pre = f"TL-{course}"
        next_no[pre] += 1
        registry[k] = f"{pre}-{next_no[pre]:04d}"
        return registry[k]

    verbs = json.loads((SCHOOL / "verbs.json").read_text()) if SCHOOL and (SCHOOL / "verbs.json").exists() else []
    # 2027 SOW units and terms (made by tools/read_sow.py from the 2027 SOW workbooks)
    sow = json.loads((SCHOOL / "sow.json").read_text()) if SCHOOL and (SCHOOL / "sow.json").exists() else {}
    report = {}
    for course, (slug, cname) in COURSES.items():
        levels_out = []
        total = placed = 0
        all_levels = sorted({i["level"] for i in syl if i["course"] == course} | {1, 2, 3, 4})
        for level in all_levels:
            docs = guide_docs(course, level)
            units, titles = scan_units(course, level, docs) if docs else (OrderedDict(), {})
            sow_units = sow.get(course, {}).get(str(level), {})
            comp = OrderedDict()  # (book,u) -> component name -> list
            # skeleton: every unit in the 2027 SOW, then any unit the guides add
            for bk in sow_units:
                b, u = bk.split("|")
                comp[(b if not b.isdigit() else "", int(u))] = OrderedDict()
            for f, book, fixed, text in docs:
                if fixed is not None:
                    comp.setdefault((book, fixed), OrderedDict())
            if not sow_units:  # no SOW: trust the guide's own unit list
                for (book, u) in units:
                    comp.setdefault((book, u), OrderedDict())
            valid = set(comp)
            for bu in comp:
                has_sec = any("சொற்பொருள்" in s for s in units.get(bu, {}))
                comp[bu]["பாடநூல் சொற்கள் · Textbook words"] = {
                    "status": "unknown",
                    "note": ("இன்னும் பட்டியலிடப்படவில்லை · Not yet listed. The unit's new words are printed in the student textbook"
                             + (" (சொற்பொருள் அறிவோம் section)" if has_sec else "")
                             + "; the teacher guide does not reproduce them."),
                    "words": []}

            def locate_valid(k):
                w = locate(k, docs) if docs else Counter()
                return Counter({bu: n for bu, n in w.items() if bu in valid})
            loose = []
            # syllabus items for this course+level, plus items from other lists named in this course's guides (G1)
            mine = [i for i in syl if i["course"] == course and i["level"] == level]
            seen = set()
            for it in mine:
                k = key(it["w"]); seen.add((it["type"], k))
                where = locate_valid(k)
                rec = {"w": it["w"], "type": it["type"], "src": f"TL syllabus 2021, appendix {'4' if it['type']==TYPE_IDIOM else '5'} no. {it['no']}"}
                if k in meanings:
                    rec["meaning"] = meanings[k]["m"]
                    if meanings[k]["en"]:
                        rec["meaning_en"] = meanings[k]["en"]
                    rec["meaning_src"] = SRC_NAME.get(meanings[k]["src"].split("(")[-1].rstrip(")"), meanings[k]["src"])
                rec["id"] = new_id(course, f"{course}|{it['type']}|{k}")
                total += 1
                if len(where) == 1:
                    (bu, _), = where.items()
                    if bu not in comp:
                        comp[bu] = OrderedDict()
                    comp[bu].setdefault(it["type"] + "கள்" if it["type"] != TYPE_PAIR else "இணைமொழிகள்", {"status": "listed", "words": []})["words"].append(rec)
                    placed += 1
                else:
                    if len(where) > 1:
                        rec["note"] = "Named in more than one unit: " + ", ".join(f"{b or level} U{u}" for b, u in sorted(where))
                    loose.append(rec)
            # G1 has no syllabus list: pick up any syllabus idiom/pair named in its guides
            if course == "G1" and docs:
                pool = {(i["type"], key(i["w"])): i for i in syl}
                for (typ, k), it in pool.items():
                    if (typ, k) in seen or len(k) < 4:
                        continue
                    where = locate_valid(k)
                    if len(where) == 1:
                        (bu, _), = where.items()
                        rec = {"w": it["w"], "type": typ, "src": "CPDD teacher guide (G1); item is on the syllabus list for other courses",
                               "id": new_id(course, f"{course}|{typ}|{k}")}
                        if k in meanings:
                            rec["meaning"] = meanings[k]["m"]
                        comp.setdefault(bu, OrderedDict()).setdefault(
                            "மரபுத்தொடர்கள்" if typ == TYPE_IDIOM else "இணைமொழிகள்", {"status": "listed", "words": []})["words"].append(rec)
                        seen.add((typ, k)); total += 1; placed += 1
            # proverbs named in the guides
            for w, where in (proverbs(docs).items() if docs else []):
                where = {bu for bu in where if bu in valid}
                rec = {"w": w, "type": TYPE_PROVERB, "src": "CPDD teacher guide (quoted in a lesson)", "id": new_id(course, f"{course}|{TYPE_PROVERB}|{key(w)}")}
                total += 1
                if len(where) == 1:
                    bu = next(iter(where))
                    comp.setdefault(bu, OrderedDict()).setdefault("பழமொழிகள்", {"status": "listed", "words": []})["words"].append(rec); placed += 1
                else:
                    loose.append(rec)
            # BVSS PLT core verbs: G1 and G2, taught Sec 1-2 (no unit)
            if course in ("G1", "G2") and level == 1 and verbs:
                core = []
                for v in verbs:
                    r = {"w": v["w"], "type": TYPE_VERB, "meaning_en": v["en"], "example": v["s"], "group": v["cat"],
                         "src": "BVSS TL PLT 2026: 50 high-frequency verbs (Categorized Tamil Verbs and Sentences.docx)",
                         "id": new_id(course, f"{course}|{TYPE_VERB}|{key(v['w'])}")}
                    core.append(r)
                total += len(core)
            else:
                core = []
            units_out = []
            for (book, u), cs in sorted(comp.items(), key=lambda kv: (kv[0][0], kv[0][1])):
                s = sow_units.get(f"{book or level}|{u}", {})
                units_out.append({"unit": f"தொகுதி {u}", "code": f"{book + ' ' if book else ''}U{u}", "book": book or str(level),
                                  "title": s.get("title") or titles.get((book, u), ""), "title_en": s.get("title_en", ""),
                                  "domain": s.get("domain", ""), "domain_en": s.get("domain_en", ""),
                                  "term": s.get("term"),
                                  "components": [{"component": n, **c} for n, c in cs.items()]})
            if core:
                units_out.append({"unit": "PLT", "book": "BVSS", "title": "50 அடிப்படை வினைச்சொற்கள் · 50 core verbs (school-made)",
                                  "when": "Sec 1–2, G1/G2. Piloted with Sec 2 G1/G2 in 2026; planned for Sec 1 in 2027. Not tied to a textbook unit.",
                                  "components": [{"component": g, "status": "listed", "words": [r for r in core if r["group"] == g]}
                                                 for g in OrderedDict.fromkeys(r["group"] for r in core)]})
            if loose:
                units_out.append({"unit": NOUNIT, "book": "", "title": "",
                                  "components": [{"component": "மரபுத்தொடர்கள்", "status": "listed", "words": [r for r in loose if r["type"] == TYPE_IDIOM]},
                                                 {"component": "இணைமொழிகள்", "status": "listed", "words": [r for r in loose if r["type"] == TYPE_PAIR]},
                                                 {"component": "பழமொழிகள்", "status": "listed", "words": [r for r in loose if r["type"] == TYPE_PROVERB]}]})
                units_out[-1]["components"] = [c for c in units_out[-1]["components"] if c["words"]]
            if not docs and not mine:
                continue
            levels_out.append({"level": f"உயர்நிலை {level} · Sec {level}", "n": level, "units": units_out,
                               "guide": bool(docs)})
        out = {"meta": {"course": course, "courseName": cname, "generated": str(date.today()), "itemCount": total,
                        "placedInUnit": placed, "schemaVersion": 1,
                        "sources": ["MOE Tamil Language Syllabus (Secondary) 2021, appendices 4–5",
                                    "CPDD 2021-syllabus teacher guides (unit and section placement only)",
                                    "BVSS TL department idiom lists; BVSS TL PLT 2026 core-verb list"]},
               "levels": levels_out}
        (DATA / f"{slug}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        report[course] = (total, placed)
    reg_path.write_text(json.dumps(registry, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    syl_counts = Counter((i["course"], i["type"]) for i in syl)
    print("syllabus items:", dict(syl_counts))
    print("course totals (items, placed in a unit):", report)


if __name__ == "__main__":
    main()
