#!/usr/bin/env python3
"""Testet poster.html wie ein Mensch: JSON einfügen, Stil wählen, Download klicken.
Prüft: Download = gleiche Pixel wie die Engine, keine Netzwerk-Anfragen. Chromium + WebKit."""
import io, json, pathlib, sys
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
daten = json.loads((ROOT / 'tools/daten/beispiel.json').read_text())
fehler = 0
with sync_playwright() as p:
    for engine in ['chromium', 'webkit']:
        b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
        fremd = []
        pg.on('request', lambda r: fremd.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.click('summary >> text=JSON'); pg.fill('#json', 'Hier dein JSON:\n```json\n' + json.dumps(daten['antworten'], ensure_ascii=False) + '\n```')
        pg.click('#uebernehmen'); pg.fill('#handle', daten['handle'])
        for stil in ['karte', 'beleg', 'kino', 'stapel', 'film']:
            for fmt in ['story', 'feed']:
                pg.click(f'#stil button[data-v={stil}]'); pg.click(f'#format button[data-v={fmt}]')
                with pg.expect_download() as dl: pg.click('#laden')
                datei = dl.value.path(); name = dl.value.suggested_filename
                got = Image.open(datei).convert('RGB')
                ref_url = pg.evaluate("([d,o]) => { const c=document.createElement('canvas'); WrappedPoster.render(c,d,o); return c.toDataURL('image/png'); }",
                                      [{'antworten': daten['antworten'], 'handle': daten['handle']}, {'stil': stil, 'format': fmt, 'scale': 2}])
                import base64
                ref = Image.open(io.BytesIO(base64.b64decode(ref_url.split(',')[1]))).convert('RGB')
                diff = ImageChops.difference(got, ref).getbbox()
                ok = got.size == ref.size and diff is None
                fehler += not ok
                print(f'{engine:8} {name:32} {got.size} {"gleich" if ok else "ABWEICHUNG " + str(diff)}')
        pg.click('#format button[data-v=karussell]')
        with pg.expect_download() as dl: pg.click('#laden')
        print(f'{engine:8} {dl.value.suggested_filename:32} {Image.open(dl.value.path()).size}')
        print(engine, 'fremde Anfragen:', fremd or 'keine'); fehler += bool(fremd)
        b.close()
sys.exit(1 if fehler else 0)
