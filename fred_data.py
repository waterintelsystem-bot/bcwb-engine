#!/usr/bin/env python3
"""Relève quelques séries FRED et écrit data/fred/latest.json et data/fred/history.csv.

Aucune clé ni dépendance : le script lit l'export CSV public de FRED.
Une série en échec garde sa dernière valeur connue, avec sa date d'origine et le
champ "error". Le script sort alors avec le code 1, après avoir écrit les fichiers.
"""
import csv
import io
import json
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data" / "fred"
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}&cosd={start}"
HISTORY_DAYS = 800

# id: (libellé, unité, fréquence, type de variation, source primaire, âge maximal en jours)
SERIES = {
    "DGS10": ("US 10-year Treasury yield", "%", "daily", "bp", "Federal Reserve, H.15", 7),
    "DGS2": ("US 2-year Treasury yield", "%", "daily", "bp", "Federal Reserve, H.15", 7),
    "DFII10": ("US 10-year real yield (TIPS)", "%", "daily", "bp", "Federal Reserve, H.15", 7),
    "DFF": ("Effective federal funds rate", "%", "daily", "bp", "Federal Reserve, H.15", 7),
    "DEXUSAL": ("AUD/USD", "US$ per A$1", "daily", "%", "Federal Reserve, H.10", 14),
    "DEXUSEU": ("EUR/USD", "US$ per EUR 1", "daily", "%", "Federal Reserve, H.10", 14),
    "CPIAUCSL": ("US consumer price index, seasonally adjusted", "index 1982-84=100",
                 "monthly", "%", "US Bureau of Labor Statistics", 80),
    "IRLTLT01AUM156N": ("Australia 10-year bond yield, monthly average", "%",
                        "monthly", "bp", "OECD", 100),
}


def parse(text, series_id):
    """Convertit le CSV en liste [(date, valeur)], sans les jours vides."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) != 2 or rows[0][1] != series_id:
        raise ValueError("réponse inattendue : " + text[:80].replace("\n", " "))
    points = [(date.fromisoformat(d), float(v)) for d, v in rows[1:] if v not in ("", ".")]
    if not points:
        raise ValueError("aucune observation")
    return sorted(points)


def fetch(series_id, start):
    # Pas d'en-tête User-Agent personnalisé : FRED ne répond pas quand il y en a un.
    url = URL.format(id=series_id, start=start)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return parse(response.read().decode("utf-8"), series_id)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def change(points, reference, kind):
    """Variation entre la dernière observation et la dernière connue à la date de référence."""
    base = [p for p in points if p[0] <= reference]
    if not base:
        return None
    base_date, base_value = base[-1]
    last = points[-1][1]
    value = (last - base_value) * 100 if kind == "bp" else (last / base_value - 1) * 100
    return {"value": round(value, 1 if kind == "bp" else 2), "unit": kind,
            "from_date": base_date.isoformat(), "from_value": base_value}


def month_before(day, months):
    index = day.year * 12 + day.month - 1 - months
    year, month = divmod(index, 12)
    last_day = (date(year + (month == 11), (month + 1) % 12 + 1, 1) - timedelta(days=1)).day
    return date(year, month + 1, min(day.day, last_day))


def describe(series_id, points, today):
    label, unit, frequency, kind, source, max_age = SERIES[series_id]
    day, value = points[-1]
    return {
        "label": label, "value": value, "unit": unit, "date": day.isoformat(),
        "frequency": frequency, "stale": (today - day).days > max_age,
        "change_1m": change(points, month_before(day, 1), kind),
        "change_1y": change(points, month_before(day, 12), kind),
        "change_ytd": change(points, date(day.year - 1, 12, 31), kind),
        "source": source, "url": "https://fred.stlouisfed.org/series/" + series_id,
    }


def load_previous():
    try:
        latest = json.loads((OUT / "latest.json").read_text(encoding="utf-8"))["series"]
        with open(OUT / "history.csv", encoding="utf-8", newline="") as handle:
            history = [(r["series"], r["date"], r["value"]) for r in csv.DictReader(handle)]
        return latest, history
    except FileNotFoundError:
        return {}, []


def main():
    now = datetime.now(timezone.utc)
    start = now.date() - timedelta(days=HISTORY_DAYS)
    old_latest, old_history = load_previous()
    latest, history, errors = {}, [], []
    for series_id in SERIES:
        try:
            points = fetch(series_id, start)
            latest[series_id] = describe(series_id, points, now.date())
            history += [(series_id, d.isoformat(), v) for d, v in points]
        except Exception as error:
            errors.append(f"{series_id} : {error}")
            if series_id in old_latest:
                latest[series_id] = {**old_latest[series_id], "error": str(error)}
                history += [row for row in old_history if row[0] == series_id]
    OUT.mkdir(parents=True, exist_ok=True)
    payload = {"retrieved_at": now.isoformat(timespec="seconds"), "errors": errors, "series": latest}
    (OUT / "latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(OUT / "history.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("series", "date", "value"))
        writer.writerows(history)
    for series_id, item in latest.items():
        print(f"{series_id:16} {item['value']:>9} {item['unit']:18} {item['date']}"
              f"{'  STALE' if item['stale'] else ''}{'  ERROR' if 'error' in item else ''}")
    if errors:
        print("Échecs :", *errors, sep="\n  ", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
