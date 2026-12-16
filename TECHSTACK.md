# Techstack: Wer bin ich? Poster

Stand: Version 2.1.0, 15.12.2026. Alle Zahlen unten sind gemessen (Befehl in Klammern), nicht geschätzt.

## Was es ist

Zehn Fragen an die eigene KI („Welcher Film bin ich?“ … „Welches Wort beschreibt mein Jahr?“), daraus eine Serie Instagram-Poster: echtes, frei lizenziertes Foto, die Antwort groß, Grund, Erklärung und ein geprüftes Zitat aus früheren Chats. Es gibt drei Wege zum selben Ergebnis:

| Teil | Für wen | Läuft wo |
|---|---|---|
| **Web-Seite** `web/` („Ein Prompt, ein Link“) | alle, vor allem am Handy | statische Dateien auf einem beliebigen Host; die Antworten stehen im Link hinter `#` und gehen an keinen Server |
| **Web-Tool** `poster.html` | alle, ohne Installation, offline | eine einzige HTML-Datei im Browser, kein Server |
| **Agent Skill** `skills/who-am-i-wrapped/` | Claude Code, Codex, Cursor, Gemini CLI, Claude.ai | Python-Skripte in der Sandbox des Agenten |

## Komponenten und Sprachen

| Komponente | Sprache | Zeilen | Aufgabe |
|---|---|---|---|
| `src/engine.js` | JavaScript | 1.148 | zeichnet alle 8 Stile auf `<canvas>` |
| `src/daten.js` | JavaScript | 255 | toleranter JSON-Parser, Stabil-Modus (Spiegel von `answers.py` + `stable.py`) |
| `src/ui.html` | HTML/CSS/JS | 743 | Oberfläche von `poster.html` |
| `web/app.js`, `web/index.html`, `web/style.css` | JavaScript, HTML, CSS | 727 | Web-Seite: Prompt, Link lesen/bauen, Poster, Teilen/ZIP, Vergleich (Engine und Parser sind Kopien aus `src/`) |
| `tools/fotos_bauen.py` | Python | 89 | `web/fotos.json` aus der Handauswahl je Archetyp, mit Kontaktbögen |
| `scripts/poster.py` | Python | 643 | Renderer mit Pillow (Foto-Stil, Warum-Bild, Schlussfolie) |
| `scripts/series.py` | Python | 191 | ganze Serie aus `series.json`: Karussell, Storys, Kontaktbögen, Caption, Report |
| `scripts/answers.py` | Python | 204 | Parser, 20-Wörter-Kürzung, Warnliste |
| `scripts/stable.py` | Python | 313 | Profil → Katalog, Einfrieren, Diff, Messung |
| `scripts/find_photo.py` | Python | 163 | Wikimedia-Commons-Suche mit nummeriertem Kontaktbogen |
| `tools/katalog/*.py`, `tools/katalog_bauen.py` | Python | 814 | Katalog-Bau aus Wikidata |
| Tests (`tests/`, `tools/test_*.py`) | Python + JS | 937 | siehe unten |

Insgesamt 6.227 Zeilen eigener Code (`wc -l` über die Dateien oben, ohne eingebettete Schriften und Katalog).

## Bibliotheken

- **Pillow** (Python): Bild laden, zuschneiden, Text setzen, Körnung, JPEG-Export. Einzige Pflicht-Abhängigkeit des Skills.
- **numpy** (optional): nur für den automatischen Bildausschnitt.
- **Playwright** mit Chromium und WebKit: Browser-Tests.
- **pytest**: Tests der Skill-Skripte.
- Im Browser keine Bibliothek: Canvas 2D, `DecompressionStream` für den gzip-Katalog, `crypto.subtle` für die Prüfsumme; in `web/` dazu Web Share API (Dateien) und ein eigener ZIP-Schreiber ohne Kompression (CRC32, rund 40 Zeilen).
- Schriften (alle SIL OFL 1.1, eingebettet): Archivo, Anton, Bricolage Grotesque, Instrument Serif, Inter, Space Mono.

