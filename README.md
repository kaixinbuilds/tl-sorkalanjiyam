# சொற்களஞ்சியம் · TL Vocab Catalogue

What Tamil vocabulary Bukit View Secondary School students learn, and when: course (G1, G2, G3, Higher Tamil) → year (Sec 1–4) → 2027 term → unit → section → item. A stocktake page records how the TL unit teaches vocabulary today.

**Live:** <https://kaixinbuilds.github.io/tl-sorkalanjiyam/>

Sister to the ML catalogue (Lumbung Kata). The structure follows the CL unit's [词山学海 · Vocab Summit](https://btvssclunit.github.io/VocabSummit/).

## What is in it

| Kind | Source | "By when" |
|---|---|---|
| மரபுத்தொடர் (idioms), இணைமொழி (word pairs) | MOE 2021 TL syllabus, appendices 4–5 | Year certain; unit shown only when the CPDD guide names the item in exactly one unit |
| பழமொழி (proverbs) | Quoted in CPDD guide lessons | Unit from the guide |
| 50 core verbs | BVSS TL PLT 2026 | G1/G2, Sec 1–2; no textbook unit |
| Textbook words (சொற்பொருள் அறிவோம்) | Student textbooks | **Not yet listed**: each unit carries a marker |

Meanings come from the department's idiom lists. Items with no meaning say so. Unit names and terms come from the 2027 TL SOWs.

## Unknowns are explicit

- Items whose unit could not be identified are filed under their year as *அலகு அடையாளம் காணப்படவில்லை · Unit not identified*.
- Every unit has a *பாடநூல் சொற்கள் · Textbook words: not yet listed* marker until someone types in the textbook word boxes.

## English drafts (1 Dec 2026)

The Tamil–English view gives English for every item. Where the department lists had no English, it is a machine-translated draft (`en_draft: 1`, shown as *draft*) for the TL team to check. Drafts live in `tools/en_draft.json`; after rebuilding, run `python3 tools/apply_en.py`.

## Rebuilding the data

```bash
python3 tools/read_sow.py "<drive>/2027/02 SOW and Guides/SOW" <work_dir>
python3 tools/extract_cpdd.py "<drive>/CPDD Resources (2021 Syllabus) - Evergreen/_Markdown" <work_dir>
```

`<work_dir>` holds `sow.json`, `verbs.json` (the PLT verb list) and `txt/` (plain-text copies of the department idiom lists). Item IDs (`TL-G3-0001` …) are kept in `data/id_registry.json` and stay stable across rebuilds. Commit the registry with the data.

Static site, no build step, no student data. The CPDD guides are for internal circulation, so the catalogue copies only item names, unit titles and placement, never lesson text.
