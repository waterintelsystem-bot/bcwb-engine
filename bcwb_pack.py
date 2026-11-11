#!/usr/bin/env python3
"""
BCWB pack builder, V7.1 (Blue Contrarian Water Brief).

Turns one edition folder into a single self-contained page, pack.html, where every piece
has a "Copy" button and pastes straight into Substack or LinkedIn:

  Substack      title, subtitle, free part, paid part (rich text, split at [PAYWALL])
  LinkedIn      newsletter title and body (rich text), posts and first comments (plain text),
                carousel PDF to download
  Substack Notes (plain text)
  Visuals       every image, downloadable
  Brief and delivery note (French, for Lionel only)

It also renders the visuals (bcwb_visuals.py), checks the house rules and lengths, and zips everything.

Usage:
    python3 bcwb_pack.py out/<format>_<date> [--skip-visuals] [--strict]

Edition folder (written by Claude, see PROMPT.md section 16):
    substack.md                front matter: title, subtitle; body with [PAYWALL] and [Image : NN-name] lines
    substack_teaser.md         optional free summary (Deep Water Report)
    linkedin_newsletter.md     optional, front matter: title
    linkedin_post_<name>.md    one file per post; front matter: day, time, comment (first comment)
    notes.md                   Substack Notes, separated by a line containing only +++
    brief_fr.md, livraison_fr.md
    visuals.json               spec for bcwb_visuals.py

Exit codes: 0 OK, 1 errors, 2 warnings with --strict.
No dependency beyond the standard library (bcwb_visuals.py needs Pillow and matplotlib).
"""
import argparse
import base64
import datetime as dt
import glob
import html
import json
import os
import re
import subprocess
import sys
import zipfile

VERSION = "7.4"
HERE = os.path.dirname(os.path.abspath(__file__))

TARGET_WORDS = {  # Substack body, whole piece
    "daily": (1800, 2000),
    "flagship": (4200, 5200),
    "labnotes": (1800, 2500),
    "deepwater": (5000, 8000),
}
LINKEDIN_POST_CHARS = (800, 1300)
CAROUSEL_POST_CHARS = (500, 800)
LINKEDIN_NEWSLETTER_WORDS = (900, 1200)
NOTE_CHARS = (150, 400)

BANNED_EN = ["delve", "landscape", "navigate", "tapestry", "unlock", "robust", "seamless", "game-changer",
             "game changer", "revolutionise", "revolutionize", "crucial", "pivotal", "it's worth noting",
             "in today's fast-paced world", "at the end of the day", "in an era of", "blue gold", "hidden gem",
             "don't miss out", "water is the new carbon", "excited to share"]
ADVICE_EN = ["buy the dip", "buy now", "accumulate", "undervalued", "overvalued", "price target", "worth a look",
             "on our watchlist", "strong buy", "we like the stock", "get our best ideas"]


class Report:
    def __init__(self):
        self.warnings, self.errors = [], []

    def warn(self, where, msg):
        self.warnings.append({"where": where, "message": msg})

    def error(self, where, msg):
        self.errors.append({"where": where, "message": msg})


# ---------------------------------------------------------------- reading
def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n")


def front_matter(text):
    """Tiny front matter: --- / key: value lines / ---. Returns (meta, body)."""
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].split("\n"):
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"')
            text = text[end + 4:].lstrip("\n")
    return meta, text.strip()


# ---------------------------------------------------------------- markdown subset -> HTML
IMG_RE = re.compile(r"^\[Image\s*:\s*([^\]]+)\]$")


def inline(md):
    out = html.escape(md, quote=False)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", out)
    return out


