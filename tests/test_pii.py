"""Personal data never reaches a poster, the caption, quotes.txt, report.json or story.html: e-mail addresses,
phone numbers, API keys, IBANs and card numbers are found by pattern, masked in every message and removed
before rendering. Years, prices, dates and film titles are not personal data."""
import json, pathlib, sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
import answers as A, go, series  # noqa: E402

EMAIL, PHONE, KEY = 'max.muster@example.org', '+49 151 23456789', 'sk-proj-AbCdEfGhIjKlMnOpQrStUv123456'
CARD, IBAN = '4111 1111 1111 1111', 'DE89 3704 0044 0532 0130 00'


@pytest.mark.parametrize('text,kind', [
    (f'Schreib mir an {EMAIL}', 'e-mail'), (f'Ruf an: {PHONE}', 'phone number'), ('Tel 030/12345678', 'phone number'),
    ('0151 2345678', 'phone number'), (f'Mein Key ist {KEY}', 'API key'), ('ghp_' + 'a1' * 18, 'API key'),
    ('AKIAABCDEFGHIJKLMNOP', 'API key'), (f'Karte {CARD}', 'card number'), (f'Bezahlt mit {CARD}.', 'card number'), (f'IBAN {IBAN}', 'IBAN')])
def test_finds_personal_data(text, kind):
    assert [k for k, _ in A.pii(text)] == [kind]


@pytest.mark.parametrize('text', [
    'Interstellar (2014) lief 169 Minuten', '2001: A Space Odyssey', 'Im März 2024 hast du 3.500 € gespart',
    'Am 14.12.2026 um 09:30', 'Postleitzahl 10115 Berlin', '1.000.000 Menschen', 'Song 22 von 1989',
    '4111 1111 1111 1112', '@theirhandle', 'Midnight City'])
def test_no_false_alarm(text):
    assert A.pii(text) == []


def test_mask_never_shows_the_value():
    m = A.mask(EMAIL)
    assert m.startswith('ma') and m.endswith('rg') and 'muster' not in m


DATA = {'lang': 'de', 'ki': 'ChatGPT',
        'answers': {'film': 'Interstellar', 'animal': 'Wolf', 'word': 'Aufbruch'},
        'reasons': {'film': f'Du hast mir {EMAIL} für die Kinokarten gegeben.', 'animal': 'Eigenständig, aber loyal.'},
        'explanations': {'animal': f'Du hast oft nach Wölfen gefragt, einmal mit deinem Key {KEY}.'},
        'moments': {'film': 'Im März hast du nach Sternen gefragt.', 'word': f'Du hast {PHONE} genannt.',
                    'animal': f'Bezahlt mit {CARD}.'}}


def _render(tmp_path, quotes_ok=None):
    spec = tmp_path / 'series.json'
    spec.write_text(json.dumps({'answers': DATA, 'formats': ['feed', 'story'], 'quotes_ok': quotes_ok or []}))
    out = tmp_path / 'out'
    held = series.main([str(spec), '--out', str(out), '--quiet'])
    return out, held


def test_render_removes_personal_data_everywhere(tmp_path, capsys):
    out, held = _render(tmp_path, quotes_ok=['word', 'animal'])  # approving the category does not unlock personal data
    printed = capsys.readouterr().out
    files = {f: (out / f).read_text(encoding='utf-8') for f in ('caption.txt', 'quotes.txt', 'report.json', 'story.html')}
    for name, text in [*files.items(), ('stdout', printed)]:
        for value in (EMAIL, PHONE, KEY, CARD, '23456789', 'AbCdEfGhIjKl'):
            assert value not in text, (name, value)
    rep = json.loads(files['report.json'])
    kinds = {(e['field'], e['category'], e['kind']) for e in rep['_personal_data_removed']}
    assert kinds == {('reasons', 'film', 'e-mail'), ('explanations', 'animal', 'API key'),
                     ('moments', 'word', 'phone number'), ('moments', 'animal', 'card number')}
    assert 'personal data removed from reasons/film: e-mail' in printed
    assert 'Im März hast du nach Sternen gefragt.' in files['quotes.txt']  # clean quotes stay
    assert held == []  # blocked, not "held back for approval"
    assert (out / 'feed' / '01-film.jpg').exists()


def test_go_summary_tells_the_agent(tmp_path):
    out, _ = _render(tmp_path)
    text = '\n'.join(go.summary(out, 'answers.json', [], [], 1000))
    assert '! personal data removed before rendering' in text and 'reasons/film e-mail' in text
    assert EMAIL not in text


def test_plan_quotes_are_redacted():
    lines = go.quotes_block(DATA, ['word'], 'de')
    word = next(l for l in lines if l.strip().startswith('word'))
    assert 'BLOCKED, personal data (phone number)' in word and PHONE not in word
