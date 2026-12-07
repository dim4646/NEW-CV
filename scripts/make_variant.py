"""Build a tailored CV PDF from data/cv-data.json + an overlay in data/variants/<name>.json.

    python3 scripts/make_variant.py trt [output.pdf]

The overlay only changes wording/order (title, summary, skills order/tags, experience bullets,
certification column order). Education, licences, certifications and dates always come from the
main file, so the variant picks up every update automatically. Variants are PDF only; they are
never written into the site.
"""
import copy
import json
import os
import sys

import cvdata
import make_cv

VARIANTS = cvdata.ROOT / "data" / "variants"


def names():
    return sorted(p.stem for p in VARIANTS.glob("*.json"))


def apply(data, v):
    d = copy.deepcopy(data)
    d["person"]["title"] = v["title"]
    d["summary"] = {**d["summary"], "pdf": v["summary_pdf"]} if isinstance(d["summary"], dict) else v["summary_pdf"]

    def skill_key(s):
        t = s["title"]
        return t.get("web") if isinstance(t, dict) else t

    by_title = {skill_key(s): s for s in d["skills"]}
    missing = [t for t in v["skills_order"] if t not in by_title]
    if missing:
        raise SystemExit(f"Variant skills not found in cv-data.json: {missing}")
    d["skills"] = [by_title[t] for t in v["skills_order"]] + [s for s in d["skills"] if skill_key(s) not in v["skills_order"]]
    for title, ins in v.get("skill_tags_insert", {}).items():
        tags = by_title[title]["tags"]
        pos = 0 if ins["after"] is None else [cvdata.pick(t, "pdf") for t in tags].index(ins["after"]) + 1
        tags[pos:pos] = ins["tags"]

    if len(v["bullets_pdf"]) != len(d["experience"]):
        raise SystemExit("Variant bullets_pdf must have one list per job in cv-data.json (a job was added/removed: update the variant).")
    for job, bl in zip(d["experience"], v["bullets_pdf"]):
        job["bullets"] = {**job["bullets"], "pdf": bl}
    return d


def build(name, out=None):
    v = json.load(open(VARIANTS / f"{name}.json", encoding="utf-8"))
    out = os.path.expanduser(out or v["output"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pages = make_cv.build(apply(cvdata.load(), v), out, tuple(v.get("cert_right_order", ("hanwha", "networking"))))
    print(f"Variant '{name}' written: {out} ({pages} pages)")
    if pages != 2:
        print(f"WARNING: variant '{name}' is {pages} pages (target is 2)")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(f"usage: make_variant.py <name> [out.pdf]   variants: {names()}")
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
