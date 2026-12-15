#!/usr/bin/env python3
"""posters/story.html (series.py) in Chromium und WebKit mit Handy-Viewport:
Folienzahl, Tippen blättert, Quiz, Storys und Karussell als ZIP, CSP-Verstöße = 0, keine Anfragen nach außen,
kein Zitat als Text in der Datei (zurückgehaltene schon gar nicht).
Aufruf: python3 tools/test_story.py [ausgabe-ordner]   (lokal mit System-Chrome: STORY_CHANNEL=chrome)"""
import io, json, os, pathlib, shutil, subprocess, sys, zipfile
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERIES = ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts' / 'series.py'
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'work' / 'test-story'); shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
GEHEIM = 'You told me about your therapy sessions in October.'
ERLAUBT = 'You asked me for the quietest street in Lisbon.'

(OUT / 'wolf.jpg').write_bytes((ROOT / 'tests' / 'fixtures' / 'wolf.jpg').read_bytes())
answers = {'ki': 'Claude', 'lang': 'en', 'handle': '@test',
           'answers': {'film': 'Interstellar', 'animal': 'Wolf', 'weather': 'Fog', 'colour': 'Sage green', 'scent': 'Cedarwood',
                       'city': 'Lisbon', 'song': 'Dreams', 'season': 'Autumn', 'drink': 'Tea', 'word': 'Calm'},
           'reasons': {'animal': 'Independent, yet close to your people.'},
           'moments': {'city': ERLAUBT, 'season': GEHEIM}}
spec = {'answers': answers, 'photos': {'animal': {'file': 'wolf.jpg', 'credit': 'Photo: Test, CC0, Wikimedia Commons'}}}
(OUT / 'series.json').write_text(json.dumps(spec))
for args, ziel in (([], 'mit'), (['--no-quotes'], 'ohne')):
    subprocess.run([sys.executable, str(SERIES), str(OUT / 'series.json'), '--out', str(OUT / ziel), *args], check=True, capture_output=True)
mit, ohne = (OUT / 'mit' / 'story.html').read_text(), (OUT / 'ohne' / 'story.html').read_text()
# Zitate stehen in den Bildpixeln der Poster (dort prüft sie test_v2.py); als Text darf keins in der Seite stehen.
erg = {'geheim_fehlt': GEHEIM not in mit and 'therapy sessions' not in mit,
       'no_quotes': ERLAUBT not in ohne and GEHEIM not in ohne}

fehler = 0
with sync_playwright() as p:
    kanal = os.environ.get('STORY_CHANNEL')
    for name, typ in (('chromium', p.chromium), ('webkit', p.webkit)):
        if kanal and name != 'chromium': continue
        try: b = typ.launch(channel=kanal) if kanal else typ.launch()
        except Exception as e: print(name, 'nicht verfügbar:', str(e)[:80]); continue
        ctx = b.new_context(viewport={'width': 390, 'height': 760}, accept_downloads=True)
        pg = ctx.new_page(); r = dict(erg); csp, raus = [], []
        pg.on('console', lambda m: csp.append(m.text) if 'Content Security Policy' in m.text else None)
        pg.on('pageerror', lambda e: csp.append('Fehler ' + str(e)))
        pg.on('request', lambda q: raus.append(q.url) if not q.url.startswith(('data:', 'blob:', 'file:')) else None)
        pg.goto((OUT / 'mit' / 'story.html').as_uri())
        pg.wait_for_selector('#los', timeout=30000); pg.wait_for_timeout(500)
        n = pg.locator('section.folie').count()
        storys = sorted((OUT / 'mit' / 'story').glob('*.jpg')); feed = sorted((OUT / 'mit' / 'feed').glob('*.jpg'))
        r['folien'] = n == 1 + 1 + len(storys) + 1  # Cover, Quiz, jede Story samt Warum-Bild, Ende
        pg.click('#los'); pg.wait_for_timeout(300)
        r['quiz'] = pg.locator('section.folie.an .wahl button').count() == 3
        pg.locator('section.folie.an .wahl button', has_text='Wolf').click(); pg.wait_for_timeout(1800)
        r['quiz_weiter'] = pg.locator('section.folie.an img.bild').count() == 1
        vorher = pg.locator('section.folie.an img.bild').get_attribute('data-name')
        box = pg.locator('#rahmen').bounding_box()
        pg.mouse.click(box['x'] + box['width'] * 0.85, box['y'] + box['height'] / 2); pg.wait_for_timeout(300)
        r['tippen'] = pg.locator('section.folie.an img.bild').get_attribute('data-name') != vorher
        pg.keyboard.press('End'); [pg.keyboard.press('ArrowRight') for _ in range(n)]; pg.wait_for_timeout(500)
        for knopf, anzahl in (('#storys', len(storys)), ('#karussell', len(feed))):
            with pg.expect_download(timeout=60000) as dl:
                pg.click(knopf)
            z = zipfile.ZipFile(io.BytesIO(pathlib.Path(dl.value.path()).read_bytes()))
            r['zip' + knopf[1:]] = len(z.namelist()) == anzahl and z.testzip() is None
        r['csp_fehler_keine'] = not csp
        r['keine_anfragen_nach_aussen'] = not raus
        ok = all(r.values()); fehler += not ok
        print(f'{name:8}', ', '.join(f'{k} {v}' for k, v in r.items()), '-> OK' if ok else '-> FEHLER')
        if not ok: print('  ', csp[:3], raus[:3])
        b.close()
sys.exit(1 if fehler else 0)
