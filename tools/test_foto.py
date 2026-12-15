#!/usr/bin/env python3
"""Stil Foto: Standardstil, ein hochgeladenes Bild füllt das Poster, Download in beiden Formaten, keine Netzanfragen.
Aufruf: python3 tools/test_foto.py"""
import io, json, pathlib, sys, tempfile
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
daten = json.loads((ROOT / 'tools/daten/beispiel.json').read_text())
tmp = pathlib.Path(tempfile.mkdtemp())
foto = tmp / 'foto.jpg'
Image.new('RGB', (1600, 1000), (200, 40, 40)).save(foto)  # kräftiges Rot, leicht zu erkennen
weiss = tmp / 'weiss.jpg'
Image.new('RGB', (1600, 1000), (250, 250, 250)).save(weiss)  # schlimmster Fall für hellen Text
fehler = 0
with sync_playwright() as p:
    for engine in ['chromium', 'webkit']:
        b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
        netz = []
        pg.on('request', lambda r: netz.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        standard = pg.evaluate("document.querySelector('#stil button[aria-pressed=true]').dataset.v")
        pg.click('summary >> text=JSON'); pg.fill('#json', json.dumps(daten['antworten'], ensure_ascii=False)); pg.click('#uebernehmen')
        sichtbar = pg.is_visible('#film')
        pg.set_input_files('#hochladen', [str(foto)])
        for _ in range(50):
            if pg.evaluate("window.__film.plaetze.filter(p => p && p.bild).length") >= 1: break
            pg.wait_for_timeout(100)
        groessen, rot = [], True
        for fmt in ['story', 'feed']:
            pg.click(f'#format button[data-v={fmt}]')
            with pg.expect_download() as dl: pg.click('#laden')
            im = Image.open(dl.value.path()).convert('RGB'); groessen.append(im.size)
            r, g, bl = im.getpixel((im.width // 2, int(im.height * 0.3)))  # Bildmitte oben: Foto, kaum abgedunkelt
            rot = rot and r > 120 and g < 80
            name = dl.value.suggested_filename
        # Lesbarkeit: ein weißes Foto muss hinter dem Kicker (Story, y = safeTop + 10) abgedunkelt werden
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.click('summary >> text=JSON'); pg.fill('#json', json.dumps(daten['antworten'], ensure_ascii=False)); pg.click('#uebernehmen')
        pg.set_input_files('#hochladen', [str(weiss)])
        for _ in range(50):
            if pg.evaluate("window.__film.plaetze.filter(p => p && p.bild).length") >= 1: break
            pg.wait_for_timeout(100)
        pg.click('#format button[data-v=story]')
        with pg.expect_download() as dl: pg.click('#laden')
        im = Image.open(dl.value.path()).convert('L')
        kicker_hell = im.getpixel((40, 280 * 2)) / 255
        lesbar = kicker_hell <= 0.52
        ok = standard == 'foto' and sichtbar and groessen == [(2160, 3840), (2160, 2700)] and rot and lesbar and not netz
        fehler += not ok
        print(f'{engine:8} Standard {standard}, Bildfeld sichtbar {sichtbar}, Downloads {groessen}, Foto vollflächig {rot}, Kicker auf Weiß {kicker_hell:.2f}, Datei {name}, Netz {netz or "keine"} -> {"OK" if ok else "FEHLER"}')
        b.close()
sys.exit(1 if fehler else 0)
