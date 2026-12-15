#!/usr/bin/env python3
"""Testet den Stil Film mit nachgebauter TMDB-API (keine echten Filmbilder, kein Netz):
Testbilder 16:9 mit Kreisen (Verzerrung sichtbar), dunkles Testlogo (wird hell eingefärbt).
Prüft: Schlüssel nur in localStorage und nur an api.themoviedb.org, keine anderen Hosts,
Download klappt (Leinwand nicht 'tainted'). Aufruf: python3 tools/test_film.py [ausgabe_ordner]"""
import io, json, pathlib, re, sys
from urllib.parse import urlparse, parse_qs
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
SCHLUESSEL = 'test-schluessel-123'
TOKEN = 'eyJ-test-token'
# 9 Bilder einer Blau-Familie (verschieden hell) + 4 Ausreißer + 1 Bild mit Text
BLAU = ['#9FB4F0', '#7F98E6', '#6482DC', '#4C6CD0', '#3B5BC0', '#2E4CA8', '#233C8C', '#1A2E70', '#132254']
AUSREISSER = ['#E0241B', '#F5D90A', '#1F8A4C', '#F2E8D5']
FARBEN = BLAU + AUSREISSER + ['#3B5BC0']

def testbild(i, w=1920, h=1080):
    im = Image.new('RGB', (w, h), FARBEN[i % len(FARBEN)]); d = ImageDraw.Draw(im)
    for x in range(0, w, 120): d.line([(x, 0), (x, h)], fill='#00000055', width=2)
    for y in range(0, h, 120): d.line([(0, y), (w, y)], fill='#00000055', width=2)
    r = h * 0.3; d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], outline='white', width=10)
    d.ellipse([40, 40, 240, 240], outline='white', width=8); d.text((w / 2 - 20, h / 2 - 20), str(i + 1), fill='white')
    b = io.BytesIO(); im.save(b, 'JPEG', quality=92); return b.getvalue()

def testlogo():
    im = Image.new('RGBA', (1200, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 60, 1190, 240], 40, fill=(20, 20, 30, 255)); d.ellipse([60, 90, 180, 210], fill=(0, 0, 0, 0))
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

