#!/usr/bin/env python3
"""Baut den Katalog für den Stabil-Modus. Läuft einmal offline, das Ergebnis wird eingefroren.

  python3 tools/katalog_bauen.py holen            # Wikidata (CC0) -> work/katalog/roh/<kat>.json.gz
  python3 tools/katalog_bauen.py llm-export       # Stichprobe (300 bekannteste je Kategorie) + Handlisten -> work/katalog/llm-in/
  python3 tools/katalog_bauen.py llm-export --alle   # jeder Eintrag (der volle Lauf, siehe unten)
  python3 tools/katalog_bauen.py llm-run          # nur mit ANTHROPIC_API_KEY: bewertet alles in llm-in
  python3 tools/katalog_bauen.py bauen            # Vektoren, Archetypen -> skills/.../assets/katalog/v1/
  python3 tools/katalog_bauen.py messen           # Stabilität unter ±1-Rauschen (1000 Läufe)

Reproduzierbar: `bauen` liest nur die Rohdaten in work/katalog/roh, die Handlisten in
tools/katalog/hand und die eingefrorenen LLM-Bewertungen in tools/katalog/llm. Gleiche Eingabe
ergibt dieselben Bytes (gzip ohne Zeitstempel, sortierte Schlüssel). `holen` liefert dagegen den
heutigen Stand von Wikidata; ein neuer Abruf ist deshalb immer eine neue Katalogversion.
Zur Laufzeit läuft kein LLM: der Skill und poster.html rechnen nur mit den eingefrorenen Dateien.

Stand v1 (14.12.2026): Die LLM-Bewertung lief nur für die Stichprobe, ohne API, als Subagent in Claude Code.
Alle anderen Einträge haben Vektoren aus Metadaten-Regeln (vektoren.py), je Merkmal auf Fünftel verteilt.

Der volle LLM-Lauf (für Jannis, braucht einen Anthropic-API-Schlüssel):
  python3 tools/katalog_bauen.py llm-export --alle
  ANTHROPIC_API_KEY=… python3 tools/katalog_bauen.py llm-run     # Batches zu 100, temperature 0, setzt fort
  python3 tools/katalog_bauen.py bauen && python3 tools/katalog_bauen.py messen
  python3 tools/build.py && python -m pytest tests && python3 tools/test_stabil.py
Bereits bewertete IDs in tools/katalog/llm/ werden übersprungen. Danach hat der Katalog eine neue Kennung
(v1-<hash>); eingefrorene Profile zeigen dann den Hinweis „anderer Katalog“.
"""
import argparse, gzip, hashlib, json, math, pathlib, random, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'katalog'))
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
WORK = ROOT / 'work' / 'katalog'
HAND = ROOT / 'tools' / 'katalog' / 'hand'
LLM = ROOT / 'tools' / 'katalog' / 'llm'
VERSION = 'v1'
OUT = ROOT / 'skills' / 'who-am-i-wrapped' / 'assets' / 'katalog' / VERSION
WIKIDATA_CATS = ['film', 'song', 'animal', 'city', 'colour', 'drink', 'scent', 'word']
HAND_CATS = {'weather': 'wetter.json', 'season': 'jahreszeiten.json', 'scent': 'duefte.json', 'word': 'woerter.json',
             'drink': 'getraenke.json'}


def gz_write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    data = gzip.compress(raw, compresslevel=9, mtime=0)
    path.write_bytes(data)
    return data


def gz_read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def cmd_holen(cats):
    import wikidata
    for cat in cats:
        t = time.time()
        rows = wikidata.fetch(cat)
        gz_write(WORK / 'roh' / f'{cat}.json.gz', {'kategorie': cat, 'abgerufen': time.strftime('%Y-%m-%d'),
                                                    'quelle': 'Wikidata Query Service (CC0)', 'eintraege': rows})
        print(f'{cat}: {len(rows)} Einträge in {time.time() - t:.0f} s')


def cmd_bauen(_):
    import vektoren
    vektoren.bauen(WORK / 'roh', HAND, LLM, OUT, VERSION, gz_write)


def cmd_llm_export(_):
    import vektoren
    vektoren.llm_export(WORK / 'roh', HAND, WORK / 'llm-in', sample=None if ALLE else 300)


def cmd_llm_run(_):
    import vektoren
    vektoren.llm_run(WORK / 'llm-in', LLM)


def cmd_messen(_):
    import stable
    rep = stable.measure(stable.load_catalog(OUT), runs=1000, seed=1)
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    (OUT.parent / f'stabilitaet-{VERSION}.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('schritt', choices=['holen', 'llm-export', 'llm-run', 'bauen', 'messen'])
    ap.add_argument('kategorien', nargs='*', default=WIKIDATA_CATS)
    ap.add_argument('--alle', action='store_true', help='llm-export: alle Einträge statt der Stichprobe')
    a = ap.parse_args()
    ALLE = a.alle
    {'holen': cmd_holen, 'bauen': cmd_bauen, 'llm-export': cmd_llm_export, 'llm-run': cmd_llm_run,
     'messen': cmd_messen}[a.schritt](a.kategorien)
