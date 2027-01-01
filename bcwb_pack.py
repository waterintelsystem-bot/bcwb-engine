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
  Course and delivery note (French, for Lionel only)

It also renders the visuals (bcwb_visuals.py), checks the house rules and lengths, and zips everything.

Usage:
    python3 bcwb_pack.py out/<format>_<date> [--skip-visuals] [--strict]

Edition folder (written by Claude, see PROMPT.md section 16):
    substack.md                front matter: title, subtitle; body with [PAYWALL] and [Image : NN-name] lines
    substack_teaser.md         optional free summary (Deep Water Report)
    linkedin_newsletter.md     optional, front matter: title
    linkedin_post_<name>.md    one file per post; front matter: day, time, comment (first comment)
    notes.md                   Substack Notes, separated by a line containing only +++
    cours_fr.md (Lionel's course, PROMPT.md section 13), livraison_fr.md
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

VERSION = "7.8"
HERE = os.path.dirname(os.path.abspath(__file__))

TARGET_WORDS = {  # Substack body, whole piece
    "daily": (1800, 2000),
    "flagship": (5000, 6000),
    "labnotes": (1800, 2500),
    "deepwater": (5000, 8000),
    "companyfile": (6000, 8000),
}
FREE_WORDS = {"companyfile": (500, 800)}  # free preview above [PAYWALL]
FACTS_MIN = 30  # rows in the annex Facts register of a Water Company File
VALUATION_EN = ["looks cheap", "is cheap", "too cheap", "expensive stock", "at a discount", "upside potential",
                "fair value of", "target price", "rerating", "re-rating", "mispriced", "bargain",
                "discount to nav", "premium to nav", "nav discount", "gap to nav", "gap narrows", "close or widen"]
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


def _table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in r)]
    if not cells:
        return ""
    head, body = cells[0], cells[1:]
    h = "".join(f"<th>{inline(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
    return f'<table class="tbl"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def md_to_html(md, images=None):
    """House markdown subset: headings, one-level lists, bold, italic, links, one block per line.
    [Image : id] lines become a visible marker (with a thumbnail when the image exists).
    Course extras (cours_fr.md): tables, "> " callouts, ```corrige blocks (hidden answer)."""
    images = images or {}
    blocks, lst, lst_tag = [], [], None

    def flush():
        nonlocal lst, lst_tag
        if lst:
            blocks.append(f"<{lst_tag}>" + "".join(f"<li>{x}</li>" for x in lst) + f"</{lst_tag}>")
        lst, lst_tag = [], None

    lines = md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if line.startswith("```"):
            flush()
            kind = line[3:].strip().lower()
            inner = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                inner.append(lines[i])
                i += 1
            i += 1
            if kind == "corrige":
                blocks.append('<details class="corrige"><summary>Voir le corrigé</summary>'
                              + md_to_html("\n".join(inner), images) + "</details>")
            elif kind != "quiz":
                blocks.append("<pre>" + html.escape("\n".join(inner)) + "</pre>")
            continue
        if line.startswith("|"):
            flush()
            rows = [line]
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            blocks.append(_table(rows))
            continue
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
        if line.startswith(">"):
            blocks.append(f'<blockquote>{inline(line.lstrip("> ").strip())}</blockquote>')
            continue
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


# ---------------------------------------------------------------- course (cours_fr.md)
COURSE_WORDS = {"daily": (4500, 6500), "flagship": (4500, 6500), "labnotes": (4500, 6500), "companyfile": (4500, 6500),
                "deepwater": (4500, 6500), "item": (400, 1200), "cours": (3000, 5500), "kit": (600, 6000)}
QUIZ_MIN = {"daily": 5, "flagship": 8, "labnotes": 5, "companyfile": 5, "deepwater": 5, "item": 3, "cours": 5, "kit": 2}
FUND_RE = re.compile(r"^[RFLME]\d{2}$")


def parse_quiz(block):
    """```quiz block -> list of {q, choices, answer, why}; problems -> list of messages."""
    out, problems = [], []
    for chunk in re.split(r"\n\s*\n", block.strip()):
        q, choices, answer, why = "", [], None, ""
        for raw in chunk.split("\n"):
            ln = raw.strip()
            if ln.startswith("Q:"):
                q = ln[2:].strip()
            elif ln.startswith("E:"):
                why = ln[2:].strip()
            elif ln.startswith("+ ") or ln == "+":
                answer = len(choices)
                choices.append(ln[1:].strip())
            elif ln.startswith("- "):
                choices.append(ln[1:].strip())
            elif ln and why:
                why += " " + ln
            elif ln and q and not choices:
                q += " " + ln
        if not q and not choices:
            continue
        n = len(out) + 1
        if not q:
            problems.append(f"quiz question {n}: no 'Q:' line")
        if len(choices) < 2:
            problems.append(f"quiz question {n}: fewer than two choices")
        if answer is None:
            problems.append(f"quiz question {n}: no right answer marked with '+'")
        if sum(1 for raw in chunk.split("\n") if raw.strip().startswith("+")) > 1:
            problems.append(f"quiz question {n}: more than one '+' answer")
        if not why:
            problems.append(f"quiz question {n}: no 'E:' explanation")
        out.append({"q": q, "choices": choices, "answer": answer if answer is not None else 0, "why": why})
    return out, problems


def parse_course(text):
    """cours_fr.md -> (meta dict, body markdown without quiz blocks, quiz list, problems)."""
    meta, body = front_matter(text)
    quiz, problems = [], []
    for m in re.finditer(r"(?ms)^```quiz\s*\n(.*?)^```\s*$", body):
        qs, pr = parse_quiz(m.group(1))
        quiz += qs
        problems += pr
    body = re.sub(r"(?ms)^```quiz\s*\n.*?^```\s*$", "", body).strip()
    body = re.sub(r"(?m)^#{1,3}\s*Quiz\s*$\n?(?=\s*(?:#|\Z))", "", body).strip()
    concepts = []
    for part in re.split(r"\s*;\s*", meta.get("concepts", "")):
        if not part.strip():
            continue
        cid, _, label = part.partition(":")
        cid = re.sub(r"[^a-z0-9-]+", "-", cid.strip().lower()).strip("-")
        if cid:
            concepts.append({"id": cid, "label": (label.strip() or cid)})
    fund = meta.get("fondamental", "").strip().upper()
    if fund and not FUND_RE.match(fund):
        problems.append(f"fondamental '{fund}' is not an ID like R05")
        fund = ""
    try:
        duree = int(re.sub(r"[^0-9]", "", meta.get("duree", "")) or 0)
    except ValueError:
        duree = 0
    info = {"titre": meta.get("titre", "").strip(), "duree": duree, "fondamental": fund, "concepts": concepts}
    return info, body, quiz, problems


def course_md_for_page(md, images):
    """Drop [Image : id] lines whose visual is not in this folder (a catch-up course shows the source pack's
    visuals in the control centre; pack.html has no copy of them)."""
    keep = []
    for ln in md.split("\n"):
        m = IMG_RE.match(ln.strip())
        if m and m.group(1).strip() not in (images or {}):
            continue
        keep.append(ln)
    return "\n".join(keep)


def programme_titles():
    """Fundamental ID -> title, read from PROGRAMME.md next to this script."""
    out = {}
    try:
        with open(os.path.join(HERE, "PROGRAMME.md"), encoding="utf-8") as fh:
            for ln in fh:
                m = re.match(r"^- ([RFLME]\d{2}) · (.+)$", ln.strip())
                if m:
                    out[m.group(1)] = m.group(2).strip()
    except OSError:
        pass
    return out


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
    low = re.sub(r"https?://\S+", " ", text.lower())  # URLs are not prose: no banned-phrase hits on links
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
.course h2{font-size:19px;margin:22px 0 6px}.course h3{font-size:16px;margin:16px 0 4px}.course a{color:var(--blue)}
.course blockquote{margin:12px 0;padding:10px 14px;border-left:4px solid var(--ochre);background:rgba(200,134,47,.08);
border-radius:0 8px 8px 0}
.tbl{border-collapse:collapse;width:100%;font-size:14px;margin:10px 0;display:block;overflow-x:auto}
.tbl th,.tbl td{border:1px solid var(--rule);padding:6px 8px;text-align:left;vertical-align:top}
details.corrige,.quiz details{border:1px solid var(--rule);border-radius:8px;padding:8px 12px;margin:10px 0}
details summary{cursor:pointer;color:var(--blue);font-weight:600;font-size:14px}
.quiz li.ok{color:var(--ok);font-weight:600}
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
FR_DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def sydney_to_paris(date_str, plus_days, hm):
    """Paris weekday (French) and 'HH:MM Paris' for hm Sydney time on date_str + plus_days (Sydney date)."""
    try:
        from zoneinfo import ZoneInfo
        y, mo, dd = (int(x) for x in date_str.split("-"))
        h, mi = (int(x) for x in hm.split(":"))
        syd = dt.datetime(y, mo, dd, h, mi, tzinfo=ZoneInfo("Australia/Sydney")) + dt.timedelta(days=plus_days)
        par = syd.astimezone(ZoneInfo("Europe/Paris"))
        return FR_DAYS[par.weekday()], par.strftime("%H:%M") + " Paris"
    except Exception:
        return "", ""


def check_company_file(rep, parts):
    """Water Company File: free preview length, disclosure block, labels, no valuation judgement (PROMPT 8 bis)."""
    free = parts[0]
    paid = parts[1] if len(parts) > 1 else ""
    check_range(rep, "substack.md (free preview)", word_count(free), FREE_WORDS["companyfile"], "words")
    low = paid.lower()
    for need, label in (("independence:", "Independence"), ("received no payment", "no-payment statement"),
                        ("engagement:", "Engagement"), ("general information:", "General information"),
                        ("method:", "Method")):
        if need not in low:
            rep.error("substack.md", f"disclosure block incomplete: '{label}' missing from the paid part")
    if not any(x in low for x in ("did not respond by", "replied in writing", "did not contact the company")):
        rep.error("substack.md", "Company engagement: none of the three engagement sentences found")
    n_rep = len(re.findall(r"\(reported\b", low))
    if n_rep < 10:
        rep.warn("substack.md", f"only {n_rep} '(reported, ...)' labels in the paid part: label every figure")
    for h in ("why this company, why now", "the file in brief", "the market", "valuation context",
              "opportunities and risks", "what it means for australia and the us", "company engagement"):
        if h not in (free + paid).lower():
            rep.warn("substack.md", f"section '{h}' not found (PROMPT.md 8 bis)")
    for v in VALUATION_EN:
        if v in low:
            rep.warn("substack.md", f"compliance: '{v}' reads as a valuation judgement")


def build_annex(rep, src, dst):
    """annex.json -> Excel workbook; returns the path, or None."""
    if not os.path.exists(src):
        rep.error("annex.json", "missing: a Water Company File ships a data annex")
        return None
    try:
        with open(src, encoding="utf-8") as fh:
            spec = json.load(fh)
    except ValueError as e:
        rep.error("annex.json", f"invalid JSON: {e}")
        return None
    tabs = spec.get("tabs") or []
    names = [str(t.get("name", "")) for t in tabs]
    if "Facts register" not in names:
        rep.error("annex.json", "no 'Facts register' tab")
    else:
        rows = tabs[names.index("Facts register")].get("rows") or []
        head = [str(c).strip().lower() for c in (rows[0] if rows else [])]
        if head[:7] != ["claim", "value", "unit", "label", "source", "url", "as at"]:
            rep.warn("annex.json", "Facts register header should be Claim, Value, Unit, Label, Source, URL, As at")
        if len(rows) - 1 < FACTS_MIN:
            rep.warn("annex.json", f"Facts register has {max(0, len(rows) - 1)} rows, expected at least {FACTS_MIN}")
        bad = [r for r in rows[1:] if len(r) > 3 and str(r[3]).strip().lower() not in ("reported", "bcwb estimate", "inferred")]
        if bad:
            rep.warn("annex.json", f"{len(bad)} Facts register rows without a Reported / BCWB estimate / Inferred label")
    if "README" not in names:
        rep.warn("annex.json", "no 'README' tab")
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        rep.warn("annex.json", "openpyxl not installed (pip install -r requirements.txt): annex not built")
        return None
    wb = Workbook()
    wb.remove(wb.active)
    for t in tabs:
        ws = wb.create_sheet(str(t.get("name", "Sheet"))[:31])
        for r in t.get("rows") or []:
            ws.append([("'" + c if isinstance(c, str) and c[:1] in "=+-@" else c) for c in r])
        if ws.max_row > 1 and t.get("name") != "README":
            for c in ws[1]:
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = PatternFill("solid", fgColor="0B2545")
            ws.freeze_panes = "A2"
        for col in ws.columns:
            width = max((len(str(c.value)) for c in col if c.value is not None), default=8)
            ws.column_dimensions[col[0].column_letter].width = min(60, max(10, width + 2))
    wb.properties.title = spec.get("title", "BCWB data annex")
    wb.properties.creator = "Blue Contrarian Water Brief"
    wb.save(dst)
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edition_dir")
    ap.add_argument("--skip-visuals", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()

    d = os.path.abspath(a.edition_dir)
    name = os.path.basename(d.rstrip("/"))
    m = re.match(r"^(daily|flagship|labnotes|deepwater|companyfile|questions|kit|item|cours)_(\d{4}-\d{2}-\d{2})(?:_(\d{4}-\d{2}-\d{2}))?(?:_([a-z-]+))?$", name)
    if not m:
        sys.exit(f"Folder name must be <format>_<YYYY-MM-DD> (kit: kit_<start>_<end>, item: item_<date>_<type>, "
                 f"cours: cours_<date>_<id>), got {name}")
    fmt, date, date_end, item_type = m.group(1), m.group(2), m.group(3), m.group(4)
    rep = Report()
    p = lambda f: os.path.join(d, f)  # noqa: E731
    center = {"format": fmt, "date": date, "date_end": date_end, "pieces": [], "images": [], "carousel_pdf_file": None}
    if item_type:
        center["item"] = item_type

    def add(group, label, kind, text="", meta="", day="", time="", image="", src=""):
        piece = {"group": group, "label": label, "kind": kind, "meta": meta}
        if src:
            piece["file"] = src  # source file name: lets the control centre place the piece in its calendar slot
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
    elif not os.path.exists(p("visuals.json")) and fmt not in ("cours", "questions"):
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
        if fmt in ("flagship", "labnotes", "companyfile") and len(parts) < 2:
            rep.error("substack.md", "no [PAYWALL] line: the paid part cannot be separated")
        if len(parts) > 2:
            rep.error("substack.md", "more than one [PAYWALL] line")
        free_md = parts[0]
        if len(parts) >= 2 and "general information only" not in free_md.lower()[-600:]:
            rep.warn("substack.md", "short disclaimer missing just above [PAYWALL]")
        if "holdings disclosure" not in body.lower():
            rep.warn("substack.md", "Holdings disclosure line missing from the footer")
        if fmt == "companyfile":
            check_company_file(rep, parts)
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
    elif fmt not in ("kit", "item", "cours", "questions"):
        rep.error("substack.md", "missing")

    # 2 bis. Water Company File: data annex (Excel) and the fact-checker's log
    if fmt == "companyfile":
        annex = build_annex(rep, p("annex.json"), p(f"{name}_annex.xlsx"))
        if annex:
            center["annex_file"] = os.path.basename(annex)
            page.section("annex", "Data annex (paid)", "Attach this Excel file to the paid part of the post "
                         "(Substack file attachment).", f'<div class="piece"><a class="dl" download="{os.path.basename(annex)}" '
                         f'href="{data_uri(annex, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}">'
                         f'Download the data annex (.xlsx)</a></div>')
        if os.path.exists(p("verification_fr.md")):
            vtxt = read(p("verification_fr.md"))
            reds = [ln.strip() for ln in vtxt.splitlines()
                    if re.match(r"^\s*[-*]?\s*ROUGE\b(?!\s+(corrig|retir))", ln, re.I)]
            if reds:
                rep.error("verification_fr.md", f"{len(reds)} ROUGE line(s) not fixed: fix or remove the claim, then mark it 'ROUGE corrigé' or 'ROUGE retiré'")
            counts = {k: len(re.findall(r"(?m)^\s*[-*]?\s*" + k + r"\b", vtxt)) for k in ("VERT", "ORANGE", "ROUGE")}
            stats.append(f"Vérification : {counts['VERT']} vert, {counts['ORANGE']} orange, {counts['ROUGE']} rouge (corrigés ou retirés)")
            _, vbody = front_matter(vtxt)
            page.section("verification", "Vérification", "Journal du vérificateur indépendant et du contrôle conformité. Pour toi seul.",
                         page.rich("Vérification", md_to_html(vbody)))
            add("Pour toi (non publié)", "Vérification", "rich", vbody)
        else:
            rep.error("verification_fr.md", "missing: a Water Company File needs the independent fact-check log")

    # 2 ter. Questions pack: the e-mail Lionel sends to the company
    if fmt == "questions":
        if os.path.exists(p("questions_en.md")):
            meta, body = front_matter(read(p("questions_en.md")))
            for need in ("to", "subject", "deadline"):
                if not meta.get(need):
                    rep.error("questions_en.md", f"missing {need} in front matter")
            nq = len(re.findall(r"(?m)^\s*\d+[.)]\s+\S", body))
            stats.append(f"Questions : {nq} questions, réponse demandée avant le {meta.get('deadline', '?')}")
            head = "\n".join(f"{k}: {meta.get(k, '')}" for k in ("to", "subject", "deadline"))
            page.section("questions", "Questions à la société", "E-mail à envoyer par toi, depuis ta messagerie. Rien n'a été envoyé.",
                         page.plain("To · Subject · Deadline", head) + page.plain("Subject", meta.get("subject", ""))
                         + page.plain("Body", md_to_plain(body)))
            add("Pour toi (non publié)", "Questions à envoyer", "plain", head + "\n\n" + md_to_plain(body))
        else:
            rep.error("questions_en.md", "missing")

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
        nd, nt = meta.get("day", ""), meta.get("time", "")
        if not (nd and nt):
            nd, nt = sydney_to_paris(date, 2, "08:30")  # V7.7: Sunday 8:30 Sydney, Saturday evening in Paris
        add("LinkedIn", "Titre de la newsletter", "plain", meta.get("title", ""), "", nd, nt, src="linkedin_newsletter.md")
        add("LinkedIn", "Newsletter The Week in Water", "rich", body, f"{wc} mots", nd, nt, src="linkedin_newsletter.md")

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
        add("LinkedIn", label, "plain", txt, f"{len(txt)} caractères", meta.get("day", ""), meta.get("time", ""), img, src=base)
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

    # 6. Course, brief (old packs) and delivery note (French)
    if os.path.exists(p("cours_fr.md")):
        info, cbody, quiz, problems = parse_course(read(p("cours_fr.md")))
        for pr in problems:
            rep.warn("cours_fr.md", pr)
        if not info["titre"]:
            rep.warn("cours_fr.md", "missing 'titre' in front matter")
        if not info["concepts"]:
            rep.warn("cours_fr.md", "no 'concepts' in front matter: the concept index will miss this course")
        titles = programme_titles()
        if info["fondamental"] and titles and info["fondamental"] not in titles:
            rep.warn("cours_fr.md", f"fondamental {info['fondamental']} is not in PROGRAMME.md")
        if fmt in ("daily", "flagship") and not info["fondamental"]:
            rep.warn("cours_fr.md", "no fondamental: a daily or flagship course teaches one (PROGRAMME.md)")
        cwc = word_count(cbody)
        # a catch-up course (cours_<date>_daily, ..._flagship) follows the targets of its edition
        cfmt = item_type if fmt == "cours" and item_type in COURSE_WORDS else fmt
        if cfmt in COURSE_WORDS:
            check_range(rep, "cours_fr.md", cwc, COURSE_WORDS[cfmt], "words")
        if len(quiz) < QUIZ_MIN.get(cfmt, 2):
            rep.warn("cours_fr.md", f"{len(quiz)} quiz questions, expected at least {QUIZ_MIN.get(cfmt, 2)}")
        minutes = info["duree"] or max(1, round(cwc / 220))
        stats.append(f"Cours : {cwc} mots, environ {minutes} min, {len(quiz)} questions de quiz")
        info.update({"md": cbody, "quiz": quiz, "mots": cwc, "duree": minutes,
                     "fondamental_titre": titles.get(info["fondamental"], "")})
        center["cours"] = info
        qhtml = ""
        for n, q in enumerate(quiz, 1):
            opts = "".join(("<li class=\"ok\">" if k == q["answer"] else "<li>") + inline(c) + "</li>"
                           for k, c in enumerate(q["choices"]))
            qhtml += (f'<div class="quiz"><p><b>{n}. {inline(q["q"])}</b></p><details><summary>Voir la réponse'
                      f'</summary><ol type="a">{opts}</ol><p>{inline(q["why"])}</p></details></div>')
        head = f"<p class=\"meta\">{minutes} min · {cwc} mots"
        if info["fondamental"]:
            head += f" · fondamental {html.escape(info['fondamental'])}"
            if info["fondamental_titre"]:
                head += f" : {html.escape(info['fondamental_titre'])}"
        head += "</p>"
        page.section("cours", "Cours : " + (info["titre"] or "ta leçon"),
                     "Pour toi seul, non publié. Aussi dans l'onglet Formation du centre, avec le quiz interactif.",
                     head + f'<div class="course">{md_to_html(course_md_for_page(cbody, images), images)}</div>'
                     + (f'<h3>Quiz</h3>{qhtml}' if qhtml else ""))
    elif os.path.exists(p("brief_fr.md")):
        _, body = front_matter(read(p("brief_fr.md")))
        page.section("brief", "Brief personnel", "Pour toi seul, non publié.",
                     page.rich("Brief personnel", md_to_html(body)))
        add("Pour toi (non publié)", "Brief personnel", "rich", body)
    elif fmt != "questions":
        rep.warn("cours_fr.md", "missing")
    if os.path.exists(p("livraison_fr.md")):
        _, body = front_matter(read(p("livraison_fr.md")))
        page.section("livraison", "Note de livraison", "Pour toi seul, non publié.",
                     page.rich("Note de livraison", md_to_html(body)))
        add("Pour toi (non publié)", "Note de livraison", "rich", body)
    else:
        rep.warn("livraison_fr.md", "missing")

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
              "deepwater": "Deep Water Report", "companyfile": "The Water Company File",
              "questions": "Questions à la société", "kit": "Kit de posts", "item": "Élément seul",
              "cours": "Cours"}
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
