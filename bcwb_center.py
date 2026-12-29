#!/usr/bin/env python3
"""
BCWB control centre helper, V7.8.

Prepares the database document that the control centre artifact shows ("Packs" tab), from the
center.json written by bcwb_pack.py.

Usage:
    python3 bcwb_center.py files out/<pack folder>
        Prints, one per line, the absolute paths of the images, the carousel PDF and pack.html to upload to the
        control centre's asset store (Artifact tool, publish with url, file_paths, asset: true;
        at most 25 files per call).

    python3 bcwb_center.py finalize out/<pack folder> uploads.json
        uploads.json maps each uploaded file's base name to the asset id returned by the upload,
        for example {"daily_00-cover.png": "3f2a...", "daily_carousel_2026-11-04.pdf": "9bc1..."}.
        Writes out/<pack folder>/center_doc.json, ready for ArtifactData set:
        collection "packs", doc_id = the pack folder name, file_path = center_doc.json.

Exit codes: 0 OK, 1 error (missing file, document too large, unmapped image).
"""
import datetime as dt
import json
import os
import sys

MAX_BYTES = 240 * 1024  # the centre's database refuses documents over 256 KiB


def load(folder):
    path = os.path.join(folder, "center.json")
    if not os.path.exists(path):
        sys.exit(f"ERROR: {path} not found, run bcwb_pack.py first")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_files(folder):
    c = load(folder)
    files = [i["file"] for i in c.get("images", [])]
    if c.get("carousel_pdf_file"):
        files.append(c["carousel_pdf_file"])
    if c.get("annex_file"):
        files.append(c["annex_file"])  # Water Company File data annex (.xlsx)
    if os.path.exists(os.path.join(folder, "pack.html")):
        files.append("pack.html")  # the whole pack, downloadable from the centre's calendar
    for f in files:
        print(os.path.abspath(os.path.join(folder, f)))


def cmd_finalize(folder, uploads_path):
    c = load(folder)
    with open(uploads_path, encoding="utf-8") as fh:
        ids = json.load(fh)
    missing = []
    images = []
    for i in c.get("images", []):
        base = os.path.basename(i["file"])
        if base not in ids:
            missing.append(base)
            continue
        images.append({"vid": i["vid"], "asset_id": ids[base], "alt": i.get("alt", "")})
    pdf = None
    if c.get("carousel_pdf_file"):
        base = os.path.basename(c["carousel_pdf_file"])
        pdf = ids.get(base)
        if not pdf:
            missing.append(base)
    annex = None
    if c.get("annex_file"):
        annex = ids.get(os.path.basename(c["annex_file"]))
        if not annex:
            missing.append(os.path.basename(c["annex_file"]))
    doc = {k: v for k, v in c.items() if k not in ("images", "carousel_pdf_file", "annex_file")}
    doc.update({"images": images, "carousel_pdf": pdf, "pack_html": ids.get("pack.html"), "annex_xlsx": annex,
                "created_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()})
    if missing:
        doc.setdefault("warnings", []).append({"where": "centre", "message": "images not uploaded: " + ", ".join(missing)})
    raw = json.dumps(doc, ensure_ascii=False)
    if len(raw.encode("utf-8")) > MAX_BYTES:
        # keep everything publishable; trim the French notes first
        for p in doc["pieces"]:
            if p.get("group", "").startswith("Pour toi") and p.get("md"):
                p["md"] = p["md"][:4000] + "\n\n(Texte complet dans pack.html.)"
        raw = json.dumps(doc, ensure_ascii=False)
    if len(raw.encode("utf-8")) > MAX_BYTES and doc.get("cours", {}).get("md"):
        # then shorten the course text (the quiz and the concepts stay whole)
        over = len(raw.encode("utf-8")) - MAX_BYTES + 2000
        md = doc["cours"]["md"]
        doc["cours"]["md"] = md[:max(4000, len(md) - over)] + "\n\n(Suite du cours dans pack.html.)"
        raw = json.dumps(doc, ensure_ascii=False)
    if len(raw.encode("utf-8")) > MAX_BYTES:
        sys.exit(f"ERROR: document is {len(raw.encode('utf-8'))} bytes, over the {MAX_BYTES} limit")
    out = os.path.join(folder, "center_doc.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(raw)
    print(out)
    print(f"{len(images)} images, carousel PDF: {'yes' if pdf else 'no'}, pack.html: {'yes' if doc.get('pack_html') else 'no'}, {len(raw.encode('utf-8'))} bytes"
          + (f", NOT UPLOADED: {', '.join(missing)}" if missing else ""))
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "files":
        cmd_files(sys.argv[2])
    elif len(sys.argv) >= 4 and sys.argv[1] == "finalize":
        cmd_finalize(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