def md_to_html(md, images=None):
    """House markdown subset: headings, one-level lists, bold, italic, links, one block per line.
    [Image : id] lines become a visible marker (with a thumbnail when the image exists)."""
    images = images or {}
    blocks, lst, lst_tag = [], [], None

    def flush():
        nonlocal lst, lst_tag
        if lst:
            blocks.append(f"<{lst_tag}>" + "".join(f"<li>{x}</li>" for x in lst) + f"</{lst_tag}>")
        lst, lst_tag = [], None

    for raw in md.split("\n"):
        line = raw.strip()
        if not line:
            flush()
            continue
        m_ul = re.match(r"^[-*]\s+(.*)$", line)
        m_ol = re.match(r"^\d+[.)]\s+(.*)$", line)
        if m_ul or m_ol:
            tag = "ul" if m_ul else "ol"
            if lst_tag and lst_tag != tag:
                flush()
            lst_tag = tag
            lst.append(inline((m_ul or m_ol).group(1)))
            continue
        flush()
        m_img = IMG_RE.match(line)
        if m_img:
            vid = m_img.group(1).strip()
            thumb = images.get(vid)
            img_html = f'<img src="{thumb}" alt="">' if thumb else ""
            blocks.append(f'<div class="marker" data-nocopy="1">{img_html}<span>Insert image here: '
                          f'<b>{html.escape(vid)}</b></span></div>')
            continue
        if line == "[Subscribe button]":
            blocks.append('<div class="marker" data-nocopy="1"><span>Insert the Substack subscribe button here'
                          '</span></div>')
            continue
        m_h = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m_h:
            level = len(m_h.group(1))
            level = 2 if level == 1 else level
            blocks.append(f"<h{level}>{inline(m_h.group(2))}</h{level}>")
            continue
        blocks.append(f"<p>{inline(line)}</p>")
    flush()
    return "\n".join(blocks)


