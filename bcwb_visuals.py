#!/usr/bin/env python3
"""
BCWB visuals generator, V7 (Blue Contrarian Water Brief, English edition).

Builds every image of one edition from a JSON spec:
  cover, section cards, tables (dashboard, capital watch, coming up), line charts,
  and an "end" card for carousels.
Renders each visual in 16:9 (1600 x 900) for Substack and LinkedIn posts, and builds
the LinkedIn carousel (1080 x 1350 portrait pages, assembled into one PDF).

Usage:
    python3 bcwb_visuals.py edition.json [--out DIR] [--strict] [--no-zip]

Output (DIR/<format>_<date>/):
    <format>_<id>.png                 one 16:9 image per visual
    carousel/<format>_carousel_NN.png carousel pages, portrait
    <format>_carousel_<date>.pdf      the LinkedIn document post
    placements.md                     where each image goes, with alt text
    report.json                       files made, warnings and errors (for the pipeline)
    <format>_<date>_visuals.zip       everything above

Exit codes: 0 OK, 1 errors (something was not rendered), 2 warnings with --strict.

Specs written for V6 (bilingual {"fr": ..., "en": ...} fields) still work: the "en" value is used.

Requires: Python 3.9+, Pillow, matplotlib. Fonts: Inter if installed (or in ./fonts next to
this script, or in $BCWB_FONT_DIR), DejaVu Sans otherwise.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager, patches, ticker  # noqa: E402

VERSION = "7.0"

# ---------------------------------------------------------------- brand
NAVY = (11, 37, 69)
INK = (19, 49, 92)
BLUE = (27, 108, 168)
SKY = (167, 201, 226)
OCHRE = (200, 134, 47)
PAPER = (246, 244, 239)
WHITE = (255, 255, 255)
MUTED = (91, 107, 127)
RULE = (221, 216, 205)

LANDSCAPE = (1600, 900)  # Substack header, LinkedIn post image
PORTRAIT = (1080, 1350)  # LinkedIn carousel page (4:5)

BRAND = "BLUE CONTRARIAN WATER BRIEF"
BYLINE = "by Lionel"
FORMAT_LABELS = {
    "daily": "The Daily",
    "flagship": "The Flagship",
    "labnotes": "Lab Notes",
    "deepwater": "Deep Water Report",
    "companyfile": "The Water Company File",
    "linkedin": "The Week in Water",
    "kit": "Kit de posts",
    "item": "Element",
}
MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December"]
BANNED = ["delve", "landscape", "navigate", "tapestry", "unlock", "robust", "seamless", "game-changer",
          "game changer", "revolutionise", "revolutionize", "crucial", "pivotal", "it's worth noting",
          "blue gold", "hidden gem", "don't miss out"]
ADVICE_WORDS = ["buy", "sell", "accumulate", "undervalued", "overvalued", "cheap", "price target",
                "upside", "worth a look", "watchlist"]

# ---------------------------------------------------------------- report


class Report:
    def __init__(self):
        self.warnings, self.errors, self.files = [], [], []

    def warn(self, where, msg):
        self.warnings.append({"where": where, "message": msg})

    def error(self, where, msg):
        self.errors.append({"where": where, "message": msg})


# ---------------------------------------------------------------- fonts
_HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.environ.get("BCWB_FONT_DIR", ""), os.path.join(_HERE, "fonts"),
             "/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/inter",
             os.path.expanduser("~/Library/Fonts"), "/Library/Fonts", "C:/Windows/Fonts",
             "/usr/share/fonts/truetype/dejavu"]
FONT_FILES = {
    "regular": ["Inter-Regular.otf", "Inter-Regular.ttf", "DejaVuSans.ttf"],
    "medium": ["Inter-Medium.otf", "Inter-Medium.ttf", "DejaVuSans.ttf"],
    "semibold": ["Inter-SemiBold.otf", "Inter-SemiBold.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["InterDisplay-Bold.otf", "Inter-Bold.otf", "Inter-Bold.ttf", "DejaVuSans-Bold.ttf"],
}


def _find_font(weight):
    for name in FONT_FILES[weight]:
        for d in FONT_DIRS:
            if d and os.path.exists(os.path.join(d, name)):
                return os.path.join(d, name)
    return None


_font_cache = {}


def font(weight, size):
    key = (weight, size)
    if key not in _font_cache:
        path = _find_font(weight)
        _font_cache[key] = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    return _font_cache[key]


# ---------------------------------------------------------------- spec helpers
def en(value):
    """V7 specs are English only. A V6 bilingual field {"fr": .., "en": ..} gives its "en" value."""
    if isinstance(value, dict) and "en" in value and set(value) <= {"fr", "en"}:
        return value["en"]
    return value


def txt(spec, key, default=""):
    return en(en(spec.get("text", {})).get(key, default)) or default


# ---------------------------------------------------------------- text helpers
UNITS = r"(?:%|per cent|GL|ML|m³|m3|kWh|MW|GW|bn|m|years|days|acre-feet|acre-foot)\b"


def clean(text):
    """House rules for visuals: no em or en dashes, numbers glued to their units."""
    if text is None:
        return ""
    t = str(text)
    t = re.sub(r"(\d)\s*[\u2013\u2014]\s*(\d)", r"\1 to \2", t)  # 2025–2026 -> 2025 to 2026
    t = t.replace(" \u2014 ", ", ").replace("\u2014", ", ").replace(" \u2013 ", ", ").replace("\u2013", "-")
    t = re.sub(r"(\d) (?=" + UNITS + ")", "\\1\u00a0", t)
    t = re.sub(r"\b(A\$|US\$|NZ\$|€|£) (\d)", "\\1\u00a0\\2", t)
    return t


def wrap(draw, text, fnt, max_w):
    lines = []
    for para in clean(text).split("\n"):
        words, line = [w for w in para.split(" ") if w], ""
        for w in words:
            test = (line + " " + w).strip()
            if draw.textlength(test, font=fnt) <= max_w:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w
        lines.append(line)
    return lines


def fit_text(draw, text, weight, max_w, max_h, start, minimum, spacing=1.15, rep=None, where=""):
    """Largest font size whose wrapped text fits the box. Logs an overflow if even the minimum fails."""
    size = start
    while size >= minimum:
        fnt = font(weight, size)
        lines = wrap(draw, text, fnt, max_w)
        too_wide = any(draw.textlength(ln, font=fnt) > max_w for ln in lines)
        if len(lines) * size * spacing <= max_h and not too_wide:
            return fnt, lines, size
        size -= 2
    fnt = font(weight, minimum)
    lines = wrap(draw, text, fnt, max_w)
    if rep is not None:
        rep.warn(where, f"text too long for its box, shorten it: {clean(text)[:60]}...")
    max_lines = max(1, int(max_h // (minimum * spacing)))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;: ") + "..."
    return fnt, lines, minimum


def draw_lines(draw, xy, lines, fnt, size, fill, spacing=1.15):
    x, y = xy
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += int(size * spacing)
    return y


def waves(img, top, colors, amplitude=22, period=520, layers=3, phase=0.0):
    """Layered sine waves along the bottom of the image."""
    w, h = img.size
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for i in range(layers):
        base = top + i * (h - top) / (layers + 0.5)
        pts = [(0, h)]
        for x in range(0, w + 8, 8):
            pts.append((x, base + amplitude * math.sin(2 * math.pi * x / (period - i * 60) + phase + i * 1.3)))
        pts.append((w, h))
        d.polygon(pts, fill=colors[i % len(colors)])
    img.alpha_composite(over)


def date_label(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MONTHS_LONG[d.month - 1]} {d.year}"


def layout(size):
    w, h = size
    if w > h:
        return dict(w=w, h=h, portrait=False, m=80, top=72, brand=26, label=22,
                    head=(84, 48), head_h=330, sub=(34, 24), sub_h=120,
                    kicker=26, shead=(68, 40), shead_h=420, body=(30, 22), stat=(150, 60), stat_h=220,
                    cap=(30, 20), cap_h=260, src=20, foot=20, foot_y=h - 56,
                    wave_cover=640, wave_section=735, cell=22, cell_lh=30)
    return dict(w=w, h=h, portrait=True, m=72, top=84, brand=28, label=26,
                head=(100, 56), head_h=600, sub=(40, 28), sub_h=230,
                kicker=30, shead=(72, 44), shead_h=360, body=(40, 26), stat=(170, 72), stat_h=230,
                cap=(34, 24), cap_h=150, src=22, foot=22, foot_y=h - 64,
                wave_cover=1090, wave_section=1180, cell=26, cell_lh=34)


def footer(draw, L, date_txt, dark=False, y=None):
    col = SKY if dark else MUTED
    y = L["foot_y"] if y is None else y
    draw.text((L["m"], y), BRAND, font=font("semibold", L["foot"]), fill=col)
    right = f"{BYLINE} · {date_txt}"
    f = font("regular", L["foot"])
    draw.text((L["w"] - L["m"] - draw.textlength(right, font=f), y), right, font=f, fill=col)


# ---------------------------------------------------------------- renderers
def render_cover(spec, size, edition, rep, where):
    L = layout(size)
    m, W = L["m"], L["w"]
    img = Image.new("RGBA", size, NAVY + (255,))
    waves(img, L["wave_cover"], [(27, 108, 168, 120), (63, 140, 196, 110), (167, 201, 226, 90)], amplitude=26)
    d = ImageDraw.Draw(img)
    d.text((m, L["top"]), BRAND, font=font("semibold", L["brand"]), fill=SKY)
    y = L["top"] + L["brand"] + 16
    label = clean(en(edition.get("label")) or FORMAT_LABELS.get(edition.get("format"), ""))
    if label:
        d.text((m, y), label.upper(), font=font("medium", L["label"]), fill=OCHRE)
        y += L["label"] + 26
    d.rectangle([m, y, m + 120, y + 6], fill=OCHRE)
    y += 36
    fnt, lines, sz = fit_text(d, txt(spec, "headline"), "bold", W - 2 * m - 60, L["head_h"], *L["head"], 1.08,
                              rep, where + " headline")
    y = draw_lines(d, (m, y), lines, fnt, sz, WHITE, 1.08)
    if txt(spec, "subline"):
        sf, sl, ss = fit_text(d, txt(spec, "subline"), "regular", W - 2 * m - 100, L["sub_h"], *L["sub"], 1.3,
                              rep, where + " subline")
        draw_lines(d, (m, y + 36), sl, sf, ss, SKY, 1.3)
    footer(d, L, date_label(edition["date"]), dark=True)
    return img.convert("RGB")


def render_end(spec, size, edition, rep, where):
    """Closing card for carousels: where to read the full piece. No clickable link (LinkedIn PDF)."""
    L = layout(size)
    m, W, H = L["m"], L["w"], L["h"]
    img = Image.new("RGBA", size, NAVY + (255,))
    waves(img, L["wave_cover"], [(27, 108, 168, 120), (63, 140, 196, 110), (167, 201, 226, 90)], amplitude=26)
    d = ImageDraw.Draw(img)
    d.text((m, L["top"]), BRAND, font=font("semibold", L["brand"]), fill=SKY)
    y = int(H * (0.28 if L["portrait"] else 0.24))
    d.rectangle([m, y, m + 120, y + 6], fill=OCHRE)
    fnt, lines, sz = fit_text(d, txt(spec, "headline", "The full piece is on the Blue Contrarian Water Brief"),
                              "bold", W - 2 * m, L["head_h"] * 0.7, L["head"][0] - 16, L["head"][1] - 8, 1.1,
                              rep, where + " headline")
    y = draw_lines(d, (m, y + 40), lines, fnt, sz, WHITE, 1.1)
    sub = txt(spec, "subline", "Free on Substack. Search: Blue Contrarian Water Brief.")
    sf, sl, ss = fit_text(d, sub, "regular", W - 2 * m, L["sub_h"], *L["sub"], 1.3, rep, where + " subline")
    y = draw_lines(d, (m, y + 30), sl, sf, ss, SKY, 1.3)
    note = txt(spec, "note", "General information only. Not investment advice.")
    d.text((m, min(y + 40, L["wave_cover"] - 60)), clean(note), font=font("regular", L["src"]), fill=SKY)
    footer(d, L, date_label(edition["date"]), dark=True)
    return img.convert("RGB")


def render_section(spec, size, edition, rep, where):
    L = layout(size)
    m, W = L["m"], L["w"]
    img = Image.new("RGBA", size, PAPER + (255,))
    waves(img, L["wave_section"], [(167, 201, 226, 110), (27, 108, 168, 60)], amplitude=16, layers=2, phase=1.2)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 18, L["h"]], fill=BLUE)
    d.text((m, L["top"]), clean(txt(spec, "kicker")).upper(), font=font("semibold", L["kicker"]), fill=BLUE)
    stat, cap, body, src = txt(spec, "stat"), txt(spec, "stat_caption"), txt(spec, "body"), txt(spec, "source")
    src_y = L["wave_section"] - (45 if not L["portrait"] else 70)
    y0 = L["top"] + L["kicker"] + 32

    if not L["portrait"]:
        text_w = 860 if stat else W - 2 * m - 60
        fnt, lines, sz = fit_text(d, txt(spec, "headline"), "bold", text_w, L["shead_h"], *L["shead"], 1.12,
                                  rep, where + " headline")
        y = draw_lines(d, (m, y0), lines, fnt, sz, NAVY, 1.12)
        if body:
            box = src_y - y - 56
            if box < L["body"][1] * 1.35:
                rep.warn(where, "no room left for body text, shorten the headline or the body")
            else:
                bf, bl, bs = fit_text(d, body, "regular", text_w, box, *L["body"], 1.35, rep, where + " body")
                draw_lines(d, (m, y + 26), bl, bf, bs, INK, 1.35)
        if stat:
            x0 = 1010
            d.rectangle([x0 - 40, y0, x0 - 36, y0 + 430], fill=RULE)
            sf, sl, ss = fit_text(d, stat, "bold", W - x0 - m, L["stat_h"], *L["stat"], 1.0, rep, where + " stat")
            yy = draw_lines(d, (x0, y0 + 10), sl, sf, ss, OCHRE, 1.0)
            if cap:
                cf, cl, cs = fit_text(d, cap, "medium", W - x0 - m, L["cap_h"], *L["cap"], 1.3,
                                      rep, where + " stat_caption")
                draw_lines(d, (x0, yy + 18), cl, cf, cs, INK, 1.3)
    else:
        tw = W - 2 * m - 20
        fnt, lines, sz = fit_text(d, txt(spec, "headline"), "bold", tw, L["shead_h"], *L["shead"], 1.12,
                                  rep, where + " headline")
        y = draw_lines(d, (m, y0), lines, fnt, sz, NAVY, 1.12)
        if stat:
            y += 34
            d.rectangle([m, y, m + 80, y + 5], fill=OCHRE)
            y += 30
            sf, sl, ss = fit_text(d, stat, "bold", tw, L["stat_h"], *L["stat"], 1.0, rep, where + " stat")
            y = draw_lines(d, (m, y), sl, sf, ss, OCHRE, 1.0)
            if cap:
                cf, cl, cs = fit_text(d, cap, "medium", tw, L["cap_h"], *L["cap"], 1.3, rep, where + " stat_caption")
                y = draw_lines(d, (m, y + 14), cl, cf, cs, INK, 1.3)
        if body:
            box = src_y - y - 60
            if box < L["body"][1] * 1.35:
                rep.warn(where, "no room left for body text on the carousel page, shorten it")
            else:
                bf, bl, bs = fit_text(d, body, "regular", tw, box, *L["body"], 1.35, rep, where + " body")
                draw_lines(d, (m, y + 30), bl, bf, bs, INK, 1.35)
    if src:
        sf2 = font("regular", L["src"])
        sl2 = wrap(d, src, sf2, W - 2 * m)[:2]
        draw_lines(d, (m, src_y - (len(sl2) - 1) * int(L["src"] * 1.3)), sl2, sf2, L["src"], MUTED, 1.3)
    footer(d, L, date_label(edition["date"]))
    return img.convert("RGB")


def render_table(spec, size, edition, rep, where):
    L = layout(size)
    m, W, H = L["m"], L["w"], L["h"]
    cols = [clean(c) for c in en(spec["columns"])]
    rows = [[clean(c) for c in r] for r in en(spec["rows"])]
    for i, r in enumerate(rows):
        if len(r) != len(cols):
            rep.error(where, f"row {i + 1} has {len(r)} cells, expected {len(cols)}")
            return None
    widths = spec.get("col_widths") or [1.0] * len(cols)
    tw = W - 2 * m
    colw = [int(tw * w / sum(widths)) for w in widths]
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    hf, cf, cf_first = font("semibold", L["cell"]), font("regular", L["cell"]), font("semibold", L["cell"])
    pad, lh = 18, L["cell_lh"]

    def cell_lines(text, w, f):
        return wrap(probe, text, f, w - 2 * pad)

    head_lines = [cell_lines(c, colw[i], hf) for i, c in enumerate(cols)]
    head_h = max(len(x) for x in head_lines) * lh + 2 * pad
    row_lines = [[cell_lines(c, colw[i], cf_first if i == 0 else cf) for i, c in enumerate(r)] for r in rows]
    row_hs = [max(len(x) for x in rl) * lh + 2 * pad for rl in row_lines]

    title_size = (50, 34) if not L["portrait"] else (56, 38)
    tf, tl, ts = fit_text(probe, txt(spec, "title"), "bold", tw, 160, *title_size, 1.12, rep, where + " title")
    top = 70 + len(tl) * int(ts * 1.12)
    sub = txt(spec, "subtitle")
    if sub:
        sf, sl, ss = fit_text(probe, sub, "regular", tw, 120, L["sub"][1] + 4, 22, 1.3, rep, where + " subtitle")
        top += 14 + len(sl) * int(ss * 1.3)
    top += 36
    src = txt(spec, "source")
    srcf = font("regular", L["src"])
    src_lines = wrap(probe, src, srcf, tw) if src else []
    height = max(top + head_h + sum(row_hs) + 60 + len(src_lines) * int(L["src"] * 1.3) + 90, H)

    img = Image.new("RGB", (W, height), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 18, height], fill=BLUE)
    y = draw_lines(d, (m, 60), tl, tf, ts, NAVY, 1.12)
    if sub:
        draw_lines(d, (m, y + 14), sl, sf, ss, INK, 1.3)
    y = top
    d.rectangle([m, y, m + tw, y + head_h], fill=NAVY)
    x = m
    for i, ls in enumerate(head_lines):
        draw_lines(d, (x + pad, y + pad), ls, hf, lh, WHITE, 1.0)
        x += colw[i]
    y += head_h
    for r_i, rl in enumerate(row_lines):
        rh = row_hs[r_i]
        if r_i % 2 == 0:
            d.rectangle([m, y, m + tw, y + rh], fill=WHITE)
        x = m
        for i, ls in enumerate(rl):
            draw_lines(d, (x + pad, y + pad), ls, cf_first if i == 0 else cf, lh, NAVY if i == 0 else INK, 1.0)
            x += colw[i]
        d.line([m, y + rh, m + tw, y + rh], fill=RULE, width=2)
        y += rh
    if src_lines:
        draw_lines(d, (m, y + 24), src_lines, srcf, L["src"], MUTED, 1.3)
    footer(d, L, date_label(edition["date"]), y=height - (L["h"] - L["foot_y"]))

    if L["portrait"] and height > H:
        # carousel pages must all be the same size: shrink the table onto a standard page
        rep.warn(where, "table taller than a carousel page, shrunk to fit; consider fewer rows")
        scale = H / height
        small = img.resize((int(W * scale), H), Image.LANCZOS)
        page = Image.new("RGB", (W, H), PAPER)
        page.paste(small, ((W - small.width) // 2, 0))
        return page
    return img


def _mpl_font(weight):
    p = _find_font(weight)
    if p:
        font_manager.fontManager.addfont(p)
        return font_manager.FontProperties(fname=p)
    return font_manager.FontProperties()


def render_line(spec, size, edition, rep, where):
    L = layout(size)
    W, H, m = L["w"], L["h"], L["m"]
    series = spec.get("series", [])
    if len(series) < 5:
        rep.error(where, f"line chart needs at least 5 real data points, got {len(series)}: not rendered")
        return None
    try:
        pts = sorted((dt.date.fromisoformat(p["date"]), float(p["value"])) for p in series)
    except (KeyError, ValueError) as exc:
        rep.error(where, f"bad data point ({exc}): not rendered")
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    unit = clean(txt(spec, "unit"))
    dec = spec.get("decimals", 0)

    def fmt(v):
        return f"{v:,.{dec}f}"

    fr, fs, fb = _mpl_font("regular"), _mpl_font("semibold"), _mpl_font("bold")
    hexc = lambda c: "#%02x%02x%02x" % c  # noqa: E731
    px = lambda pt: int(pt * 100 / 72)  # noqa: E731  matplotlib points -> pixels at dpi 100
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    title_pt, sub_pt = (36, 20) if not L["portrait"] else (38, 22)
    t_lines = wrap(probe, txt(spec, "title"), font("bold", px(title_pt)), W - 2 * m)[:3]
    s_lines = wrap(probe, txt(spec, "subtitle"), font("regular", px(sub_pt)), W - 2 * m)[:3] if txt(spec, "subtitle") else []
    t_top = 60
    s_top = t_top + len(t_lines) * px(title_pt) * 1.18 + 14
    axes_top_px = s_top + len(s_lines) * px(sub_pt) * 1.35 + 60
    axes_bottom_px = 175 if not L["portrait"] else 200

    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=hexc(PAPER))
    left = (m + 50) / W if not L["portrait"] else (m + 70) / W
    ax = fig.add_axes([left, axes_bottom_px / H, 1 - left - m / W, 1 - (axes_top_px + axes_bottom_px) / H],
                      facecolor=hexc(PAPER))
    fig.patches.append(patches.Rectangle((0, 0), 18 / W, 1, transform=fig.transFigure, color=hexc(BLUE), zorder=0))
    fig.text(m / W, 1 - t_top / H, "\n".join(t_lines), fontproperties=fb, fontsize=title_pt, color=hexc(NAVY),
             va="top", linespacing=1.1)
    if s_lines:
        fig.text(m / W, 1 - s_top / H, "\n".join(s_lines), fontproperties=fr, fontsize=sub_pt, color=hexc(INK),
                 va="top", linespacing=1.3)

    steps = sorted((xs[i + 1] - xs[i]).days for i in range(len(xs) - 1))
    median_step = steps[len(steps) // 2]
    if 25 <= median_step <= 35:
        # monthly series dated at month end: plot each point under its own month, not near the next tick
        xs = [x.replace(day=1) for x in xs]
    # a missing period = a gap clearly longer than the usual spacing (weekly, monthly...), or gap_days if set
    gap = spec.get("gap_days", max(10, int(median_step * 1.5)))
    for i in range(len(xs) - 1):
        dashed = (xs[i + 1] - xs[i]).days > gap  # no data in between: dashed, never a fake trend
        ax.plot(xs[i:i + 2], ys[i:i + 2], color=hexc(BLUE), linewidth=3.5, solid_capstyle="round", zorder=3,
                linestyle=(0, (2, 3)) if dashed else "-")
    ax.scatter(xs, ys, s=70, color=hexc(BLUE), edgecolor=hexc(PAPER), linewidth=2.5, zorder=4)
    imin = ys.index(min(ys))
    for idx in sorted({0, len(xs) - 1, ys.index(max(ys)), imin}):
        col = hexc(OCHRE) if idx == len(xs) - 1 else hexc(INK)
        below = idx == imin and idx != len(xs) - 1
        ax.annotate(f"{fmt(ys[idx])} {unit}".strip(), (xs[idx], ys[idx]), textcoords="offset points",
                    xytext=(0, -30 if below else 16), ha="center", fontproperties=fs, fontsize=16, color=col)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(hexc(RULE))
    ax.grid(axis="y", color=hexc(RULE), linewidth=1)
    ax.tick_params(axis="both", colors=hexc(MUTED), labelsize=15, length=0)
    lo, hi = min(ys), max(ys)
    span = hi - lo or abs(hi) * 0.1 or 1
    ax.set_ylim(0 if spec.get("zero_base") else lo - span * 0.35, hi + span * 0.35)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: fmt(v)))
    ax.yaxis.set_major_locator(ticker.MaxNLocator(5))

    days = (xs[-1] - xs[0]).days
    if median_step >= 300:
        # annual series (fiscal years): one tick per data point, labelled by year, never by month
        prefix = clean(str(spec.get("year_prefix") or txt(spec, "year_prefix")))
        ax.xaxis.set_major_locator(ticker.FixedLocator([mdates.date2num(x) for x in xs]))
        lab = lambda d: f"{prefix}{d.year}"  # noqa: E731
    elif days <= 70:
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
        lab = lambda d: f"{d.day} {MONTHS_SHORT[d.month - 1]}"  # noqa: E731
    elif days <= 450:
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1 if not L["portrait"] or days < 250 else 2))
        lab = lambda d: MONTHS_SHORT[d.month - 1]  # noqa: E731
    else:
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7] if days > 1100 else [1, 4, 7, 10]))
        lab = lambda d: f"{MONTHS_SHORT[d.month - 1]} {str(d.year)[2:]}"  # noqa: E731
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: lab(mdates.num2date(v))))
    for t in ax.get_xticklabels() + ax.get_yticklabels():
        t.set_fontproperties(fr)
        t.set_fontsize(15)

    src = txt(spec, "source")
    if src:
        fig.text(m / W, (axes_bottom_px - 95) / H, clean(src), fontproperties=fr, fontsize=14, color=hexc(MUTED))
    fig.text(m / W, (H - L["foot_y"] - 10) / H, BRAND, fontproperties=fs, fontsize=14, color=hexc(MUTED))
    fig.text(1 - m / W, (H - L["foot_y"] - 10) / H, f"{BYLINE} · {date_label(edition['date'])}", fontproperties=fr,
             fontsize=14, color=hexc(MUTED), ha="right")
    fig.canvas.draw()
    img = Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB")
    plt.close(fig)
    return img


def stamp_disclaimer(img, text):
    """Small prudence line at the very bottom of a carousel page, light or dark to suit the background."""
    img = img.convert("RGB")
    w, h = img.size
    px = img.getpixel((w // 2, h - 14))
    dark_bg = sum(px) / 3 < 110
    d = ImageDraw.Draw(img)
    f = font("regular", 17)
    tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, h - 30), text, font=f, fill=SKY if dark_bg else MUTED)
    return img


RENDERERS = {"cover": render_cover, "section": render_section, "table": render_table, "line": render_line,
             "end": render_end}


# ---------------------------------------------------------------- checks
def _strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ("id", "type", "date"):
                yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")


def lint(spec, rep):
    ids = set()
    for v in spec.get("visuals", []):
        vid = v.get("id", "?")
        if vid in ids:
            rep.error(vid, "duplicate id")
        ids.add(vid)
        if not re.match(r"^\d{2}-[a-z0-9-]+$", vid):
            rep.warn(vid, "id should look like 03-the-lab (two digits, dash, lowercase name)")
        if v.get("type") not in RENDERERS:
            rep.error(vid, f"unknown type {v.get('type')}")
        if not en(v.get("placement")):
            rep.warn(vid, "missing placement")
        if not en(v.get("alt")):
            rep.warn(vid, "missing alt text")
        if v.get("type") == "cover" and len(txt(v, "headline")) > 90:
            rep.warn(vid, "cover headline over 90 characters")
        if v.get("type") == "section" and txt(v, "stat") and not txt(v, "source"):
            rep.warn(vid, "a figure without a source: add text.source")
        if v.get("type") in ("table", "line") and not txt(v, "source"):
            rep.warn(vid, "table or chart without a source")
        for path, s in _strings({k: v[k] for k in ("text", "columns", "rows") if k in v}):
            low = s.lower()
            if "\u2014" in s or "\u2013" in s:
                rep.warn(vid, f"long or medium dash in {path} (auto-replaced, fix the source text)")
            for b in BANNED:
                if re.search(r"\b" + re.escape(b) + r"\b", low):
                    rep.warn(vid, f"banned word '{b}' in {path}")
            for a in ADVICE_WORDS:
                if re.search(r"\b" + re.escape(a) + r"\b", low):
                    rep.warn(vid, f"check compliance: '{a}' in {path} could read as advice")
    car = spec.get("carousel")
    if car:
        n = len(car.get("slides", []))
        if not 6 <= n <= 10:
            rep.warn("carousel", f"{n} pages; 6 to 10 recommended")
        for i, s in enumerate(car.get("slides", []), 1):
            if "ref" in s and s["ref"] not in ids:
                rep.error(f"carousel page {i}", f"ref {s['ref']} not found in visuals")


# ---------------------------------------------------------------- main
def render(v, size, edition, rep, where):
    try:
        return RENDERERS[v["type"]](v, size, edition, rep, where)
    except Exception as exc:  # keep going, report it
        rep.error(where, f"render failed: {exc!r}")
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help="edition JSON spec")
    ap.add_argument("--out", default="bcwb_visuals_out")
    ap.add_argument("--strict", action="store_true", help="exit with code 2 if there are warnings")
    ap.add_argument("--no-zip", action="store_true")
    a = ap.parse_args()

    with open(a.spec, encoding="utf-8") as fh:
        spec = json.load(fh)
    edition = spec["edition"]
    dt.date.fromisoformat(edition["date"])
    fmt_name = edition.get("format", "daily")
    base = os.path.join(a.out, f"{fmt_name}_{edition['date']}")
    os.makedirs(base, exist_ok=True)
    rep = Report()
    lint(spec, rep)

    by_id, made, manifest = {}, [], [f"# Where each image goes · {FORMAT_LABELS.get(fmt_name, fmt_name)}, "
                                     f"{date_label(edition['date'])}\n"]
    for v in spec.get("visuals", []):
        by_id[v.get("id")] = v
        if v.get("type") not in RENDERERS:
            continue
        img = render(v, LANDSCAPE, edition, rep, v["id"])
        if img is None:
            continue
        name = f"{fmt_name}_{v['id']}.png"
        img.save(os.path.join(base, name), optimize=True)
        made.append(os.path.join(base, name))
        manifest.append(f"- **{name}** · marker `[Image : {v['id']}]` · {clean(en(v.get('placement', '')))}"
                        + (f"\n  Alt: {clean(en(v.get('alt', '')))}" if en(v.get("alt")) else ""))

    car = spec.get("carousel")
    if car and car.get("slides"):
        cdir = os.path.join(base, "carousel")
        os.makedirs(cdir, exist_ok=True)
        pages = []
        # Water Company File: the short prudence line on every page (PROMPT.md 8 bis); other formats on request
        disclaimer = clean(en(car.get("disclaimer", ""))) or (
            "General information only. Not investment advice." if fmt_name == "companyfile" else "")
        manifest.append("\n## LinkedIn carousel (upload the PDF as a document post)\n")
        for i, s in enumerate(car["slides"], 1):
            v = by_id.get(s["ref"]) if "ref" in s else s
            if v is None or v.get("type") not in RENDERERS:
                continue
            img = render(v, PORTRAIT, edition, rep, f"carousel page {i}")
            if img is None:
                continue
            if disclaimer:
                img = stamp_disclaimer(img, disclaimer)
            p = os.path.join(cdir, f"{fmt_name}_carousel_{i:02d}.png")
            img.save(p, optimize=True)
            made.append(p)
            pages.append(img.convert("RGB"))
            manifest.append(f"- Page {i}: {s.get('ref', v.get('type'))}")
        if pages:
            pdf = os.path.join(base, f"{fmt_name}_carousel_{edition['date']}.pdf")
            pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=150)
            made.append(pdf)
            title = clean(en(car.get("title", "")))
            if title:
                manifest.append(f"\nDocument title on LinkedIn: {title}")

    mpath = os.path.join(base, "placements.md")
    with open(mpath, "w", encoding="utf-8") as fh:
        fh.write("\n".join(manifest) + "\n")
    made.append(mpath)

    rep.files = [os.path.relpath(p, base) for p in made]
    rpath = os.path.join(base, "report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump({"version": VERSION, "edition": edition, "files": rep.files, "warnings": rep.warnings,
                   "errors": rep.errors}, fh, ensure_ascii=False, indent=2)
    made.append(rpath)

    if not a.no_zip:
        zpath = os.path.join(base, f"{fmt_name}_{edition['date']}_visuals.zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for p in made:
                z.write(p, os.path.relpath(p, base))
        print(zpath)

    for w in rep.warnings:
        print(f"WARNING [{w['where']}] {w['message']}", file=sys.stderr)
    for e in rep.errors:
        print(f"ERROR   [{e['where']}] {e['message']}", file=sys.stderr)
    print(f"{len(made)} files in {base} · {len(rep.warnings)} warnings · {len(rep.errors)} errors")
    if rep.errors:
        sys.exit(1)
    if a.strict and rep.warnings:
        sys.exit(2)


if __name__ == "__main__":
    main()
