#!/usr/bin/env python3
"""
resume_tool.py — deterministic helpers for the `cv` skill.

Claude decides WHAT to write; this script makes sure the Word layout is never broken.

Commands
  scan    <master.docx>                       Layout verdict + structure map (works / partly works / does not work)
  measure <master.docx> [--json]               Every paragraph: index, style, length, list/bullet flag, mixed formatting
  apply   <master.docx> <out.docx> <edits.json> Copy master, replace text of listed paragraphs, never touch the master
  verify  <master.docx> <out.docx> [--edits edits.json] [--terms terms.txt]
                                               Checks: paragraph count, styles, per-paragraph length, total length,
                                               and (optionally) which job-description terms appear in the result

edits.json format
  [
    {"idx": 12, "text": "New bullet text"},                    # replaces whole paragraph (first run keeps formatting)
    {"idx": 30, "runs": {"0": "Senior Data Analyst"}, "title": true}
                                                               # title line: rewrite only the given runs, keep tabs/dates
  ]

Requires: python-docx  (pip install python-docx)
"""
import json
import shutil
import sys
from pathlib import Path

try:
    from docx import Document
    from docx.oxml.ns import qn
except ImportError:  # pragma: no cover
    sys.exit("python-docx is missing. Install it with: pip install python-docx")


# ---------- helpers ----------

def all_paragraphs(doc):
    """Every w:p in document order, including tables and text boxes, as (element, context)."""
    body = doc.element.body
    out = []
    for p in body.iter(qn("w:p")):
        ctx = "body"
        anc = p.getparent()
        while anc is not None and anc is not body:
            if anc.tag == qn("w:txbxContent"):
                ctx = "textbox"
                break
            if anc.tag == qn("w:tc"):
                ctx = "table"
            anc = anc.getparent()
        out.append((p, ctx))
    return out


def p_text(p):
    out = []
    for el in p.iter(qn("w:t"), qn("w:tab")):
        out.append("\t" if el.tag == qn("w:tab") else (el.text or ""))
    return "".join(out)


def p_runs(p):
    return [r for r in p.findall(qn("w:r"))]


def run_text(r):
    return "".join(t.text or "" for t in r.iter(qn("w:t")))


def run_has_tab(r):
    return r.find(qn("w:tab")) is not None


def run_fmt_key(r):
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        return ()
    keys = []
    for tag in ("w:b", "w:i", "w:u", "w:color", "w:highlight", "w:rFonts", "w:sz"):
        el = rpr.find(qn(tag))
        if el is not None:
            val = el.get(qn("w:val"))
            keys.append((tag, val if val is not None else "on"))
    return tuple(keys)


def p_style(p):
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        return ""
    st = ppr.find(qn("w:pStyle"))
    return st.get(qn("w:val")) if st is not None else ""


def p_is_list(p):
    ppr = p.find(qn("w:pPr"))
    numbered = ppr is not None and ppr.find(qn("w:numPr")) is not None
    style = p_style(p).lower()
    text = p_text(p).lstrip()
    manual_bullet = text[:1] in {"•", "-", "–", "▪", "◦", "●", "*"}
    return numbered or "list" in style or "bullet" in style or manual_bullet


def p_mixed(p):
    keys = {run_fmt_key(r) for r in p_runs(p) if run_text(r).strip()}
    return len(keys) > 1


def p_has_hyperlink(p):
    return p.find(qn("w:hyperlink")) is not None


def describe(path):
    doc = Document(path)
    rows = []
    for i, (p, ctx) in enumerate(all_paragraphs(doc)):
        t = p_text(p)
        rows.append({
            "idx": i,
            "context": ctx,
            "style": p_style(p),
            "chars": len(t),
            "is_list": p_is_list(p),
            "mixed_formatting": p_mixed(p),
            "has_tab": any(run_has_tab(r) for r in p_runs(p)),
            "hyperlink": p_has_hyperlink(p),
            "runs": len(p_runs(p)),
            "text": t,
        })
    return doc, rows