def md_to_plain(md):
    """LinkedIn posts and Substack Notes keep no formatting: strip markdown, keep line breaks."""
    out = []
    for line in md.split("\n"):
        s = line.rstrip()
        s = re.sub(r"^#{1,3}\s+", "", s)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"\1 (\2)", s)
        s = s.replace("**", "")
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", s)
        s = re.sub(r"^\*\s+", "- ", s)
        out.append(s)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def word_count(md):
    text = re.sub(r"\[Image\s*:[^\]]*\]|\[PAYWALL\]|\[Subscribe button\]", " ", md)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return len(re.findall(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9'’.,%$€£-]*", text))


# ---------------------------------------------------------------- checks
def check_text(rep, where, text, english=True):
    low = text.lower()
    if "—" in text or "–" in text:
        rep.warn(where, "long or medium dash found: replace with a comma, colon, brackets or a full stop")
    if re.search(r"(?m)^\s*\|.*\|\s*$", text):
        rep.warn(where, "markdown table found: turn it into a list plus an image")
    if re.search(r"[\U0001F300-\U0001FAFF☀-➿]", text):
        rep.warn(where, "emoji or decorative symbol found")
    if english:
        for b in BANNED_EN:
            if re.search(r"\b" + re.escape(b) + r"\b", low):
                rep.warn(where, f"banned phrase: '{b}'")
        for a in ADVICE_EN:
            if re.search(r"\b" + re.escape(a) + r"\b", low):
                rep.warn(where, f"compliance: '{a}' could read as investment advice")


def check_range(rep, where, value, rng, unit):
    lo, hi = rng
    if value < lo or value > hi:
        rep.warn(where, f"{value} {unit}, target {lo} to {hi}")


# ---------------------------------------------------------------- page
CSS = """
:root{--navy:#0b2545;--ink:#13315c;--blue:#1b6ca8;--sky:#a7c9e2;--ochre:#c8862f;--paper:#f6f4ef;
--card:#ffffff;--muted:#5b6b7f;--rule:#ddd8cd;--ok:#2e7d4f;--warn:#a15c00;--bad:#b3261e}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--paper:#0e1726;--card:#16223a;--ink:#dbe6f3;
--navy:#e8eef6;--muted:#93a3b8;--rule:#2a3a55}}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);
font:16px/1.55 Inter,-apple-system,"Segoe UI",Roboto,sans-serif}
header{background:#0b2545;color:#fff;padding:20px 16px}
header h1{margin:0;font-size:20px;letter-spacing:.04em}header p{margin:4px 0 0;color:#a7c9e2;font-size:14px}
nav{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--rule);
padding:8px 16px;display:flex;gap:8px;overflow-x:auto;white-space:nowrap}
nav a{color:var(--blue);text-decoration:none;font-size:14px;padding:4px 8px;border-radius:6px;border:1px solid var(--rule)}
main{max-width:820px;margin:0 auto;padding:16px}
section{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:16px;margin:0 0 20px}
section>h2{margin:0 0 4px;font-size:18px;color:var(--navy)}.hint{color:var(--muted);font-size:13px;margin:0 0 12px}
.piece{border-top:1px solid var(--rule);padding-top:12px;margin-top:12px}
.bar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.bar strong{font-size:14px}.meta{color:var(--muted);font-size:13px}
button{font:inherit;font-size:14px;font-weight:600;border:0;border-radius:8px;padding:8px 14px;
background:#1b6ca8;color:#fff;cursor:pointer}button.done{background:#2e7d4f}
.rich{border:1px dashed var(--rule);border-radius:8px;padding:4px 14px;max-height:420px;overflow:auto;background:var(--card)}
.rich h2{font-size:20px;margin:18px 0 6px}.rich h3{font-size:17px}.rich a{color:var(--blue)}
.plain{white-space:pre-wrap;border:1px dashed var(--rule);border-radius:8px;padding:12px 14px;background:var(--card);
max-height:420px;overflow:auto;font-size:15px}
.marker{display:flex;gap:10px;align-items:center;background:#fff4e0;color:#7a4a00;border-radius:8px;padding:8px;
margin:10px 0;font-size:13px}.marker img{width:96px;border-radius:4px}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.gallery figure{margin:0}.gallery img{width:100%;border-radius:6px;border:1px solid var(--rule)}
.gallery figcaption{font-size:12px;color:var(--muted);word-break:break-all}
.gallery a,.dl{color:var(--blue);font-size:13px}
.checks li{font-size:14px}.ok{color:var(--ok)}.w{color:var(--warn)}.e{color:var(--bad)}
.paywall{background:#0b2545;color:#fff;text-align:center;border-radius:8px;padding:10px;font-size:14px;margin:12px 0}
@media (max-width:600px){main{padding:10px}section{padding:12px}}
"""

JS = """
function nodeForCopy(el){var c=el.cloneNode(true);c.querySelectorAll('[data-nocopy]').forEach(function(n){
 var vid=n.querySelector('b');var p=document.createElement('p');p.textContent=vid?'[Image : '+vid.textContent+']':'';
 if(vid){n.replaceWith(p)}else{n.remove()}});return c}
function flash(btn){var t=btn.textContent;btn.textContent='Copied';btn.classList.add('done');
 setTimeout(function(){btn.textContent=t;btn.classList.remove('done')},1600)}
function copyRich(id,btn){var src=document.getElementById(id);var c=nodeForCopy(src);
 var h=document.createElement('div');h.style.position='fixed';h.style.left='-9999px';h.appendChild(c);
 document.body.appendChild(h);var r=document.createRange();r.selectNodeContents(c);var s=window.getSelection();
 s.removeAllRanges();s.addRange(r);var ok=false;try{ok=document.execCommand('copy')}catch(e){}
 s.removeAllRanges();h.remove();
 if(!ok&&navigator.clipboard&&window.ClipboardItem){var blob=new Blob([c.innerHTML],{type:'text/html'});
  navigator.clipboard.write([new ClipboardItem({'text/html':blob,'text/plain':new Blob([c.innerText],{type:'text/plain'})})]);}
 flash(btn)}
function copyPlain(id,btn){var t=document.getElementById(id).innerText;
 function fb(){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();
  try{document.execCommand('copy')}catch(e){}a.remove()}
 if(navigator.clipboard){navigator.clipboard.writeText(t).catch(fb)}else{fb()}flash(btn)}
"""


class Page:
    def __init__(self):
        self.n = 0
        self.parts, self.nav = [], []

    def uid(self):
        self.n += 1
        return f"b{self.n}"

    def rich(self, label, html_body, meta=""):
        i = self.uid()
        return (f'<div class="piece"><div class="bar"><strong>{html.escape(label)}</strong>'
                f'<button onclick="copyRich(\'{i}\',this)">Copy</button><span class="meta">{html.escape(meta)}</span>'
                f'</div><div class="rich" id="{i}">{html_body}</div></div>')

    def plain(self, label, text, meta=""):
        i = self.uid()
        return (f'<div class="piece"><div class="bar"><strong>{html.escape(label)}</strong>'
                f'<button onclick="copyPlain(\'{i}\',this)">Copy</button><span class="meta">{html.escape(meta)}</span>'
                f'</div><div class="plain" id="{i}">{html.escape(text)}</div></div>')

    def section(self, anchor, title, hint, body):
        self.nav.append(f'<a href="#{anchor}">{html.escape(title)}</a>')
        self.parts.append(f'<section id="{anchor}"><h2>{html.escape(title)}</h2>'
                          f'<p class="hint">{html.escape(hint)}</p>{body}</section>')


def data_uri(path, mime):
    with open(path, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode()


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edition_dir")
    ap.add_argument("--skip-visuals", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()

    d = os.path.abspath(a.edition_dir)
    name = os.path.basename(d.rstrip("/"))
    m = re.match(r"^(daily|flagship|labnotes|deepwater|kit|item)_(\d{4}-\d{2}-\d{2})(?:_(\d{4}-\d{2}-\d{2}))?(?:_([a-z-]+))?$", name)
    if not m:
        sys.exit(f"Folder name must be <format>_<YYYY-MM-DD> (kit: kit_<start>_<end>, item: item_<date>_<type>), got {name}")
    fmt, date, date_end, item_type = m.group(1), m.group(2), m.group(3), m.group(4)
    rep = Report()
    p = lambda f: os.path.join(d, f)  # noqa: E731
    center = {"format": fmt, "date": date, "date_end": date_end, "pieces": [], "images": [], "carousel_pdf_file": None}
    if item_type:
        center["item"] = item_type

    def add(group, label, kind, text="", meta="", day="", time="", image=""):
        piece = {"group": group, "label": label, "kind": kind, "meta": meta}
        if image:
            piece["image"] = image
        if kind == "rich":
            piece["md"] = text
        elif kind == "plain":
            piece["text"] = text
        if day:
            piece["day"] = day
        if time:
            piece["time"] = time
        center["pieces"].append(piece)

    # 1. visuals
    images, vis_dir, carousel_pdf, vis_report = {}, p("visuals"), None, {}
    if os.path.exists(p("visuals.json")) and not a.skip_visuals:
        r = subprocess.run([sys.executable, os.path.join(HERE, "bcwb_visuals.py"), p("visuals.json"), "--out",
                            vis_dir], capture_output=True, text=True)
        if r.returncode not in (0, 2):
            rep.error("visuals", "bcwb_visuals.py failed: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    elif not os.path.exists(p("visuals.json")):
        rep.warn("visuals", "no visuals.json in the edition folder")
    vroot = next(iter(glob.glob(os.path.join(vis_dir, f"*_{date}"))), None)
    if vroot:
        with open(os.path.join(vroot, "report.json"), encoding="utf-8") as fh:
            vis_report = json.load(fh)
        for w in vis_report.get("warnings", []):
            rep.warn("visuals " + w["where"], w["message"])
        for e in vis_report.get("errors", []):
            rep.error("visuals " + e["where"], e["message"])
        alts = {}
        try:
            with open(p("visuals.json"), encoding="utf-8") as fh:
                for v in json.load(fh).get("visuals", []):
                    alt = v.get("alt", "")
                    alts[v.get("id")] = alt.get("en", "") if isinstance(alt, dict) else alt
        except (OSError, ValueError):
            pass
        vfmt = os.path.basename(vroot).rsplit("_", 1)[0]
        for png in sorted(glob.glob(os.path.join(vroot, f"{vfmt}_*.png"))):
            vid = os.path.basename(png)[len(vfmt) + 1:-4]
            images[vid] = data_uri(png, "image/png")
            center["images"].append({"vid": vid, "file": os.path.relpath(png, d), "alt": alts.get(vid, "")})
        pdfs = glob.glob(os.path.join(vroot, "*_carousel_*.pdf"))
        carousel_pdf = pdfs[0] if pdfs else None
        if carousel_pdf:
            center["carousel_pdf_file"] = os.path.relpath(carousel_pdf, d)

    page = Page()
    stats = []

    # 2. Substack
    if os.path.exists(p("substack.md")):
        meta, body = front_matter(read(p("substack.md")))
        check_text(rep, "substack.md", body)
        wc = word_count(body)
        if fmt in TARGET_WORDS:
            check_range(rep, "substack.md", wc, TARGET_WORDS[fmt], "words")
        stats.append(f"Substack: {wc} words, about {max(1, round(wc / 240))} min read")
        for need in ("title", "subtitle"):
            if not meta.get(need):
                rep.error("substack.md", f"missing {need} in front matter")
        markers = set(re.findall(r"\[Image\s*:\s*([^\]]+)\]", body))
        for mk in sorted(markers):
            if images and mk.strip() not in images:
                rep.warn("substack.md", f"[Image : {mk.strip()}] has no matching visual")
        parts = re.split(r"(?m)^\s*\[PAYWALL\]\s*$", body)
        if fmt in ("flagship", "labnotes") and len(parts) < 2:
            rep.error("substack.md", "no [PAYWALL] line: the paid part cannot be separated")
        if len(parts) > 2:
            rep.error("substack.md", "more than one [PAYWALL] line")
        free_md = parts[0]
        if len(parts) >= 2 and "general information only" not in free_md.lower()[-600:]:
            rep.warn("substack.md", "short disclaimer missing just above [PAYWALL]")
        if "holdings disclosure" not in body.lower():
            rep.warn("substack.md", "Holdings disclosure line missing from the footer")
        body_html = page.plain("Title", meta.get("title", ""))
        body_html += page.plain("Subtitle (email preview)", meta.get("subtitle", ""))
        center["title"] = meta.get("title", "")
        add("Substack", "Titre", "plain", meta.get("title", ""))
        add("Substack", "Sous-titre (aperçu e-mail)", "plain", meta.get("subtitle", ""))
        if len(parts) >= 2:
            add("Substack", "Partie 1, gratuite", "rich", parts[0].strip(), f"{word_count(parts[0])} mots")
            add("Substack", "", "paywall")
            add("Substack", "Partie 2, payante", "rich", parts[1].strip(), f"{word_count(parts[1])} mots")
        else:
            add("Substack", "Corps", "rich", body, f"{wc} mots")
        if len(parts) >= 2:
            body_html += page.rich("Part 1, free", md_to_html(parts[0], images), f"{word_count(parts[0])} words")
            body_html += ('<div class="paywall">In the Substack editor: insert the paywall here '
                          'with Substack\'s paywall option, then paste part 2 below it.</div>')
            body_html += page.rich("Part 2, paid", md_to_html(parts[1], images), f"{word_count(parts[1])} words")
        else:
            body_html += page.rich("Body", md_to_html(body, images), f"{wc} words")
        page.section("substack", "Substack", "Paste the title and subtitle into their fields, then the body. "
                     "Orange boxes mark where each image goes: delete the marker line and insert the image.",
                     body_html)
    elif fmt not in ("kit", "item"):
        rep.error("substack.md", "missing")

    if os.path.exists(p("substack_teaser.md")):
        meta, body = front_matter(read(p("substack_teaser.md")))
        check_text(rep, "substack_teaser.md", body)
        add("Substack, résumé gratuit", "Titre", "plain", meta.get("title", ""))
        add("Substack, résumé gratuit", "Corps", "rich", body, f"{word_count(body)} mots")
        page.section("teaser", "Substack, free summary", "Publish as a free post linking to the paid report.",
                     page.plain("Title", meta.get("title", "")) + page.rich("Body", md_to_html(body, images),
                                                                            f"{word_count(body)} words"))

    # 3. LinkedIn
    li = ""
    if os.path.exists(p("linkedin_newsletter.md")):
        meta, body = front_matter(read(p("linkedin_newsletter.md")))
        check_text(rep, "linkedin_newsletter.md", body)
        wc = word_count(body)
        check_range(rep, "linkedin_newsletter.md", wc, LINKEDIN_NEWSLETTER_WORDS, "words")
        li += page.plain("Newsletter title", meta.get("title", ""))
        li += page.rich("Newsletter body (The Week in Water)", md_to_html(body, images), f"{wc} words")
        add("LinkedIn", "Titre de la newsletter", "plain", meta.get("title", ""), "", "samedi", "9:00 Paris")
        add("LinkedIn", "Newsletter The Week in Water", "rich", body, f"{wc} mots", "samedi", "9:00 Paris")

    def day_key(f):
        meta_ = front_matter(read(f))[0]
        day = (meta_.get("day", "") + " " + os.path.basename(f)).lower()
        for i, names in enumerate((("monday", "lundi"), ("tuesday", "mardi"), ("wednesday", "mercredi", "carousel"),
                                   ("thursday", "jeudi"), ("friday", "vendredi"), ("saturday", "samedi"),
                                   ("sunday", "dimanche"))):
            if any(n in day for n in names):
                return (i, f)
        return (9, f)
    for f in sorted(glob.glob(p("linkedin_post_*.md")), key=day_key):
        meta, body = front_matter(read(f))
        base = os.path.basename(f)
        check_text(rep, base, body)
        txt = md_to_plain(body)
        if re.search(r"https?://", txt):
            rep.warn(base, "link in the post body: move it to the first comment")
        is_carousel = "carousel" in base
        is_actu = "actu" in base
        check_range(rep, base, len(txt), CAROUSEL_POST_CHARS if is_carousel else LINKEDIN_POST_CHARS, "characters")
        img = meta.get("image", "").strip()
        if img and images and img not in images:
            rep.warn(base, f"image {img} not found among the visuals")
        if not img and not is_carousel:
            rep.warn(base, "no image: add 'image: NN-name' in the front matter (one visual per post)")
        when = " · ".join(x for x in (meta.get("day", ""), meta.get("time", "")) if x)
        label = "Post actu (en plus)" if is_actu else "Post" + (" avec le carrousel PDF" if is_carousel else "")
        li += page.plain(label, txt, f"{len(txt)} characters" + (f" · publish {when}" if when else ""))
        if img and img in images:
            li += (f'<div class="piece"><img src="{images[img]}" alt="" style="max-width:320px;border-radius:6px"> '
                   f'<a class="dl" download="{html.escape(img)}.png" href="{images[img]}">download this visual</a></div>')
        add("LinkedIn", label, "plain", txt, f"{len(txt)} caractères", meta.get("day", ""), meta.get("time", ""), img)
        if meta.get("comment"):
            li += page.plain("First comment", md_to_plain(meta["comment"]))
            add("LinkedIn", "Premier commentaire", "plain", md_to_plain(meta["comment"]), "à coller juste après")
    if carousel_pdf:
        li += (f'<div class="piece"><a class="dl" download="{os.path.basename(carousel_pdf)}" '
               f'href="{data_uri(carousel_pdf, "application/pdf")}">Download the carousel PDF</a>'
               f'<span class="meta"> · on LinkedIn: Start a post, Add a document, give it a title</span></div>')
    if li:
        page.section("linkedin", "LinkedIn", "Posts are plain text: paste as is. No link in the body, the link goes "
                     "in the first comment.", li)

    # 4. Notes
    if os.path.exists(p("notes.md")):
        notes = [n.strip() for n in re.split(r"(?m)^\s*\+\+\+\s*$", read(p("notes.md"))) if n.strip()]
        body = ""
        for i, n in enumerate(notes, 1):
            t = md_to_plain(n)
            check_text(rep, f"notes.md #{i}", t)
            check_range(rep, f"notes.md #{i}", len(t), NOTE_CHARS, "characters")
            body += page.plain(f"Note {i}", t, f"{len(t)} characters")
            add("Substack Notes", f"Note {i}", "plain", t, f"{len(t)} caractères")
        page.section("notes", "Substack Notes", "One note per day, plain text.", body)

    # 5. Visuals gallery
    if images or carousel_pdf:
        g = '<div class="gallery">'
        for vid, uri in images.items():
            g += (f'<figure><img src="{uri}" alt="{html.escape(vid)}"><figcaption>{html.escape(vid)} · '
                  f'<a download="{fmt}_{html.escape(vid)}.png" href="{uri}">download</a></figcaption></figure>')
        g += "</div>"
        page.section("visuals", "Visuals", "Tap download, or long-press an image on a phone.", g)

    # 6. Brief and delivery note (French)
    for fname, anchor, title in (("brief_fr.md", "brief", "Brief personnel"),
                                 ("livraison_fr.md", "livraison", "Note de livraison")):
        if os.path.exists(p(fname)):
            _, body = front_matter(read(p(fname)))
            page.section(anchor, title, "Pour toi seul, non publié.", page.rich(title, md_to_html(body)))
            add("Pour toi (non publié)", title, "rich", body)
        else:
            rep.warn(fname, "missing")

    # 7. Checks
    items = [f'<li class="ok">{html.escape(s)}</li>' for s in stats]
    items += [f'<li class="e">Error · {html.escape(e["where"])}: {html.escape(e["message"])}</li>' for e in rep.errors]
    items += [f'<li class="w">Check · {html.escape(w["where"])}: {html.escape(w["message"])}</li>'
              for w in rep.warnings]
    if not rep.errors and not rep.warnings:
        items.append('<li class="ok">All automatic checks passed. Still read it before publishing.</li>')
    page.section("checks", "Checks", "Automatic checks only: facts, figures and compliance still need your read.",
                 f'<ul class="checks">{"".join(items)}</ul>')
    # put checks first in the nav and the page
    page.parts.insert(0, page.parts.pop())
    page.nav.insert(0, page.nav.pop())

    labels = {"daily": "The Daily", "flagship": "The Flagship", "labnotes": "Lab Notes",
              "deepwater": "Deep Water Report", "kit": "Kit de posts", "item": "Élément seul"}
    dlabel = dt.date.fromisoformat(date).strftime("%d/%m/%Y")
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>BCWB pack</title><style>{CSS}</style></head><body>'
           f'<header><h1>BLUE CONTRARIAN WATER BRIEF</h1><p>{labels[fmt]} · {dlabel} · ready to paste</p></header>'
           f'<nav>{"".join(page.nav)}</nav><main>{"".join(page.parts)}</main><script>{JS}</script></body></html>')
    out_html = p("pack.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(doc)

    with open(p("pack_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"version": VERSION, "format": fmt, "date": date, "stats": stats, "warnings": rep.warnings,
                   "errors": rep.errors}, fh, ensure_ascii=False, indent=2)

    # Data for the BCWB control centre (written by Claude to its database, see RUN.md section 4).
    center.update({"stats": stats, "warnings": rep.warnings, "errors": rep.errors, "pack_version": VERSION})
    with open(p("center.json"), "w", encoding="utf-8") as fh:
        json.dump(center, fh, ensure_ascii=False, indent=2)

    zpath = p(f"{name}_pack.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(d):
            for f in files:
                full = os.path.join(root, f)
                if full != zpath and not f.endswith("_visuals.zip"):
                    z.write(full, os.path.relpath(full, d))

    for w in rep.warnings:
        print(f"WARNING [{w['where']}] {w['message']}", file=sys.stderr)
    for e in rep.errors:
        print(f"ERROR   [{e['where']}] {e['message']}", file=sys.stderr)
    print(out_html)
    print(zpath)
    print(f"{len(rep.warnings)} warnings · {len(rep.errors)} errors")
    if rep.errors:
        sys.exit(1)
    if a.strict and rep.warnings:
        sys.exit(2)


if __name__ == "__main__":
    main()
