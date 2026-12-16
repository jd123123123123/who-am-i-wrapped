"""ask.py: the prompt comes from references/prompt.<lang>.md, links stay short enough, the reply is read from the clipboard."""
import json, pathlib, sys, types, urllib.parse

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
import ask  # noqa: E402

REPLY = ('Klar! Hier ist dein Ergebnis:\n```json\n{"ki": "ChatGPT", "lang": "de", "antworten": {"film": "Interstellar", '
         '"tier": "Wolf", "stadt": "Kopenhagen", "wort": "Neuanfang",}, "gruende": {"tier": "Eigenständig, aber loyal."}}\n```\nViel Spaß!')


@pytest.mark.parametrize('lang,mode,start', [('de', 'free', 'Beantworte zehn Fragen'), ('en', 'free', 'Answer ten questions'),
                                             ('de', 'stable', 'Schätze mich'), ('en', 'stable', 'Rate me')])
def test_prompt_from_reference(lang, mode, start):
    p = ask.prompt(lang, mode)
    assert p.startswith(start) and '```' not in p and len(p) > 500


@pytest.mark.parametrize('lang', ['de', 'en'])
def test_links_carry_the_whole_prompt(lang):
    text = ask.prompt(lang)
    for ai in ('chatgpt', 'claude', 'perplexity'):
        name, url, filled = ask.link(ai, text)
        assert filled and len(url) <= ask.URL_MAX
        assert urllib.parse.unquote(url.split('q=', 1)[1]) == text
    for ai in ('gemini', 'copilot', 'grok', 'lechat', 'meta'):
        assert ask.link(ai, text)[2] is False


def test_read_saves_the_ai_json(tmp_path, monkeypatch):
    monkeypatch.setattr(ask, 'paste', lambda: REPLY)
    out = tmp_path / 'answers.json'
    ask.cmd_read(types.SimpleNamespace(out=str(out)))
    data = json.loads(out.read_text())
    assert data['antworten']['tier'] == 'Wolf' and data['gruende']['tier'] == 'Eigenständig, aber loyal.'


def test_read_refuses_other_clipboard(tmp_path, monkeypatch):
    monkeypatch.setattr(ask, 'paste', lambda: 'https://example.com')
    with pytest.raises(SystemExit):
        ask.cmd_read(types.SimpleNamespace(out=str(tmp_path / 'a.json')))
    assert not (tmp_path / 'a.json').exists()