# ---------- commands ----------

def cmd_measure(path, as_json=False):
    _, rows = describe(path)
    total = sum(r["chars"] for r in rows)
    if as_json:
        print(json.dumps({"total_chars": total, "paragraphs": rows}, ensure_ascii=False, indent=1))
        return
    print(f"{'idx':>4} {'ctx':<7} {'list':<4} {'mix':<3} {'chars':>5}  style / text")
    for r in rows:
        if not r["text"].strip():
            continue
        print(f"{r['idx']:>4} {r['context']:<7} {'Y' if r['is_list'] else '':<4} "
              f"{'Y' if r['mixed_formatting'] else '':<3} {r['chars']:>5}  "
              f"[{r['style'] or '-'}] {r['text'][:90]}")
    print(f"\nTOTAL CHARACTERS: {total}")


def cmd_scan(path):
    doc, rows = describe(path)
    body = doc.element.body
    textboxes = len(list(body.iter(qn("w:txbxContent"))))
    multi_col = any(int(c.get(qn("w:num"), "1")) > 1 for c in body.iter(qn("w:cols")))
    text_rows = [r for r in rows if r["text"].strip()]
    bullets = [r for r in text_rows if r["is_list"]]
    in_tables = [r for r in bullets if r["context"] == "table"]
    in_boxes = [r for r in text_rows if r["context"] == "textbox"]
    mixed = [r for r in bullets if r["mixed_formatting"]]

    reasons = []
    if in_boxes and len(in_boxes) >= len(text_rows) / 2:
        reasons.append("most of the text sits inside text boxes")
    if not text_rows:
        reasons.append("no readable text was found")

    if reasons:
        verdict = "DOES NOT WORK"
    elif mixed or in_boxes or multi_col:
        verdict = "PARTLY WORKS"
    else:
        verdict = "WORKS"

    print(f"VERDICT: {verdict}")
    if reasons:
        print("Reason: " + "; ".join(reasons))
    print(f"Paragraphs with text: {len(text_rows)}")
    print(f"List/bullet paragraphs: {len(bullets)} (inside tables: {len(in_tables)})")
    print(f"Prose paragraphs (non-list): {len(text_rows) - len(bullets)}")
    print(f"Text boxes: {textboxes} | Multi-column sections: {'yes' if multi_col else 'no'}")
    print(f"Bullets with mixed bold/italic inside (will be skipped): {len(mixed)}"
          + (f" -> idx {[r['idx'] for r in mixed]}" if mixed else ""))
    tabbed = [r for r in text_rows if r["has_tab"]]
    if tabbed:
        print(f"Lines with tabs (likely title/date lines): idx {[r['idx'] for r in tabbed][:15]}")
    print(f"TOTAL CHARACTERS: {sum(r['chars'] for r in rows)}")
    print("\nRun `measure` to see every paragraph. Claude must confirm the summary, background and "
          "current-title paragraphs by reading them; this script does not guess them.")


