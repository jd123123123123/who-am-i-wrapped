"""Offline tests for the token-saving photo choice: noise filter, depicts lookup, ranking, board, review."""
import io, json, pathlib, sys

import pytest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
import find_photo as F  # noqa: E402
import go as G  # noqa: E402


def cand(title, cats=(), w=3000, h=4000, quality=False, depicts=''):
    return {'title': title, 'categories': list(cats), 'width': w, 'height': h, 'quality': quality,
            'depicts': depicts, 'thumb': 'mem:' + title, 'url': 'x', 'license': 'CC0', 'author': 'a', 'page': 'p'}


@pytest.mark.parametrize('title,cats,why', [
    ('The Timber Wolf (1925) poster.jpg', (), 'poster'),
    ('Timber Wolf Lobby Card 02.jpg', (), 'lobby card'),
    ('Illustration for the firebird.jpg', (), 'illustration'),
    ('Capitoline Wolf in Bucharest-2.jpg', ('Capitoline Wolf statues',), 'statues'),
    ('Timber Wolf chicken exit.jpg', ('Timber Wolf (roller coaster)', 'Roller coasters in Missouri'), 'roller coaster'),
    ('Boeing MH-139 Grey Wolf first flight 2022.jpg', ('Boeing MH-139 Grey Wolf', 'Helicopters in flight'), 'helicopters'),
])
def test_noise_drops_things_that_are_not_the_animal(title, cats, why):
    assert F.noise(cand(title, cats), 'animal') == why


@pytest.mark.parametrize('title,cats', [
    ('Front view of a resting Canis lupus ssp.jpg', ('Canis lupus lupus', 'Quality images')),
    ('Scandinavian grey wolf Canis lupus.jpg', ('Wolves in Sweden',)),
])
def test_noise_keeps_real_photos(title, cats):
    assert F.noise(cand(title, cats), 'animal') == ''


def test_borrowed_names_only_matter_for_nature():
    boat = cand('Nyhavn boats at dusk.jpg', ('Nyhavn', 'Boats in Copenhagen'))
    assert F.noise(boat, 'city') == ''          # boats belong in a Copenhagen photo
    assert F.noise(boat, 'animal') == 'boats'   # not in a wolf photo
    assert F.noise(dict(boat, depicts='Q18498'), 'animal') == ''  # tagged as depicting the item: trust it


def test_depicts_lookup_is_offline_and_case_insensitive():
    assert G.qid('animal', 'Wolfe') == G.qid('animal', 'timber wolf') == 'Q18498'
    assert G.qid('city', 'Kopenhagen') == G.qid('city', 'Copenhagen') is not None
    assert G.qid('film', 'Interstellar') is None  # never for copyrighted subjects
    assert G.qid('animal', 'Einhorn mit Laseraugen') is None


def test_rank_prefers_source_then_quality_then_size_then_portrait():
    small = cand('small.jpg', w=1600, h=2000)  # portrait, but would be enlarged
    land = cand('land.jpg', w=6000, h=4000)
    port = cand('port.jpg', w=3000, h=4000)
    good = cand('good.jpg', w=6000, h=4000, quality=True)
    tagged = dict(cand('tagged.jpg', w=1700, h=1200, depicts='Q1'), source=0)
    for c in (small, land, port, good): c['source'] = 1
    assert [c['title'] for c in G.rank([small, land, port, good, tagged])] == \
        ['tagged.jpg', 'good.jpg', 'port.jpg', 'small.jpg', 'land.jpg']


def test_tokens_match_the_vision_formula():
    assert F.tokens(1560, 1136) == 56 * 41 == 2296   # the old 24-photo sheet
    assert F.tokens(28, 28) == 1 and F.tokens(29, 28) == 2


def test_board_is_one_small_image_for_ten_answers(tmp_path, monkeypatch):
    def thumb(url, tries=3):
        b = io.BytesIO(); Image.new('RGB', (360, 240), (90, 120, 160)).save(b, 'JPEG'); return b.getvalue()
    monkeypatch.setattr(F, 'fetch', thumb)
    rows = [(c, 'Antwort', [cand(f'{c}{i}.jpg') for i in range(6)]) for c in G.P.KEYS]
    t = F.board(rows, tmp_path / 'board.jpg')
    w, h = Image.open(tmp_path / 'board.jpg').size
    assert t == F.tokens(w, h) and t < 1500         # all ten answers in one look
    assert t * 10 > 10 * 1000 and 10 * 2296 / t > 15  # more than 15 times cheaper than ten 24-photo sheets


def test_review_puts_feed_and_story_in_one_image(tmp_path):
    for fmt, size, n in (('feed', (1080, 1350), 12), ('story', (1080, 1920), 10)):
        d = tmp_path / fmt; d.mkdir()
        for i in range(n): Image.new('RGB', size, (i * 20, 40, 60)).save(d / f'{i:02}-x.jpg')
    t = G.review(tmp_path, tmp_path / 'review.jpg')
    assert 0 < t < 1400


def test_crop_box_never_negative():
    """A 1600 x 924 storm photo crashed the renderer: float rounding put the crop at -0.0001."""
    import poster
    from PIL import Image
    for w, h in [(1600, 924), (1600, 926), (1600, 925), (1081, 1351), (3840, 2160), (1080, 1920), (999, 1777)]:
        img = Image.new('RGB', (w, h))
        for W, H in [(1080, 1350), (1080, 1920)]:
            for focus in ['auto', (0.0, 0.0), (1.0, 1.0), (0.5, 0.5)]:
                (x0, y0, x1, y1), _ = poster.crop_box(img, W, H, focus)
                assert 0 <= x0 and 0 <= y0 and x1 <= w + 1e-6 and y1 <= h + 1e-6