## Datenquellen und Lizenzen

| Quelle | Wofür | Lizenz |
|---|---|---|
| Wikimedia Commons (direkt bzw. über Openverse) | Fotos | nur CC0, Public Domain, CC BY, CC BY-SA; Nachweis auf dem Bild und in der Caption |
| Wikidata Query Service | Kataloge für den Stabil-Modus | CC0 |
| TMDB (optional, eigener Schlüssel) | Filmbilder im Stil Raster | Rechte bei den Studios, nur für den eigenen Post |
| Pexels, Unsplash (optional, eigener Schlüssel) | Fotos im Stil Raster | deren Lizenzen, Fotograf wird genannt |
| Handlisten `tools/katalog/hand/` | Wetter, Mikro-Jahreszeiten, Düfte, Wörter | MIT, für das Projekt geschrieben |

Code: MIT.

## Render-Pfad (Skill)

1. **Antworten lesen**: `answers.py` findet das JSON in jeder KI-Antwort (Code-Zaun, Text drumherum, deutsche oder englische Schlüssel).
2. **Zitate prüfen**: jedes Zitat wird angezeigt, auf 20 Wörter gekürzt, Treffer der Warnliste bleiben draußen, bis der Mensch sie freigibt.
3. **Foto finden** (seit 2.1): `go.py --plan` sucht für alle zehn Antworten auf Commons, zuerst mit den Suchwörtern des Agenten, dann über die Wikidata-Aussage *depicts* als Netz. Titel und Commons-Kategorien sortieren Plakate, Scans, Gemälde, Statuen, Satellitenbilder und geliehene Namen aus, bevor jemand hinschaut; der Rest wird gerankt.
4. **Auswahl mit dem Auge**: ein einziges Brett für alle zehn Antworten (656 × 1540 px, 1.320 Bild-Tokens statt zehn Bögen mit zusammen rund 21.000). `picks.json` hält die Vorauswahl, der Agent ändert nur falsche Zeilen. Gemessen in `docs/messung-2026-12-15/`.
5. **Ausschnitt**: automatisch über eine Saliency-Karte (Spectral Residual plus Farbkontrast, numpy), oder per `--preview-crops` sechs Varianten nebeneinander zur Wahl.
6. **Setzen**: Pillow legt Text auf das Foto. Eine Lesbarkeitsuntergrenze misst die Helligkeit hinter dem Text (Luma-Perzentil 90) und dunkelt nur dieses Band ab, bis der Kontrast hält. Story-Text bleibt aus den Zonen, die Instagram überdeckt.
7. **Export**: 1080 px breite sRGB-JPEGs, Qualität 95, ohne Chroma-Subsampling. Die Filmkörnung hat einen festen Seed: gleiche Eingabe, gleiche Bytes.
8. **Kontrolle**: `posters/review.jpg` zeigt alle Posts und Storys klein (rund 1.100 Bild-Tokens) und wird angesehen, bevor etwas übergeben wird.

Das Web-Tool rendert denselben Foto-Stil in `engine.js` mit denselben Maßen, Sicherheitszonen und derselben Lesbarkeitsregel.

## Stabil-Modus

- Prompt A: die KI schätzt zehn Merkmale (1–5). Median aus bis zu drei Läufen.
- Katalog: 23.944 Einträge in 10 Kategorien aus Wikidata und Handlisten. Jeder Eintrag hat fünf Merkmalswerte, entweder aus Metadaten-Regeln (Genres, Einwohnerzahl, Breitengrad, Farbton) oder aus einer einmaligen, eingefrorenen LLM-Bewertung. Danach k-means mit festem Seed zu 8–16 Archetypen je Kategorie. Erreichbar sind davon nur 2.538 Einträge: fünf Merkmale mit fünf Stufen ergeben 3.125 Profile je Kategorie, und bei Gleichstand gewinnt das Bekanntere (Tabelle in der README).
- Auswahl: nächster Archetyp, dann nächster Eintrag darin, nur ganze Zahlen, kleiner Bonus für Bekanntes (Wikidata-Sitelinks), feste Hysterese, bei Gleichstand der bekanntere, dann alphabetisch. Python und JavaScript rechnen bitgleich (Test über 1.000 Profile).
- Kataloggröße im Browser: 499 KB gzip, als base64 in `poster.html` eingebettet und erst beim Klick auf „Stabil“ entpackt. `poster.html` gesamt: 2.024 KB.
- Stabilität bei ±1 Rauschen auf einem Merkmal (1.000 Läufe): siehe README, Tabelle „Stabil-Modus“.

