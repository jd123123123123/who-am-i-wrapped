"""go.py tells the agent the next step: quotes in the plan, a short check list after rendering, the exact
commands with absolute script paths. series.py --quiet prints no file list and returns held-back quotes."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import go, series  # noqa: E402

DATA = {'lang': 'en', 'ki': 'Claude',
        'answers': {'film': 'Interstellar', 'animal': 'Wolf', 'city': 'Lisbon'},
        'reasons': {'film': 'Big questions.', 'animal': 'Loyal.'},
        'moments': {'film': 'In March you asked about the stars.', 'city': 'You told me your street address twice.'}}


def test_quotes_block_marks_held_back():
    lines = go.quotes_block(DATA, [], 'en')
    assert any('film' in l and 'stars' in l for l in lines)
    assert any('city' in l and 'NICHT GEZEIGT' in l for l in lines)
    assert not any('NICHT GEZEIGT' in l for l in go.quotes_block(DATA, ['city'], 'en') if 'city' in l)


def test_series_quiet_returns_held(tmp_path, capsys):
    spec = tmp_path / 'series.json'; spec.write_text(json.dumps({'answers': DATA, 'formats': ['feed']}))
    held = series.main([str(spec), '--out', str(tmp_path / 'out'), '--quiet', '--no-html'])
    assert held == ['city']
    out = capsys.readouterr().out
    assert 'feed/01-film.jpg' not in out  # no file list in quiet mode


def test_summary_names_fixes_and_commands(tmp_path):
    out = tmp_path / 'posters'; out.mkdir()
    (out / 'report.json').write_text(json.dumps({'story/02-animal.jpg': {'upscale': 1.6, 'warnings': ['photo enlarged 1.6x: use a larger photo']},
                                                 'feed/03-city.jpg': {'warnings': ['no photo']}}))
    lines = go.summary(out, 'answers.json', ['city'], ['city'], 1139)
    text = '\n'.join(lines)
    assert lines[0].startswith('NEXT: Read') and '1139 image tokens' in lines[0]
    assert 'soft (enlarged > 1.25x): animal' in text and '! no photo' in text
    assert f'python3 "{SCRIPTS / "go.py"}" answers.json --out {out} --keep' in text
    assert 'reasons you still have to write: city' in text and 'held back: city' in text
    assert text.splitlines()[-1].startswith('HAND OVER:')