def cmd_apply(master, out, edits_path):
    master, out = Path(master), Path(out)
    if master.resolve() == out.resolve():
        sys.exit("Refusing to write over the master resume.")
    edits = json.loads(Path(edits_path).read_text(encoding="utf-8"))
    shutil.copyfile(master, out)
    doc = Document(out)
    paras = all_paragraphs(doc)
    problems = []
    for e in edits:
        idx = e["idx"]
        if idx >= len(paras):
            problems.append(f"idx {idx}: does not exist")
            continue
        p, _ = paras[idx]
        old = p_text(p)
        runs = p_runs(p)
        if e.get("title"):
            for k, new in e.get("runs", {}).items():
                r = runs[int(k)]
                if run_has_tab(r):
                    problems.append(f"idx {idx} run {k}: holds a tab, not edited")
                    continue
                ts = list(r.iter(qn("w:t")))
                if ts:
                    ts[0].text = new
                    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                    for t in ts[1:]:
                        t.text = ""
            continue
        new = e["text"]
        if p_mixed(p):
            problems.append(f"idx {idx}: mixed formatting inside, skipped (paste manually)")
            continue
        if len(new) > len(old):
            problems.append(f"idx {idx}: new text {len(new)} > original {len(old)} chars, skipped")
            continue
        text_runs = [r for r in runs if r.find(qn("w:t")) is not None]
        if not text_runs:
            problems.append(f"idx {idx}: no text run found, skipped")
            continue
        first = text_runs[0]
        ts = list(first.iter(qn("w:t")))
        ts[0].text = new
        ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        for t in ts[1:]:
            t.text = ""
        for r in text_runs[1:]:
            for t in r.iter(qn("w:t")):
                t.text = ""
    try:
        doc.save(out)
    except PermissionError:
        alt = out.with_name(out.stem + "-copy" + out.suffix)
        shutil.copyfile(master, alt)
        sys.exit(f"Could not save {out} (is it open in Word?). Close Word and re-run, or use {alt}.")
    print(f"Saved {out}")
    for pr in problems:
        print("WARNING " + pr)


def cmd_verify(master, out, edits_path=None, terms_path=None):
    _, a = describe(master)
    _, b = describe(out)
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + msg)
        ok = ok and cond

    check(len(a) == len(b), f"paragraph count unchanged ({len(a)} vs {len(b)})")
    check([r["style"] for r in a] == [r["style"] for r in b], "paragraph styles unchanged")
    ta, tb = sum(r["chars"] for r in a), sum(r["chars"] for r in b)
    check(tb <= ta, f"total characters {tb} <= master {ta}")

    title_idx = set()
    if edits_path:
        title_idx = {e["idx"] for e in json.loads(Path(edits_path).read_text(encoding="utf-8")) if e.get("title")}
    longer = [r["idx"] for r, s in zip(a, b) if s["chars"] > r["chars"] and r["idx"] not in title_idx]
    check(not longer, "no paragraph longer than the one it replaced" + (f" (longer: {longer})" if longer else ""))
    changed = [r["idx"] for r, s in zip(a, b) if r["text"] != s["text"]]
    print(f"INFO  changed paragraphs: {changed}")
    short = [r["idx"] for r, s in zip(a, b)
             if r["text"] != s["text"] and r["idx"] not in title_idx and s["chars"] < 0.9 * r["chars"]]
    if short:
        print(f"WARN  changed paragraphs under 90% of original length (may leave visible gaps): {short}")
    a_list = sum(1 for r in a if r["is_list"] and r["text"].strip())
    b_list = sum(1 for r in b if r["is_list"] and r["text"].strip())
    check(a_list == b_list, f"bullet count unchanged ({a_list} vs {b_list})")

    if terms_path:
        terms = [t.strip() for t in Path(terms_path).read_text(encoding="utf-8").splitlines() if t.strip()]
        full = " ".join(r["text"] for r in b).lower()
        hit = [t for t in terms if t.lower() in full]
        miss = [t for t in terms if t.lower() not in full]
        print(f"INFO  job terms present ({len(hit)}/{len(terms)}): {', '.join(hit) or '-'}")
        print(f"INFO  job terms missing: {', '.join(miss) or '-'}")

    print("RESULT: " + ("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED"))
    sys.exit(0 if ok else 1)


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    cmd = argv[1]
    if cmd == "scan":
        cmd_scan(argv[2])
    elif cmd == "measure":
        cmd_measure(argv[2], "--json" in argv)
    elif cmd == "apply" and len(argv) >= 5:
        cmd_apply(argv[2], argv[3], argv[4])
    elif cmd == "verify" and len(argv) >= 4:
        edits = argv[argv.index("--edits") + 1] if "--edits" in argv else None
        terms = argv[argv.index("--terms") + 1] if "--terms" in argv else None
        cmd_verify(argv[2], argv[3], edits, terms)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