## Tests, CI, Release

- `python -m pytest tests`: 53 Tests (Parser in Python und Node an denselben Beispielen, Zitate aus = keine Zitate, Kürzung, Warnliste, Schlussfolie, Warum-Bild, Katalog-Prüfsummen, Python = JavaScript über 1.000 Profile, gleiches Profil = gleiche Bytes, Diff, Messung, dazu die Tests aus 1.x). Laufzeit 133 s.
- Browser-Tests in Chromium und WebKit: `test_foto.py`, `test_template.py` (Download = Engine, Pixel für Pixel), `test_film.py` (TMDB/Openverse/Pexels/Unsplash nachgebaut), `test_stabil.py` (Stabil-Modus von Profil bis Diff), `test_web.py` (Web-Seite mit Handy-Viewport: Link → Poster, abgeschnittener Link, Web Share und ZIP, Vergleich, Einfügen, HTML im Link bleibt Text, CSP-Verstöße = 0, nur erlaubte Hosts; Commons und Fotos nachgebaut).
- CI (GitHub Actions) bei jedem Branch-Push: alle Tests, `poster.html`, `references/prompt.*.md` und die Kopien in `web/` müssen aktuell sein, Skill-Zip als Artefakt. Ein `v*`-Tag führt dieselben Tests aus und veröffentlicht erst danach ein Release mit Zip und `poster.html`.

## Skill-Paketierung

- Format: [Agent Skills](https://agentskills.io), `SKILL.md` mit Name und Beschreibung, Skripte, Schriften, Kataloge und Prompts im Ordner.
- Installation: `npx skills add jd123123123123/who-am-i-wrapped` (legt den Skill nach `.agents/skills/` und verlinkt ihn für Claude Code), Claude-Code-Plugin-Marketplace in `.claude-plugin/`, Zip für Claude.ai.
- `tools/package_skill.py` baut das Zip (828 KB).

## Welche KI hat was gebaut

Nur aus Git-Log und CHANGELOG, nichts darüber hinaus:

- Alle Commits (1.0.0, 1.1.0, 2.0.0, 2.1.0) tragen `Co-Authored-By: Claude Opus 5.5`.
- CHANGELOG 1.1.0 nennt zwei unabhängige Design-Kritiker und einen Lauf des Skills durch einen frischen Agenten; welches Modell die waren, steht dort nicht.
- Die LLM-Bewertungen der Kataloge stammen laut den Dateien in `tools/katalog/llm/` von Claude Haiku 5.5 als Subagent; 950 zusätzliche Wörter von Claude Sonnet als Subagent (siehe `CREDITS.md`).
- Codex, Gemini oder andere Modelle tauchen im Git-Log nicht auf.

## Zahlen

| Messung | Wert | Wie gemessen |
|---|---|---|
| Serie mit 22 Bildern + 2 Kontaktbögen rendern | 33 s | `time python3 series.py` auf einem MacBook, Beispiel-Serie mit 10 Fotos |
| Tests | 53 pytest + 5 Browser-Testskripte | `python -m pytest tests` |
| Katalog | 23.944 Einträge, 499 KB gzip | `assets/katalog/v1/manifest.json` |
| Web-Seite `web/` | 1,7 MB gesamt (Schriften und Katalog; der Katalog lädt erst im Stabil-Modus) | `du -sk web` |
| Code | 6.227 Zeilen | `wc -l` |
