#!/usr/bin/env python3
"""One HTML file to tap through like a Wrapped story, made of the posters series.py just rendered.

  posters/story.html   cover, a quiz, every story poster full screen (why frames right behind their poster),
                       then all answers, "save stories", "save feed carousel" (share sheet on phones, ZIP
                       elsewhere), the post text and the photo credits.

The page shows the rendered posters and saves them as JPEGs: the design is the posters', the page only
plays them (re-encoded at q88 to keep the file near 10 MB; the q95 originals stay in the folders). Everything is inside the file (images, fonts, script): no network,
no server. Any browser opens it, which is why it works the same from Claude Code, claude.ai or ChatGPT.

series.py calls build() after the quote check and after rendering, so a held-back quote never reaches
the file. Do not Read the result: it is megabytes of base64. posters/review.jpg is the eye check.
"""
import base64, io, json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / 'assets' / 'story.html'


QUALITY = 88  # the posters at q95 4:4:4 with film grain are 0.7-1 MB each; this keeps the page near 8 MB


def _entry(path, prefix):
    """The rendered poster, re-encoded once for the page: same pixels and layout, stronger JPEG compression.
    The full-quality files stay in posters/feed and posters/story."""
    from PIL import Image
    buf = io.BytesIO(); Image.open(path).convert('RGB').save(buf, 'JPEG', quality=QUALITY, subsampling=2, optimize=True, progressive=True)
    return {'name': re.sub(r'^\d+-', '', path.stem), 'datei': prefix + path.name, 'alt': path.stem,
            'src': 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()}


def build(data, order, lang, caption_text, credits, made, out, names, accent, year):
    """data: checked answers in parse() form. made: {'story': [paths], 'feed': [paths]} in posting order."""
    pre = 'wer-bin-ich-' if lang == 'de' else 'who-am-i-'
    story = {
        'daten': {'ki': data.get('ki') or 'ChatGPT', 'handle': data.get('handle') or '',
                  'answers': {k: data['answers'][k] for k in order}},
        'order': order, 'namen': names, 'akzent': accent, 'lang': lang, 'jahr': year,
        'storys': [_entry(p, pre + 'story-') for p in made.get('story', [])],
        'feed': [_entry(p, pre + 'feed-') for p in made.get('feed', [])],
        'caption': caption_text, 'nachweise': credits,
    }
    js = json.dumps(story, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = TEMPLATE.read_text(encoding='utf-8').replace('/*STORY_DATA*/null', js, 1)
    out = pathlib.Path(out); out.write_text(html, encoding='utf-8')
    return out


def open_in_browser(path):
    import webbrowser
    try: return webbrowser.open(pathlib.Path(path).resolve().as_uri())
    except Exception: return False
