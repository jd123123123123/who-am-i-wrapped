#!/usr/bin/env python3
"""web/ („Ein Prompt, ein Link“) in Chromium und WebKit mit Handy-Viewport:
Link -> Poster, abgeschnittener Link -> klare Meldung, Stabil-Link -> dieselben Antworten wie stable.py,
Teilen ohne Web Share -> ZIP, Vergleichsansicht, Einfügen-Fallback, CSP-Verstöße = 0, keine fremden Hosts.
Fotos und die Commons-Suche werden lokal nachgebaut (kein Netz nötig).
Aufruf: python3 tools/test_web.py [ausgabe-ordner]"""
import functools, http.server, io, json, pathlib, sys, threading, urllib.parse, zipfile
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / 'web'
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
import stable  # noqa: E402

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'work' / 'test-web'); OUT.mkdir(parents=True, exist_ok=True)
FOTO = (ROOT / 'tests' / 'fixtures' / 'wolf.jpg').read_bytes()


class Leise(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Leise, directory=str(WEB)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/'
q = urllib.parse.quote
FREI = (BASE + '#v=1&ki=Claude&l=de&fi=Interstellar&ti=Wolf&we=' + q('Sommergewitter') + '&fa=' + q('Elektroblau') +
        '&du=Zedernholz&st=Kopenhagen&so=' + q('Midnight City') + '&ja=' + q('Frühling') + '&ge=Espresso&wo=Neuanfang' +
        '&gfi=' + q('Du denkst groß und schaust über den Horizont.') + '&gti=' + q('Eigenständig, aber loyal.') + '&ende=1')
PROFIL = '4342253432'
STABIL = BASE + '#v=1&ki=Gemini&l=en&p=' + PROFIL + '&ende=1'
FREUND = BASE + '#v=1&ki=ChatGPT&l=de&fi=Interstellar&ti=Fuchs&we=Nebel&fa=Salbeigr%C3%BCn&du=Zedernholz&st=Lissabon&so=Dreams&ja=Herbst&ge=Tee&wo=Ruhe&ende=1'
MEHR = '{"momente": {"film": "Du hast gefragt, wie lange ein Flug zum Saturn dauert.", "stadt": "Du hast nach deinem Gehalt in Kopenhagen gefragt."}, "erklaerungen": {"film": "Du fragst oft nach dem Weltall. Du liest gern lange Texte."}}'


def lauf(typ):
    p = sync_playwright().start()
    b = getattr(p, typ).launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=(typ == 'chromium'), has_touch=True,
                        accept_downloads=True, locale='de-DE')
    hosts, csp = set(), []

    def netz(route):
        u = urllib.parse.urlparse(route.request.url); hosts.add(u.hostname)
        if u.hostname == 'upload.wikimedia.org':
            return route.fulfill(status=200, body=FOTO, headers={'Content-Type': 'image/jpeg', 'Access-Control-Allow-Origin': '*'})
        if u.hostname == 'commons.wikimedia.org':
            seite = {'pages': {'1': {'index': 1, 'imageinfo': [{'thumburl': 'https://upload.wikimedia.org/x/1280px-Test.jpg', 'width': 3000, 'height': 2000,
                     'descriptionurl': 'https://commons.wikimedia.org/wiki/File:Test.jpg',
                     'extmetadata': {'LicenseShortName': {'value': 'CC BY-SA 4.0'}, 'Artist': {'value': '<a href="x">Testautorin</a><script>x</script>'}}}]}}}
            return route.fulfill(status=200, body=json.dumps({'query': seite}), headers={'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'})
        if u.hostname == '127.0.0.1': return route.continue_()
        return route.abort()
    ctx.route('**/*', netz)
    # Web Share steuerbar machen: window.__teilenAn = true -> canShare/share nachgebaut, sonst gibt es kein Teilen von Dateien
    ctx.add_init_script('''(() => {
      window.__geteilt = null;
      Object.defineProperty(navigator, 'canShare', { configurable: true, get: () => window.__teilenAn ? (d => !!(d && d.files && d.files.length)) : undefined });
      Object.defineProperty(navigator, 'share', { configurable: true, get: () => window.__teilenAn ? (async d => { window.__geteilt = { n: d.files.length, typ: d.files[0].type, text: d.text }; }) : undefined });
    })();''')
    pg = ctx.new_page()
    pg.on('console', lambda m: csp.append(m.text) if 'Content Security Policy' in m.text or 'Refused' in m.text else None)
    pg.on('pageerror', lambda e: csp.append('Fehler: ' + str(e)))
    erg = {}

    def bild(ziel, pfad, **kw):
        # WebKit: Playwrights Screenshot setzt selbst ein Stylesheet ein, das unsere CSP (richtig) ablehnt.
        # Diese Meldungen kommen vom Testwerkzeug, nicht von der Seite, und werden hier herausgenommen.
        n = len(csp); ziel.screenshot(path=pfad, caret='initial', **kw); pg.wait_for_timeout(150)
        csp[n:] = [m for m in csp[n:] if 'Refused to apply a stylesheet' not in m]

    # 1) Link -> Poster
    pg.goto(FREI); pg.wait_for_selector('html[data-poster]', timeout=30000)
    erg['link_poster'] = pg.get_attribute('html', 'data-poster') == '10'
    bild(pg, str(OUT / f'{typ}-1-link.png'))
    # Mehr Text: Zitate mit Warnliste
    pg.click('#mehrBox summary'); pg.fill('#mehrText', MEHR); pg.click('#mehrUebernehmen'); pg.wait_for_timeout(1500)
    haken = pg.eval_on_selector_all('#zitatListe input', 'els => els.map(e => e.checked)')
    erg['zitate_warnliste'] = haken == [True, False]
    erg['mehr_text_rendert'] = pg.get_attribute('html', 'data-poster') in ('10', '11')
    # Feed + ZIP (headless hat kein Teilen von Dateien -> ZIP)
    pg.click('#format button[data-v=feed]'); pg.wait_for_selector('html[data-poster="11"]', timeout=30000)
    erg['feed_mit_schluss'] = pg.get_attribute('html', 'data-poster') == '11'
    with pg.expect_download(timeout=30000) as dl:
        pg.click('#teilen')
    pg.evaluate('window.__teilenAn = true'); pg.click('#teilen'); pg.wait_for_timeout(2500)
    g = pg.evaluate('window.__geteilt')
    erg['web_share_dateien'] = bool(g) and g['n'] == 11 and g['typ'] == 'image/jpeg' and 'Claude' in g['text']
    pg.evaluate('window.__teilenAn = false')
    z = zipfile.ZipFile(io.BytesIO(pathlib.Path(dl.value.path()).read_bytes()))
    namen = z.namelist()
    erg['zip'] = len(namen) == 11 and z.testzip() is None and namen[-1].endswith('11-summary.jpg')
    # Kuratierte Fotos tragen ihren Nachweis. Solange web/fotos.json leer ist, hat die Caption keine Fotos und keinen Nachweis.
    kuratiert = any(json.loads((WEB / 'fotos.json').read_text()).get(k) for k in ('kategorien', 'standard'))
    erg['caption_nachweis'] = ('wikimedia' in pg.input_value('#caption').lower()) if kuratiert else True
    # 2) Fotos suchen (freier Modus): nachgebaute Commons-Antwort, HTML im Autor wird zu Text
    pg.click('#suchen'); pg.wait_for_timeout(3000)
    cap = pg.input_value('#caption')
    erg['suche_nachweis'] = 'Testautorin' in cap and '<' not in cap
    # 3) abgeschnittener Link
    pg.goto(FREI[:len(FREI) // 2]); pg.wait_for_selector('html[data-link-fehler]', timeout=10000)
    erg['abgeschnitten'] = 'abgeschnitten' in pg.inner_text('#linkMeldung') and pg.is_hidden('#posterBereich')
    # 4) Stabil-Link -> wie Python
    pg.goto('about:blank'); pg.goto(STABIL); pg.wait_for_selector('html[data-poster]', timeout=30000)
    kat = stable.load_catalog()
    py = stable.result(kat, dict(zip(['neugier', 'tempo', 'energie', 'gefuehl', 'gesellig', 'risiko', 'waerme', 'spontan', 'urban', 'humor'], map(int, PROFIL))), 'en')
    labels = pg.eval_on_selector_all('#streifen canvas', 'els => els.map(e => e.getAttribute("aria-label"))')
    erg['stabil_wie_python'] = all(any(l.endswith(': ' + r['name']) for l in labels) for r in py.values())
    erg['stabil_englisch'] = 'Who am I' in pg.title()
    bild(pg.locator('#streifen canvas').first, str(OUT / f'{typ}-2-stabil-poster.png'))
    # 5) Vergleich
    pg.fill('#freundLink', FREUND); pg.click('#vergleichen'); pg.wait_for_selector('html[data-vergleich]', timeout=30000)
    erg['vergleich'] = pg.is_visible('#vergleichTabelle') and pg.get_attribute('html', 'data-vergleich') is not None
    bild(pg, str(OUT / f'{typ}-3-vergleich.png'), full_page=True)
    # Vergleich zweier freier Links direkt aus der Adresse
    a = FREI[len(BASE):]; f = FREUND[len(BASE):]
    pg.goto('about:blank'); pg.goto(BASE + '#vs=1&a=' + q(a, safe='') + '&b=' + q(f, safe='') + '&ende=1')
    pg.wait_for_selector('html[data-vergleich]', timeout=30000)
    erg['vergleich_gemeinsam'] = pg.get_attribute('html', 'data-vergleich') == '2'  # Interstellar, Zedernholz
    # 6) Einfügen-Fallback: ganze KI-Antwort mit Text drumherum
    pg.goto('about:blank'); pg.goto(BASE)
    pg.click('#einfuegenBox summary')
    pg.fill('#antwortText', 'Klar! Hier ist dein Link: ' + FREI + '\n\nUnd mehr:\n```json\n' + MEHR + '\n```')
    pg.click('#antwortUebernehmen'); pg.wait_for_selector('html[data-poster]', timeout=30000)
    erg['einfuegen'] = pg.get_attribute('html', 'data-poster') in ('10', '11') and pg.is_visible('#zitatBox')
    # 7) XSS-Probe: Wert mit HTML bleibt Text
    pg.goto('about:blank'); pg.goto(BASE + '#v=1&ki=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E&l=de&fi=%3Cb%3EX%3C%2Fb%3E&ende=1')
    pg.wait_for_selector('html[data-poster]', timeout=30000)
    erg['kein_html'] = pg.locator('#streifen img, #caption b').count() == 0 and '<img' in pg.input_value('#caption')
    erg['csp_verstoesse'] = len(csp) == 0
    erg['nur_erlaubte_hosts'] = hosts <= {'127.0.0.1', 'upload.wikimedia.org', 'commons.wikimedia.org'}
    b.close(); p.stop()
    ok = all(erg.values())
    print(f'{typ:8}', ', '.join(f'{k} {v}' for k, v in erg.items()), (('CSP/Fehler: ' + ' | '.join(csp[:3])) if csp else ''), '->', 'OK' if ok else 'FEHLER')
    return ok


if __name__ == '__main__':
    r = [lauf(t) for t in ('chromium', 'webkit')]
    srv.shutdown()
    sys.exit(0 if all(r) else 1)
