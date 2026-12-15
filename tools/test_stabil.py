#!/usr/bin/env python3
"""Stabil-Modus im Browser (Chromium und WebKit): Profil einfügen -> Antworten wie stable.py,
gleiches Profil -> „Gleiches Profil = gleiches Ergebnis“, geändertes Profil -> Diff, „Neues übernehmen“
setzt genau die angekündigten Antworten, anderer Katalog -> Hinweis statt „gleiches Ergebnis“.
Aufruf: python3 tools/test_stabil.py [ausgabe-ordner]"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
import stable  # noqa: E402

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'work' / 'test-stabil'); OUT.mkdir(parents=True, exist_ok=True)
KAT = stable.load_catalog()
FELD = {'film': 'film', 'animal': 'tier', 'weather': 'wetter', 'colour': 'farbe', 'scent': 'duft', 'city': 'stadt',
        'song': 'song', 'season': 'jahreszeit', 'drink': 'getraenk', 'word': 'wort'}


def profil(werte, ki='Claude'):
    return json.dumps({'ki': ki, 'profil': {k: {'wert': v, 'beleg': 'erfundener Beleg'} for k, v in werte.items()}}, ensure_ascii=False)


A1 = dict(neugier=5, tempo=4, energie=4, gefuehl=3, gesellig=2, risiko=4, waerme=2, spontan=3, urban=4, humor=3)
A2 = dict(A1, energie=2)                     # zweiter Lauf: ein Ausreißer
A3 = dict(A1, humor=5)                       # dritter Lauf: ein Ausreißer
B = dict(A1, neugier=1, risiko=1, waerme=5)  # später: deutlich anders


def felder(pg):
    return {c: pg.input_value(f'#felder input[data-key={k}]') for c, k in FELD.items()}


def lauf(browser_typ):
    fehler = []
    with sync_playwright() as p:
        b = getattr(p, browser_typ).launch()
        pg = b.new_page(viewport={'width': 1300, 'height': 1000})
        pg.on('pageerror', lambda e: fehler.append(str(e)))
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.evaluate("localStorage.clear()")
        pg.click('#modus button[data-v=stabil]')
        # 1) drei Läufe -> Median -> wie Python
        pg.fill('#profilText', '\n'.join(profil(x) for x in (A1, A2, A3)))
        pg.click('#profilAuswerten'); pg.wait_for_selector('#profilErgebnis p')
        msg1 = pg.inner_text('#profilErgebnis')
        py = stable.result(KAT, stable.values(stable.median_profile([stable.parse_profile(profil(x)) for x in (A1, A2, A3)])), 'de')
        ok1 = felder(pg) == {c: r['name'] for c, r in py.items()} and '3 Läufe' in msg1 and 'gespeichert' in msg1
        pg.locator('#bild').screenshot(path=str(OUT / f'{browser_typ}-stabil-poster.png'))
        promptb = pg.input_value('#promptB')
        ok_b = py['film']['name'] in promptb and 'ANTWORTEN:' in promptb
        # 2) gleiches Profil
        pg.click('#profilAuswerten'); pg.wait_for_timeout(200)
        ok2 = 'Gleiches Profil = gleiches Ergebnis' in pg.inner_text('#profilErgebnis')
        # 3) geändertes Profil -> Diff, alte Antworten bleiben, bis man übernimmt
        alt = {c: r['name'] for c, r in py.items()}
        pg.fill('#profilText', profil(B)); pg.click('#profilAuswerten'); pg.wait_for_timeout(200)
        msg3 = pg.inner_text('#profilErgebnis')
        prev = {c: {'archetyp': r['archetyp'], 'id': r['id'], 'name': r['name']} for c, r in py.items()}
        erwartet = stable.diff(KAT, stable.values(stable.median_profile([stable.parse_profile(profil(x)) for x in (A1, A2, A3)])), B, prev)
        ok3 = all(z in msg3 for z in erwartet) and felder(pg) == alt and pg.is_visible('#profilWahl')
        pg.click('#profilNeu'); pg.wait_for_timeout(200)
        neu_py = stable.result(KAT, B, 'de', prev)
        ok4 = felder(pg) == {c: r['name'] for c, r in neu_py.items()}
        # angekündigte Wechsel = übernommene Wechsel
        for c, r in neu_py.items():
            if r['name'] != alt[c] and f'von {alt[c]} zu {r["name"]}' not in msg3: ok4 = False
        # 4) gespeichertes Profil aus einem anderen Katalog
        pg.evaluate("(() => { const p = JSON.parse(localStorage.getItem('werbinich.profil')); p.katalog = 'v0-alt'; localStorage.setItem('werbinich.profil', JSON.stringify(p)); })()")
        pg.click('#profilAuswerten'); pg.wait_for_timeout(200)
        msg5 = pg.inner_text('#profilErgebnis')
        ok5 = 'anderer' in msg5 or 'Katalog v0-alt' in msg5
        ok5 = ok5 and 'Gleiches Profil = gleiches Ergebnis' not in msg5
        b.close()
    alles = all([ok1, ok_b, ok2, ok3, ok4, ok5]) and not fehler
    print(f'{browser_typ:8} Python-gleich {ok1}, Prompt B {ok_b}, gleiches Profil {ok2}, Diff {ok3}, Übernehmen {ok4}, '
          f'anderer Katalog {ok5}, Fehler {fehler or "keine"} -> {"OK" if alles else "FEHLER"}')
    return alles


if __name__ == '__main__':
    ergebnisse = [lauf(t) for t in ('chromium', 'webkit')]
    sys.exit(0 if all(ergebnisse) else 1)
