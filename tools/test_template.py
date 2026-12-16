#!/usr/bin/env python3
"""Testet poster.html wie ein Mensch: JSON einfügen, Stil wählen, Download klicken.
Prüft: Download = gleiche Pixel wie die Engine, keine Netzwerk-Anfragen. Chromium + WebKit.

Die Referenz wird zweimal gerendert (ref, ref2). So lässt sich eine Abweichung zuordnen:
  ref != ref2      -> der Browser rastert dieselbe Zeichnung nicht stabil (Engine-Rauschen)
  ref == ref2 != Download -> Fehler im Download-Weg der Seite (Zustand, Reihenfolge, Laden)
Bei einer Abweichung landen got/ref/diff als PNG in $PIXEL_DIFF_DIR (CI lädt sie hoch).
WIEDERHOLUNGEN=20 wiederholt den Durchlauf, um seltene Abweichungen zu finden.

WebKit-Toleranz (gemessen 16.12.2026 in CI, ubuntu-latest, Playwright-WebKit):
  Wird der Download im selben Moment geklickt, in dem Stil und Format umgeschaltet wurden, wich die Datei
  in 4 von 15 Durchläufen bei „stapel-story“ um genau 3 Pixel ab (größte Kanal-Differenz 6 von 255, an
  Glyphenkanten der rechtsbündigen Antworten, immer dieselbe Box). Die Referenz war in sich stabil
  (zweimal gerendert, gleich). Mit einem Engine-Render zwischen Umschalten und Klick: 15 von 15 gleich,
  Referenz vor und nach dem Download gleich. Es ist also Kantenglättung im ersten Text-Render nach dem
  Umschalten, kein Fehler im Download-Weg und nichts, was ein Mensch sehen kann.
  Deshalb: vor dem Klick zwei Frames warten (wie ein Mensch, der nicht im selben Frame klickt), und für
  WebKit höchstens TOLERANZ_PIXEL abweichende Pixel mit höchstens TOLERANZ_DELTA Differenz zulassen.
  Chromium muss exakt gleich sein; jede größere Abweichung schlägt weiter fehl.
"""
import base64, io, json, os, pathlib, sys
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
daten = json.loads((ROOT / 'tools/daten/beispiel.json').read_text())
DIFF_DIR = pathlib.Path(os.environ.get('PIXEL_DIFF_DIR', 'pixel-diff'))
RUNDEN = int(os.environ.get('WIEDERHOLUNGEN', '1'))
ENGINES = os.environ.get('ENGINES', 'chromium,webkit').split(',')
TOLERANZ_PIXEL, TOLERANZ_DELTA = 16, 16  # nur WebKit, siehe oben
RENDER = "([d,o]) => { const c=document.createElement('canvas'); WrappedPoster.render(c,d,o); return c.toDataURL('image/png'); }"


def bild(url):
    return Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')


def vergleich(a, b):
    """(gleich, Bounding-Box, Anzahl abweichender Pixel, größte Kanal-Differenz)."""
    if a.size != b.size: return False, None, -1, 255
    d = ImageChops.difference(a, b)
    box = d.getbbox()
    if box is None: return True, None, 0, 0
    g = d.convert('L').point(lambda v: 255 if v else 0)
    return False, box, g.histogram()[255], max(hi for _, hi in d.getextrema())


fehler = 0
with sync_playwright() as p:
    for runde in range(RUNDEN):
        for engine in ENGINES:
            b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
            fremd = []
            pg.on('request', lambda r: fremd.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
            pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
            pg.click('summary >> text=JSON'); pg.fill('#json', 'Hier dein JSON:\n```json\n' + json.dumps(daten['antworten'], ensure_ascii=False) + '\n```')
            pg.click('#uebernehmen'); pg.fill('#handle', daten['handle'])
            for stil in ['karte', 'beleg', 'kino', 'stapel', 'film']:
                for fmt in ['story', 'feed']:
                    pg.click(f'#stil button[data-v={stil}]'); pg.click(f'#format button[data-v={fmt}]')
                    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                    with pg.expect_download() as dl: pg.click('#laden')
                    name = dl.value.suggested_filename
                    got = Image.open(dl.value.path()).convert('RGB')
                    arg = [{'antworten': daten['antworten'], 'handle': daten['handle']}, {'stil': stil, 'format': fmt, 'scale': 2}]
                    ref, ref2 = bild(pg.evaluate(RENDER, arg)), bild(pg.evaluate(RENDER, arg))
                    ok, box, n, delta = vergleich(got, ref)
                    stabil = vergleich(ref, ref2)[0]
                    toleriert = (not ok and engine == 'webkit' and stabil and 0 < n <= TOLERANZ_PIXEL and delta <= TOLERANZ_DELTA)
                    fehler += not (ok or toleriert)
                    if ok: msg = 'gleich'
                    elif toleriert: msg = f'gleich bis auf {n} Kantenpixel (max. Differenz {delta}, WebKit-Toleranz)'
                    else:
                        msg = (f'ABWEICHUNG {box}: {n} Pixel, max. Kanal-Differenz {delta}; '
                               + ('Referenz zweimal gleich -> Download-Weg' if stabil else 'Referenz schon in sich verschieden -> Rasterung'))
                        DIFF_DIR.mkdir(parents=True, exist_ok=True)
                        stem = f'{engine}-r{runde}-{pathlib.Path(name).stem}'
                        got.save(DIFF_DIR / f'{stem}-download.png'); ref.save(DIFF_DIR / f'{stem}-ref.png')
                        ImageChops.difference(got, ref).point(lambda v: min(255, v * 16)).save(DIFF_DIR / f'{stem}-diff.png')
                    print(f'{engine:8} {name:32} {got.size} {msg}', flush=True)
            pg.click('#format button[data-v=karussell]')
            with pg.expect_download() as dl: pg.click('#laden')
            print(f'{engine:8} {dl.value.suggested_filename:32} {Image.open(dl.value.path()).size}')
            print(engine, 'fremde Anfragen:', fremd or 'keine'); fehler += bool(fremd)
            b.close()
sys.exit(1 if fehler else 0)
