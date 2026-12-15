#!/usr/bin/env python3
"""Rendert Poster aus poster.html mit Playwright (derselbe Code wie der Download-Knopf).
Aufruf: python3 tools/render.py daten.json ausgabe_ordner [--prefix name] [--engine chromium|webkit]"""
import argparse, base64, json, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument('daten'); ap.add_argument('out'); ap.add_argument('--prefix', default='poster')
ap.add_argument('--engine', default='chromium'); ap.add_argument('--nur', default='')
ap.add_argument('--bilder', default='', help='Ordner mit bis zu 8 Bildern (Namensreihenfolge) für den Stil Raster')
ap.add_argument('--look', type=float, default=None); ap.add_argument('--nachweis', default='')
a = ap.parse_args()
daten = json.loads(pathlib.Path(a.daten).read_text()); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
jobs = []
KATEGORIEN = ['film', 'tier', 'wetter', 'farbe', 'duft', 'stadt', 'song', 'jahreszeit', 'getraenk', 'wort']
for stil in ['foto', 'karte', 'beleg', 'kino', 'stapel', 'film']:
    for kat in (KATEGORIEN if stil in ('film', 'foto') else [None]):
        for fmt in ['story', 'feed']:
            for sc in [1, 2]:
                name = (f'foto-{kat}' if stil == 'foto' else (stil if kat in (None, 'film') else kat))
                o = {'stil': stil, 'format': fmt, 'scale': sc}
                if kat: o['kategorie'] = kat
                jobs.append((f"{a.prefix}-{name}-{fmt}{'' if sc == 1 else '@2x'}.png", o))
for i in range(12):
    jobs.append((f"{a.prefix}-karussell-{i+1:02d}.png", {'folie': i, 'scale': 1}))
    jobs.append((f"{a.prefix}-karussell-{i+1:02d}@2x.png", {'folie': i, 'scale': 2}))
if a.nur: jobs = [j for j in jobs if a.nur in j[0]]
with sync_playwright() as p:
    b = getattr(p, a.engine).launch(); pg = b.new_page()
    fremd = []
    pg.on('request', lambda r: fremd.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
    pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
    if a.bilder:  # eigene Bilder als data:-URLs laden (CSP erlaubt data:)
        dateien = sorted(f for f in pathlib.Path(a.bilder).iterdir() if f.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'))[:8]
        urls = ['data:image/jpeg;base64,' + base64.b64encode(f.read_bytes()).decode() for f in dateien]
        pg.evaluate("async urls => { window.__bilder = await Promise.all(urls.map(u => new Promise((ok, f) => { const i = new Image(); i.onload = () => ok(i); i.onerror = f; i.src = u; }))); }", urls)
    extra = {k: v for k, v in {'look': a.look, 'fotoNachweis': a.nachweis}.items() if v not in (None, '')}
    for name, o in jobs:
        url = pg.evaluate("([d,o,x]) => { const c=document.createElement('canvas'); d = Object.assign({}, d, x); if (window.__bilder && (o.stil === 'film' || o.stil === 'foto')) d.bilder = window.__bilder; WrappedPoster.render(c,d,o); return c.toDataURL('image/png'); }", [daten, o, extra])
        (out / name).write_bytes(base64.b64decode(url.split(',', 1)[1]))
    b.close()
print(len(jobs), 'Bilder ->', out, '| fremde Anfragen:', fremd or 'keine')
