"""Offline tests for the skill scripts. Run: python -m pytest tests"""
import json, pathlib, subprocess, sys
import pytest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import poster, find_photo, series  # noqa: E402

DEMO = json.loads((ROOT / 'examples' / 'demo.json').read_text())
PHOTO = ROOT / 'tests' / 'fixtures' / 'wolf.jpg'


@pytest.mark.parametrize('fmt,size', [('feed', (2160, 2700)), ('story', (2160, 3840))])
def test_sizes(fmt, size):
    assert poster.render(DEMO, 'animal', PHOTO, 'Photo: test', fmt).size == size


@pytest.mark.parametrize('cat', poster.KEYS)
def test_every_category_renders(cat):
    img = poster.render(DEMO, cat, None, '', 'feed', scale=1)
    assert img.size == (1080, 1350)


def test_photo_fills_the_top():
    red = ROOT / 'tests' / '_red.jpg'
    Image.new('RGB', (1600, 1000), (210, 30, 30)).save(red)
    try:
        img = poster.render(DEMO, 'animal', red, '', 'feed', scale=1)
        r, g, b = img.getpixel((540, 420))  # upper middle: photo, barely darkened
        assert r > 150 and g < 70
        r2, g2, b2 = img.getpixel((40, 1330))  # bottom edge: darkened for text
        assert r2 < 60
    finally:
        red.unlink()


def test_german_keys_and_labels():
    de = {'antworten': {'film': 'Amélie', 'tier': 'Fischotter', 'wetter': 'Nieselregen', 'farbe': 'Salbeigrün',
                        'duft': 'Feigenblatt', 'stadt': 'Lissabon', 'song': 'Dreams', 'jahreszeit': 'Spätsommer',
                        'getraenk': 'Weißweinschorle', 'wort': 'Durchatmen'},
          'gruende': {'tier': 'Verspielt und neugierig.'}, 'jahr': 2026}
    answers, reasons = poster.normalise(de)
    assert answers['animal'] == 'Fischotter' and answers['drink'] == 'Weißweinschorle'
    assert reasons['animal'] == 'Verspielt und neugierig.'
    poster.render(de, 'tier', None, '', 'story', scale=1)


def test_very_long_answers_still_fit():
    long = json.loads(json.dumps(DEMO))
    long['answers']['film'] = 'The Curious Case of Benjamin Button Extended Edition'
    long['reasons']['film'] = 'A sentence that goes on for quite a while, much longer than the fifteen words the prompt asks for, to test wrapping.'
    poster.render(long, 'film', None, 'Photo: someone with a very long name indeed, CC BY-SA 4.0, Wikimedia Commons', 'feed', scale=1)


def test_cli_writes_both_formats(tmp_path):
    out = subprocess.run([sys.executable, str(SCRIPTS / 'poster.py'), '--answers', str(ROOT / 'examples' / 'demo.json'),
                          '--category', 'tier', '--photo', str(PHOTO), '--out', str(tmp_path)],
                         capture_output=True, text=True, check=True).stdout
    assert {p.name for p in tmp_path.iterdir()} == {'who-am-i-animal-feed.jpg', 'who-am-i-animal-story.jpg'}
    assert 'who-am-i-animal-feed.jpg' in out
    im = Image.open(tmp_path / 'who-am-i-animal-story.jpg')
    assert im.size == (1080, 1920) and im.info.get('icc_profile')  # Instagram size, sRGB tagged


def test_unknown_category_fails_clearly():
    with pytest.raises(SystemExit, match='unknown category'):
        poster.render(DEMO, 'planet', None, '', 'feed')


def test_licence_filter_and_credit():
    assert find_photo.FREE.match('CC BY-SA 4.0') and find_photo.FREE.match('CC0') and find_photo.FREE.match('Public domain')
    assert not find_photo.FREE.match('CC BY-NC 4.0') and not find_photo.FREE.match('All rights reserved')
    c = {'author': 'Jane Doe', 'license': 'CC BY 4.0'}
    assert find_photo.credit_line(c) == 'Photo: Jane Doe, CC BY 4.0, Wikimedia Commons'
    assert find_photo.credit_line(c, 'de').startswith('Foto: ')


def test_thumb_url_drops_query():
    u = 'https://upload.wikimedia.org/wikipedia/commons/c/cf/Forest.jpg?utm_source=x'
    assert find_photo.thumb(u, 1920) == 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/cf/Forest.jpg/1920px-Forest.jpg'


def test_same_input_same_pixels():
    a = poster.render(DEMO, 'animal', PHOTO, 'Photo: x', 'feed', scale=1)
    b = poster.render(DEMO, 'animal', PHOTO, 'Photo: x', 'feed', scale=1)
    assert a.tobytes() == b.tobytes()


def test_white_photo_still_readable(tmp_path):
    white = tmp_path / 'white.jpg'; Image.new('RGB', (2400, 3000), (252, 252, 252)).save(white)
    for fmt in ('feed', 'story'):
        rep = {}
        poster.render(DEMO, 'animal', white, '', fmt, scale=1, report=rep)
        assert rep['luma_behind_text']['text'][1] <= poster.TEXT_MAX_LUMA
        assert rep['luma_behind_text']['label'][1] <= poster.LABEL_MAX_LUMA + 0.02


def test_small_photo_is_flagged(tmp_path):
    small = tmp_path / 'small.jpg'; Image.new('RGB', (800, 600), (90, 90, 90)).save(small)
    rep = {}
    poster.render(DEMO, 'animal', small, '', 'story', scale=1, report=rep)
    assert rep['upscale'] > 1.25


def test_auto_crop_finds_the_subject(tmp_path):
    # a bright square on the left third of a wide, dark, slightly noisy picture
    img = Image.effect_noise((3000, 1500), 8).convert('RGB')
    img.paste((235, 120, 40), (500, 500, 900, 900))
    pytest.importorskip('numpy')
    box, _ = poster.crop_box(img, 1080, 1920, 'auto')
    assert box[0] <= 500 and box[2] >= 900  # the subject is inside the story crop


def test_series_end_to_end(tmp_path):
    photos = tmp_path / 'p'; photos.mkdir()
    Image.new('RGB', (3000, 4000), (40, 70, 110)).save(photos / 'wolf.jpg')
    (photos / 'wolf.json').write_text(json.dumps({'credit': 'Photo: Jane Doe, CC BY 4.0, Wikimedia Commons', 'page': 'https://commons.wikimedia.org/wiki/File:X.jpg'}))
    spec = tmp_path / 'series.json'
    spec.write_text(json.dumps({'answers': DEMO, 'photos': {'tier': {'file': 'p/wolf.jpg'}}}))
    out = tmp_path / 'out'
    series.main([str(spec), '--out', str(out)])
    feed = sorted(p.name for p in (out / 'feed').iterdir())
    assert feed[0] == '00-cover.jpg' and feed[1] == '01-film.jpg' and feed[-1] == '11-summary.jpg' and len(feed) == 12
    assert len(list((out / 'story').iterdir())) == 10
    cap = (out / 'caption.txt').read_text()
    assert 'Jane Doe, CC BY 4.0' in cap and 'File:X.jpg' in cap
    rep = json.loads((out / 'report.json').read_text())
    assert 'no photo' in rep['feed/01-film.jpg']['warnings']
