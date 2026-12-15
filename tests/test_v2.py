"""Tests for v2: tolerant parser (Python and JavaScript on the same fixtures), explanation and quote,
privacy switch, AI name, summary slide, stable mode (catalogue, parity, determinism, stability).
Run: python -m pytest tests"""
import json, pathlib, random, shutil, subprocess, sys
import pytest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import answers, poster, series, stable  # noqa: E402

FIX = ROOT / 'tests' / 'fixtures' / 'parse'
DEMO2 = json.loads((ROOT / 'examples' / 'demo-v2.json').read_text())
PHOTO = ROOT / 'tests' / 'fixtures' / 'wolf.jpg'
NODE = shutil.which('node')
CATALOG = SCRIPTS.parent / 'assets' / 'katalog' / 'v1'
needs_node = pytest.mark.skipif(not NODE, reason='node not installed')
needs_catalog = pytest.mark.skipif(not (CATALOG / 'manifest.json').exists(), reason='catalogue not built')


def js(job):
    out = subprocess.run([NODE, str(ROOT / 'tests' / 'js_run.js')], input=json.dumps(job), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def expected(name):
    e = json.loads((FIX / f'{name}.json').read_text())
    e.setdefault('handle', '')
    return e


def compare(got, want):
    for k, v in want.items():
        assert got[k] == v, (k, got[k], v)


CASES = sorted(p.stem for p in FIX.glob('*.txt'))


# ---------- parser ----------

@pytest.mark.parametrize('name', CASES)
def test_parser_python(name):
    compare(answers.parse((FIX / f'{name}.txt').read_text()), expected(name))


@needs_node
def test_parser_javascript_same_fixtures():
    got = js({'op': 'parse', 'inputs': [(FIX / f'{n}.txt').read_text() for n in CASES]})
    for n, g in zip(CASES, got):
        compare(g, expected(n))


def test_old_formats_still_work():
    old = json.loads((ROOT / 'examples' / 'demo.json').read_text())
    a, r = poster.normalise(old)
    assert a['animal'] == 'Wolf' and r['animal'].startswith('Independent')
    flat = {'film': 'Interstellar', 'tier': 'Wolf', 'gruende': {'tier': 'x'}}  # PROMPT.md 1.x, failed before v2
    assert poster.normalise(flat) == ({'film': 'Interstellar', 'animal': 'Wolf'}, {'animal': 'x'})


# ---------- quotes and privacy ----------

def test_quotes_are_cut_to_20_words():
    long = ' '.join(f'w{i}' for i in range(30))
    s = answers.shorten(long)
    assert len(s.replace(' …', '').split()) == 20 and s.endswith('…')
    assert answers.shorten('kurz und gut') == 'kurz und gut'


def test_warning_list():
    assert answers.sensitive('Du hast nach deinem Gehalt gefragt') == ['gehalt']
    assert answers.sensitive('You asked about your therapist') == ['therap']
    assert answers.sensitive('Du hast nach Reisezielen am Meer gefragt') == []


@needs_node
def test_shorten_and_warnings_same_in_javascript():
    texts = [' '.join(f'w{i}' for i in range(30)), 'kurz.', 'Du hast nach deinem Gehalt und deiner Freundin gefragt', 'Meer und Berge']
    assert js({'op': 'shorten', 'inputs': texts}) == [answers.shorten(t) for t in texts]
    assert js({'op': 'sensitive', 'inputs': texts}) == [answers.sensitive(t) for t in texts]


@pytest.mark.parametrize('fmt', ['feed', 'story'])
def test_quotes_off_equals_no_quotes(fmt):
    no_moments = dict(DEMO2, moments={})
    a = poster.render(DEMO2, 'animal', PHOTO, 'Photo: x', fmt, scale=1, quotes=False)
    b = poster.render(no_moments, 'animal', PHOTO, 'Photo: x', fmt, scale=1)
    assert a.tobytes() == b.tobytes()
    c = poster.render(DEMO2, 'animal', PHOTO, 'Photo: x', fmt, scale=1)
    assert a.tobytes() != c.tobytes()  # and the quote does show when it is on


def test_story_has_explanation_feed_stays_calm():
    rs, rf = {}, {}
    poster.render(DEMO2, 'animal', PHOTO, '', 'story', scale=1, report=rs)
    poster.render(DEMO2, 'animal', PHOTO, '', 'feed', scale=1, report=rf)
    assert 'explanation' in rs['texts'] and 'moment' in rs['texts']
    assert 'explanation' not in rf['texts'] and 'moment' in rf['texts']


def test_ai_name_on_poster_and_long_name_fits():
    for ki in ('Claude', 'Microsoft Copilot', 'Le Chat'):
        d = dict(DEMO2, ki=ki)
        lab = f"MY WORD FOR 2026 {poster.LABELS['en']['suffix'].format(ki=ki.upper())}"
        f = poster.fit(lab, 'Archivo-CondensedSemiBold', 900 * 2, 30 * 2, 16 * 2, 0.2)
        assert poster.width(lab, f, 0.2) <= 900 * 2 and f.size >= 16 * 2
        poster.render(d, 'word', None, '', 'story', scale=1)
    assert answers.ki_name(answers.parse({'answers': {'film': 'x'}})) == 'ChatGPT'  # default stays as before


def test_summary_slide_reasons_without_quotes():
    rep = {}
    poster.render_summary(DEMO2, 'feed', 1, None, True, None, rep)
    assert rep['rows'].count('moment') == 10
    rep = {}
    poster.render_summary(DEMO2, 'feed', 1, None, False, None, rep)
    assert rep['rows'].count('reason') == 10 and 'moment' not in rep['rows']


def _series(tmp_path, data, *flags, spec_extra=None):
    spec = tmp_path / 'series.json'
    spec.write_text(json.dumps({'answers': data, **(spec_extra or {})}))
    out = tmp_path / 'out'
    series.main([str(spec), '--out', str(out), *flags])
    return out


def test_series_v2_end_to_end(tmp_path):
    out = _series(tmp_path, DEMO2)
    feed = sorted(p.name for p in (out / 'feed').iterdir())
    assert feed[0] == '00-cover.jpg' and feed[-1] == '11-summary.jpg' and len(feed) == 12
    cap = (out / 'caption.txt').read_text()
    assert cap.startswith('I asked Claude who I am') and 'ask Claude' in cap
    assert 'harbour walks' in (out / 'quotes.txt').read_text()


def test_no_quotes_reaches_every_output(tmp_path):
    out = _series(tmp_path, DEMO2, '--no-quotes')
    text = (out / 'caption.txt').read_text() + (out / 'report.json').read_text() + (out / 'quotes.txt').read_text()
    for m in DEMO2['moments'].values():
        assert m[:25] not in text


def test_flagged_quote_is_held_back_unless_approved(tmp_path):
    d = json.loads(json.dumps(DEMO2)); d['moments']['city'] = 'You asked which street to move to with your girlfriend.'
    out = _series(tmp_path, d, '--check-quotes')
    assert not (out / 'feed').exists()  # --check-quotes renders nothing
    use, lines = series.quote_check(d, {}, True, 'en')
    assert 'city' not in use and any('NICHT GEZEIGT' in l for l in lines)
    use, _ = series.quote_check(d, {'quotes_ok': ['city']}, True, 'en')
    assert 'city' in use


def test_too_much_text_moves_to_a_why_frame(tmp_path):
    d = json.loads((ROOT / 'tools' / 'daten' / 'grenzfall-v2.json').read_text())
    out = _series(tmp_path, d, spec_extra={'formats': ['story'], 'order': ['film']})
    names = sorted(p.name for p in (out / 'story').iterdir())
    assert names == ['01-film-why.jpg', '01-film.jpg']
    rep = json.loads((out / 'report.json').read_text())
    assert rep['story/01-film-why.jpg']['overflow'] is False


# ---------- stable mode ----------

PROFILE_TEXT = '''Hier ist dein Profil:
```json
{"ki": "Claude", "profil": {"neugier": {"wert": 5, "beleg": "Fragt viel."}, "tempo": {"wert": 4, "beleg": ""},
 "energie": 4, "Kopf ↔ Gefühl": {"score": "3"}, "gesellig": {"wert": 2}, "risiko": {"wert": 4},
 "waerme": {"wert": 2}, "spontan": {"wert": 3}, "urban": {"wert": 4}, "humor": {"wert": 3.6}}}
```'''


def test_profile_parser_and_median():
    p = stable.parse_profile(PROFILE_TEXT)
    assert p['neugier'] == {'wert': 5, 'beleg': 'Fragt viel.'} and p['energie']['wert'] == 4 and p['humor']['wert'] == 4
    en = stable.parse_profile({'profile': {'curiosity': {'score': 2, 'evidence': 'x'}, 'playfulness': 9}})
    assert en == {'neugier': {'wert': 2, 'beleg': 'x'}, 'humor': {'wert': 5, 'beleg': ''}}
    m = stable.median_profile([{'neugier': {'wert': 2, 'beleg': 'a'}}, {'neugier': {'wert': 5, 'beleg': 'b'}}, {'neugier': {'wert': 3, 'beleg': 'c'}}])
    assert m['neugier']['wert'] == 3 and m['neugier']['beleg'] == 'c'
    m2 = stable.median_profile([{'tempo': {'wert': 2, 'beleg': ''}}, {'tempo': {'wert': 4, 'beleg': ''}}])
    assert m2['tempo']['wert'] == 2  # even count: the lower median


@needs_node
def test_profile_parser_same_in_javascript():
    texts = [PROFILE_TEXT, json.dumps({'profile': {'curiosity': {'score': 2, 'evidence': 'x'}, 'playfulness': 9, 'pace': 2.5, 'risk': 3.5}})]
    assert js({'op': 'profile', 'inputs': texts}) == [stable.parse_profile(t) for t in texts]


@needs_catalog
def test_catalog_hashes_and_sizes():
    cat = stable.load_catalog()  # raises if a file does not match its sha256
    assert set(cat['kategorien']) == set(stable.CATEGORIES)
    for c, data in cat['kategorien'].items():
        ids = [e[0] for e in data['eintraege']]
        assert len(ids) == len(set(ids)), c
        assert all(len(e[3]) == 5 and set(e[3]) <= set('12345') for e in data['eintraege'])
        if c in ('film', 'song', 'city', 'colour', 'drink', 'animal'):  # no hand lists: order = popularity first
            priors = [e[4] for e in data['eintraege']]
            assert priors == sorted(priors, reverse=True), c  # the index is the tie-break


@needs_catalog
@needs_node
def test_python_and_javascript_pick_the_same_1000_times():
    cat = stable.load_catalog()
    rnd = random.Random(7)
    profiles = [{k: rnd.randint(1, 5) for k in stable.TRAIT_KEYS} for _ in range(1000)]
    prev = [None] * 500 + [stable.result(cat, {k: rnd.randint(1, 5) for k in stable.TRAIT_KEYS}) for _ in range(500)]
    prev = [None if p is None else {c: {'archetyp': r['archetyp'], 'id': r['id']} for c, r in p.items()} for p in prev]
    py = [stable.result(cat, v, 'de', pv) for v, pv in zip(profiles, prev)]
    got = js({'op': 'result', 'katalog': str(CATALOG), 'profiles': profiles, 'prev': prev, 'lang': 'de'})
    assert got == py


@needs_catalog
def test_same_profile_same_bytes(tmp_path):
    prof = tmp_path / 'a.json'; prof.write_text(PROFILE_TEXT)
    for run in ('1', '2'):
        stable.main([str(prof), '--out', str(tmp_path / f'answers{run}.json'), '--profile-out', str(tmp_path / f'profil{run}.json')])
    assert (tmp_path / 'answers1.json').read_bytes() == (tmp_path / 'answers2.json').read_bytes()
    data = json.loads((tmp_path / 'answers1.json').read_text())
    a = poster.render(data, 'film', None, '', 'feed', scale=1)
    b = poster.render(json.loads((tmp_path / 'answers2.json').read_text()), 'film', None, '', 'feed', scale=1)
    assert a.tobytes() == b.tobytes()
    assert data['katalog'] == stable.load_catalog()['kennung'] and data['modus'] == 'stabil'


@needs_catalog
def test_frozen_profile_wins_and_diff_explains(tmp_path, capsys):
    p1 = tmp_path / 'a.json'; p1.write_text(PROFILE_TEXT)
    stable.main([str(p1), '--out', str(tmp_path / 'ans.json'), '--profile-out', str(tmp_path / 'profil.json')])
    first = json.loads((tmp_path / 'ans.json').read_text())
    capsys.readouterr()
    stable.main([str(p1), '--frozen', str(tmp_path / 'profil.json'), '--out', str(tmp_path / 'ans2.json'), '--profile-out', str(tmp_path / 'p2.json')])
    assert 'Gleiches Profil = gleiches Ergebnis.' in capsys.readouterr().out
    changed = json.loads(json.dumps(stable.parse_profile(PROFILE_TEXT))); changed['neugier']['wert'] = 1; changed['risiko']['wert'] = 1
    p2 = tmp_path / 'b.json'; p2.write_text(json.dumps({'profil': changed}))
    stable.main([str(p2), '--frozen', str(tmp_path / 'profil.json'), '--out', str(tmp_path / 'ans3.json'), '--profile-out', str(tmp_path / 'p3.json')])
    out = capsys.readouterr().out
    assert 'Neugier ist von 5 auf 1 gesunken' in out and 'eingefrorene Profil bleibt' in out
    assert json.loads((tmp_path / 'ans3.json').read_text())['antworten'] == first['antworten']


@needs_catalog
@needs_node
def test_diff_text_same_in_javascript():
    cat = stable.load_catalog()
    a = {k: 3 for k in stable.TRAIT_KEYS}; b = dict(a, neugier=5, waerme=1)
    ra = {c: {'archetyp': r['archetyp'], 'id': r['id'], 'name': r['name']} for c, r in stable.result(cat, a).items()}
    assert js({'op': 'diff', 'katalog': str(CATALOG), 'pairs': [[a, b, ra]], 'lang': 'de'}) == [stable.diff(cat, a, b, ra)]


@needs_catalog
def test_stability_report_is_measured():
    rep = stable.measure(stable.load_catalog(), runs=200, seed=3)
    for c, r in rep['kategorien'].items():
        for k, v in r.items():
            if k.endswith(('_archetyp', '_eintrag')): assert 0 <= v <= 1
        # hysteresis never makes it less stable
        assert r['relevant_mit_hysterese_eintrag'] >= r['relevant_ohne_hysterese_eintrag']