BACKDROPS = [{'file_path': f'/test{i}.jpg', 'iso_639_1': 'en' if i == 13 else None, 'vote_average': 5 - (i * 7 % 13) * 0.1, 'width': 1920, 'height': 1080} for i in range(len(FARBEN))]
ERWARTET = {f'/test{i}.jpg' for i in range(9)}
LOGOS = [{'file_path': '/logo.png', 'iso_639_1': 'en', 'vote_average': 5, 'width': 1200, 'height': 300}]
daten = json.loads((ROOT / 'tools/daten/beispiel.json').read_text())
fehler = 0
with sync_playwright() as p:
    for engine in ['chromium', 'webkit']:
        b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
        anfragen, fremd = [], []
        def route(r):
            u = urlparse(r.request.url); anfragen.append(r.request)
            if u.netloc == 'api.themoviedb.org':
                q = parse_qs(u.query)
                ok = q.get('api_key') == [SCHLUESSEL] or r.request.headers.get('authorization') == 'Bearer ' + TOKEN
                if not ok: return r.fulfill(status=401, json={'status_code': 7})
                if u.path == '/3/search/movie': return r.fulfill(json={'results': [{'id': 1, 'title': 'Testfilm', 'release_date': '2014-11-06'}]}, headers={'access-control-allow-origin': '*'})
                if u.path == '/3/movie/1/images': return r.fulfill(json={'backdrops': BACKDROPS, 'logos': LOGOS, 'posters': []}, headers={'access-control-allow-origin': '*'})
                return r.fulfill(status=404)
            if u.netloc == 'image.tmdb.org':
                if u.path.endswith('/logo.png'): return r.fulfill(body=testlogo(), content_type='image/png', headers={'access-control-allow-origin': '*'})
                i = int(u.path.rsplit('/test', 1)[1].split('.')[0])
                return r.fulfill(body=testbild(i), content_type='image/jpeg', headers={'access-control-allow-origin': '*'})
            fremd.append(r.request.url); return r.abort()
        pg.route('http*://**/*', route)
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.click('summary >> text=JSON'); pg.fill('#json', json.dumps(daten['antworten'], ensure_ascii=False)); pg.click('#uebernehmen')
        pg.fill('#handle', daten['handle'])
        pg.click('#stil button[data-v=film]')
        key = SCHLUESSEL if engine == 'chromium' else TOKEN  # Chromium: API Key, WebKit: Read Access Token (Bearer)
        pg.fill('#schluessel', key); pg.dispatch_event('#schluessel', 'change')
        pg.click('#suchen'); pg.wait_for_selector('#status:has-text("verglichen")', timeout=20000)
        voll = pg.evaluate("window.__film.plaetze.filter(p => p && p.bild).length")
        gewaehlt = pg.evaluate("window.__film.plaetze.map(p => p && p.quelle)")
        hell = pg.evaluate("window.__film.plaetze.map(p => p && p.m ? Math.round(p.m.L) : null)")
        stimmig = set(gewaehlt) <= ERWARTET and len(set(gewaehlt)) == 8
        absteigend = all(hell[i] >= hell[i + 1] for i in range(7))
        # Klick auf Kachel 3 in der Vorschau zeigt Alternativen, Tausch klappt
        box = pg.locator('#bild').bounding_box()
        pg.mouse.click(box['x'] + box['width'] * 0.25, box['y'] + box['height'] * 0.27)
        alt = pg.locator('#funde button').count()
        gewaehlt_platz = pg.evaluate("[...document.querySelectorAll('#plaetze button')].findIndex(b => b.getAttribute('aria-pressed') === 'true')")
        vorher = gewaehlt[gewaehlt_platz]
        pg.locator('#funde button').first.click()
        for _ in range(50):
            neu = pg.evaluate(f"(window.__film.plaetze[{gewaehlt_platz}] || {{}}).quelle")
            if neu != vorher and pg.evaluate(f"!!(window.__film.plaetze[{gewaehlt_platz}] || {{}}).bild"): break
            pg.wait_for_timeout(100)
        getauscht = neu != vorher
        pg.fill('#look', '80'); pg.dispatch_event('#look', 'input')
        look = pg.evaluate("window.__poster.zustand.look")
        ls = pg.evaluate("Object.fromEntries(Object.entries(localStorage))")
        ergebnisse = []
        for fmt in ['story', 'feed']:
            pg.click(f'#format button[data-v={fmt}]')
            with pg.expect_download() as dl: pg.click('#laden')
            im = Image.open(dl.value.path()); ergebnisse.append(im.size)
            if OUT: OUT.mkdir(parents=True, exist_ok=True); im.save(OUT / f'test-film-{engine}-{fmt}.png')
        api = [a for a in anfragen if 'api.themoviedb.org' in a.url]
        schluessel_falsch = [a.url for a in anfragen if 'api.themoviedb.org' not in a.url and (key in a.url or key in str(a.headers))]
        ok = voll == 8 and stimmig and absteigend and alt > 0 and gewaehlt_platz == 2 and getauscht and look == 0.8 and ls.get('werbinich.tmdb') == key and len(ls) == 1 and not fremd and not schluessel_falsch and ergebnisse == [(2160, 3840), (2160, 2700)]
        fehler += not ok
        print(f'{engine:8} Plätze {voll}/8, stimmig {stimmig}, hell→dunkel {hell} {absteigend}, Kachel-Klick Platz {gewaehlt_platz + 1} mit {alt} Alternativen, Tausch {getauscht}, Look {look}, localStorage {list(ls)}, API-Aufrufe {len(api)}, Downloads {ergebnisse}, fremde Hosts {fremd or "keine"}, Schlüssel woanders {schluessel_falsch or "nein"} -> {"OK" if ok else "FEHLER"}')
        b.close()
    # Ohne Schlüssel: eigene Bilder hochladen (Hochformat, klein, eine kaputte Datei)
    import tempfile
    tmp = pathlib.Path(tempfile.mkdtemp())
    dateien = []
    for i, (w, h) in enumerate([(1080, 1920), (400, 300), (1920, 1080), (1200, 1200), (3000, 1000), (800, 1000), (1600, 900), (900, 1600)]):
        f = tmp / f'upload{i}.jpg'; f.write_bytes(testbild(i, w, h)); dateien.append(str(f))
    kaputt = tmp / 'kaputt.jpg'; kaputt.write_bytes(b'kein bild')
    for engine in ['chromium', 'webkit']:
        b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
        netz = []
        pg.on('request', lambda r: netz.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.click('summary >> text=JSON'); pg.fill('#json', json.dumps(daten['antworten'], ensure_ascii=False)); pg.click('#uebernehmen')
        pg.click('#stil button[data-v=film]')
        pg.set_input_files('#hochladen', [str(kaputt)])
        pg.wait_for_selector('#status:has-text("kaputt.jpg")')
        nach_kaputt = pg.evaluate("window.__film.plaetze.filter(Boolean).length")
        pg.set_input_files('#hochladen', dateien)
        pg.wait_for_function("() => true")
        for _ in range(50):
            voll = pg.evaluate("window.__film.plaetze.filter(p => p && p.bild).length")
            if voll == 8: break
            pg.wait_for_timeout(100)
        with pg.expect_download() as dl: pg.click('#laden')
        im = Image.open(dl.value.path())
        if OUT: im.save(OUT / f'test-upload-{engine}-story.png')
        ok = nach_kaputt == 0 and voll == 8 and im.size == (2160, 3840) and not netz
        fehler += not ok
        print(f'{engine:8} Upload ohne Schlüssel: kaputte Datei -> Platz frei {nach_kaputt == 0}, Plätze {voll}/8, Download {im.size}, Netz {netz or "keine"} -> {"OK" if ok else "FEHLER"}')
        b.close()

    # Kategorie-Modus: Pexels (Chromium) und Unsplash (WebKit), nachgebaut
    for engine, anb in [('chromium', 'pexels'), ('webkit', 'unsplash')]:
        b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
        anfragen, fremd, pings = [], [], []
        KEY = 'foto-key-' + anb
        def mach_route(anb, KEY):
          def route(r):
              u = urlparse(r.request.url); anfragen.append(r.request); h = r.request.headers.get('authorization', '')
              cors = {'access-control-allow-origin': '*'}
              if u.netloc == 'api.pexels.com' and anb == 'pexels':
                  if h != KEY: return r.fulfill(status=401, json={}, headers=cors)
                  return r.fulfill(json={'photos': [{'id': i, 'photographer': f'Foto Grafin {i}', 'url': f'https://www.pexels.com/photo/{i}/',
                      'src': {'medium': f'https://images.pexels.com/photos/{i}/m.jpeg', 'original': f'https://images.pexels.com/photos/{i}/o.jpeg'}} for i in range(len(FARBEN))]}, headers=cors)
              if u.netloc == 'api.unsplash.com' and anb == 'unsplash':
                  if h != 'Client-ID ' + KEY: return r.fulfill(status=401, json={}, headers=cors)
                  if u.path.startswith('/photos/') and u.path.endswith('/download'): pings.append(u.path); return r.fulfill(json={'url': 'x'}, headers=cors)
                  return r.fulfill(json={'results': [{'id': f'u{i}', 'premium': i == 3, 'plus': False, 'user': {'name': f'Foto Graf {i}'}, 'links': {'html': f'https://unsplash.com/photos/u{i}', 'download_location': f'https://api.unsplash.com/photos/u{i}/download?ixid=t'},
                      'urls': {'small': f'https://images.unsplash.com/photo-{i}?ixid=t&w=400', 'raw': f'https://images.unsplash.com/photo-{i}?ixid=t'}} for i in range(len(FARBEN))]}, headers=cors)
              if u.netloc in ('images.pexels.com', 'images.unsplash.com'):
                  i = int(u.path.split('/')[2]) if u.netloc == 'images.pexels.com' else int(u.path.split('-')[1])
                  return r.fulfill(body=testbild(i), content_type='image/jpeg', headers=cors)
              fremd.append(r.request.url); return r.abort()
          return route
        route = mach_route(anb, KEY)
        pg.route('http*://**/*', route)
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.click('summary >> text=JSON'); pg.fill('#json', json.dumps(daten['antworten'], ensure_ascii=False)); pg.click('#uebernehmen')
        pg.click('#stil button[data-v=film]'); pg.select_option('#kategorie', 'tier'); pg.select_option('#anbieter', anb)
        pg.fill('#schluessel', KEY); pg.dispatch_event('#schluessel', 'change')
        pg.click('#suchen')
        try: pg.wait_for_selector('#status:has-text("verglichen")', timeout=20000)
        except Exception: print('Status:', pg.inner_text('#status'), [a.url for a in anfragen][:5], fremd[:3]); raise
        voll = pg.evaluate("window.__film.plaetze.filter(p => p && p.bild).length")
        gewaehlt = set(pg.evaluate("window.__film.plaetze.map(p => p && p.quelle)"))
        erwartet = {f'{anb}:{"u" if anb == "unsplash" else ""}{i}' for i in list(range(9)) + [13]}  # 13 hat dieselbe Blaufarbe
        nachweise = pg.input_value('#nachweise')
        with pg.expect_download() as dl: pg.click('#laden')
        name = dl.value.suggested_filename; im = Image.open(dl.value.path())
        if OUT: im.save(OUT / f'test-{anb}-tier-story.png')
        pg.wait_for_timeout(500)
        ls = pg.evaluate("Object.fromEntries(Object.entries(localStorage))")
        api_host = 'api.pexels.com' if anb == 'pexels' else 'api.unsplash.com'
        key_woanders = [a.url for a in anfragen if api_host not in a.url and (KEY in a.url or KEY in str(a.headers))]
        premium_raus = 'unsplash:u3' not in gewaehlt
        ok = (voll == 8 and gewaehlt <= erwartet and nachweise.count('Foto: ') == 8 and name == 'wer-bin-ich-tier-story.png' and im.size == (2160, 3840)
              and ls == {'werbinich.' + anb: KEY} and not key_woanders and not fremd and (anb != 'unsplash' or (len(pings) == 8 and premium_raus)))
        fehler += not ok
        print(f'{engine:8} {anb}: Plätze {voll}/8, stimmig {gewaehlt <= erwartet}, Nachweise {nachweise.count("Foto: ")}, Datei {name}, Download-Pings {len(pings)}, Schlüssel woanders {key_woanders or "nein"}, fremde Hosts {fremd or "keine"} -> {"OK" if ok else "FEHLER"}')
        b.close()

    # Openverse ohne Schlüssel (nachgebaut): Lizenzfilter, Nachweise, Nachweiszeile im Poster
    for engine in ['chromium', 'webkit']:
        b = getattr(p, engine).launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
        fremd = []
        LZ = ['by', 'by-sa', 'cc0', 'pdm', 'by-nc', 'by']
        def ov(r):
            u = urlparse(r.request.url); cors = {'access-control-allow-origin': '*'}
            if u.netloc == 'api.openverse.org':
                if parse_qs(u.query).get('page') != ['1']: return r.fulfill(json={'results': []}, headers=cors)
                return r.fulfill(json={'results': [{'id': f'ov{i}', 'title': f'Testbild {i}', 'creator': f'Autorin {i % 3}', 'license': LZ[i % len(LZ)], 'license_version': '4.0',
                    'license_url': 'https://creativecommons.org/licenses/by/4.0/', 'foreign_landing_url': f'https://commons.wikimedia.org/wiki/File:T{i}.jpg', 'mature': False,
                    'width': 2400, 'height': 1600, 'url': f'https://upload.wikimedia.org/wikipedia/commons/a/ab/T{i}.jpg'} for i in range(len(FARBEN))]}, headers=cors)
            if u.netloc == 'upload.wikimedia.org':
                i = int(re.search(r'T(\d+)\.jpg$', u.path).group(1))
                return r.fulfill(body=testbild(i), content_type='image/jpeg', headers=cors)
            fremd.append(r.request.url); return r.abort()
        pg.route('http*://**/*', ov)
        pg.goto((ROOT / 'poster.html').as_uri()); pg.wait_for_selector('html[data-bereit="1"]')
        pg.click('summary >> text=JSON'); pg.fill('#json', json.dumps(daten['antworten'], ensure_ascii=False)); pg.click('#uebernehmen')
        pg.click('#stil button[data-v=film]'); pg.select_option('#kategorie', 'wetter')
        key_box = pg.is_hidden('#schluesselBox')
        pg.click('#suchen'); pg.wait_for_selector('#status:has-text("verglichen")', timeout=20000)
        gewaehlt = pg.evaluate("window.__film.plaetze.map(p => p && p.quelle)")
        nc_raus = not any(q and int(q.rsplit('ov', 1)[1]) % len(LZ) == 4 for q in gewaehlt)
        zeile = pg.evaluate("window.__nachweisZeile()")
        nachweise = pg.input_value('#nachweise')
        with pg.expect_download() as dl: pg.click('#laden')
        im = Image.open(dl.value.path())
        if OUT: im.save(OUT / f'test-openverse-wetter-{engine}.png')
        ok = key_box and len([g for g in gewaehlt if g]) == 8 and nc_raus and zeile.startswith('Fotos: ') and nachweise.count('„Testbild') == 8 and not fremd and im.size == (2160, 3840)
        fehler += not ok
        print(f'{engine:8} openverse: ohne Schlüssel {key_box}, Plätze {len([g for g in gewaehlt if g])}/8, NC ausgeschlossen {nc_raus}, Zeile „{zeile[:60]}…“, fremde Hosts {fremd or "keine"} -> {"OK" if ok else "FEHLER"}')
        b.close()
sys.exit(1 if fehler else 0)
