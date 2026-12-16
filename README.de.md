# Wer bin ich? Laut deiner KI.

Du stellst deiner KI zehn Fragen über dich: Welcher Film, welches Tier, welches Wetter, welche Farbe, welcher Duft, welche Stadt, welcher Song, welche Jahreszeit, welches Getränk bist du, und welches Wort beschreibt dein Jahr? Auf jede kommt ein Wort zurück, dazu ein Grund, eine kurze Erklärung und ein Moment aus euren früheren Chats. Daraus werden Poster für deine Instagram-Story, deinen Feed oder ein Karussell.

Das geht mit ChatGPT, Claude, Gemini, Copilot, Perplexity, Grok, Meta AI und Le Chat. Auf dem Poster steht die KI, die geantwortet hat („MEIN TIER LAUT CLAUDE“).

![Beispiel-Poster im Stil Foto](examples/hero.jpg)

English: [README.md](README.md). Als Skill für Claude Code, Codex, Cursor, Gemini CLI und Claude: siehe [README.md → Install](README.md#install).

## So geht's

**Mit dem Skill (Claude Code, Codex, Cursor):** `npx skills add jd123123123123/who-am-i-wrapped`, dann zu Claude sagen: „Mach mir Wer-bin-ich-Poster mit ChatGPT“. Claude öffnet ChatGPT mit dem fertig eingetippten Prompt (bei Claude und Perplexity genauso, andere Apps bekommen ihn in die Zwischenablage). Du schickst ab, drückst unter der Antwort auf **Kopieren** und schreibst „fertig“. Danach öffnet sich deine Story im Browser: durchtippen, dann Storys oder das Feed-Karussell direkt aufs Handy speichern. Die Poster liegen zusätzlich in `posters/`.

![Die Story-Seite: Cover, Quiz, ein Poster pro Antwort, dann speichern und teilen](examples/story.jpg)

**Mit dem Skill direkt in ChatGPT oder Claude** (Zip unter Skills hochladen): einfach „Mach mir Wer-bin-ich-Poster“ sagen. Die KI beantwortet die zehn Fragen dann selbst aus ihrer Erinnerung, du kopierst nichts. ChatGPTs Sandbox hat kein Internet: Lad pro Antwort ein Foto hoch oder lass `poster.html` die Fotos suchen.

**Ohne Terminal:**

1. In deiner KI die Erinnerung einschalten. Wo die Einstellung in welcher App liegt, steht in [`PROMPT.md`](PROMPT.md#erinnerung-einschalten). Ohne Erinnerung rät die KI nur. Dann gibst du ihr 5 bis 10 eigene Texte mit (Anleitung ebenfalls in `PROMPT.md`).
2. Einen Prompt aus [`PROMPT.md`](PROMPT.md) in einen neuen, normalen Chat kopieren:
   - **Frei**: ein Prompt, die KI wählt die zehn Antworten selbst.
   - **Stabil**: die KI bewertet zehn feste Merkmale, die Seite wählt die Antworten aus einem festen Katalog (siehe unten).
3. [`poster.html`](https://github.com/jd123123123123/who-am-i-wrapped/releases/latest/download/poster.html) herunterladen und im Browser öffnen. Die ganze Antwort der KI einfügen, so wie sie ist (auch mit Text drumherum oder Code-Zaun), Namen der KI eintragen, Zitate prüfen, Stil und Format wählen, dann „Bild herunterladen“.

## Ein Prompt, ein Link (Web-Seite)

Am einfachsten auf dem Handy: die Seite aus [`web/`](web/) öffnen, „Prompt kopieren“, in deiner KI einfügen. Die KI antwortet mit einem einzigen Link zurück zur Seite. Antippen, und die Poster sind da.

- **Deine Antworten verlassen dein Gerät nicht.** Sie stehen im Link hinter dem `#`, und diesen Teil schickt kein Browser an einen Server. Kein Server-Speicher, kein Tracking, keine fremden Skripte, strenge Content Security Policy. Geladen werden nur die eigenen Dateien, die vorausgewählten Fotos von `upload.wikimedia.org` und, nur wenn du „Fotos suchen“ drückst, die Commons-Suche mit dem einen Antwortwort.
- Fehlt am Ende des Links `ende=1`, war er abgeschnitten, und die Seite sagt das. Dann die ganze Antwort unten einfügen.
- Erklärungen und Zitate kommen als zweiter Block; den fügst du unter „Mehr Text“ ein und prüfst die Zitate oder lässt sie weg.
- „Teilen“ gibt Bilder und Text (mit Foto-Nachweis) an das Teilen-Menü des Handys, sonst gibt es ein ZIP. „Mit Freund*in vergleichen“ stellt zwei Links nebeneinander und zeigt Gemeinsamkeiten, ohne KI.
- Selbst hosten: den Ordner `web/` auf einen statischen Host legen (z. B. GitHub Pages), Adresse in `web/config.js` eintragen. Kein Build.

## Zitate und Datenschutz

Die Zitate stammen aus deinen eigenen Chats, und die Poster sind öffentlich. Deshalb:

- **Der Prompt** verbietet der KI Zitate zu Gesundheit, Geld, Beziehungen oder Familie, Namen anderer Personen, Arbeit, Adressen, Religion, Politik und Sexualität. Zitate haben höchstens 20 Wörter, im Zweifel umschreibt die KI sinngemäß. Erfundene Zitate sind verboten.
- **Du siehst jedes Zitat, bevor es aufs Bild kommt.** Die Seite listet alle unter „Zitate prüfen“ mit einem Häkchen je Zitat. Im Skill zeigt `go.py --plan` sie zusammen mit dem Fotobogen an (oder `series.py --check-quotes`), und `quotes.txt` hält fest, was gezeigt wird.
- **Eine Warnliste** (Wörter wie Gehalt, Therapie, Freundin, Adresse, Chef) nimmt solche Zitate zunächst heraus, bis du sie selbst anhakst. Sie ist eine Wortliste, kein Urteil: lies jedes Zitat selbst.
- **„Zitate weglassen“** (im Skill `--no-quotes`) entfernt alle Zitate überall: auf den Postern, in der Caption, im Report und in `quotes.txt`. Ein Test prüft, dass das Ergebnis dann genau so aussieht wie ganz ohne Zitate.
- **Persönliche Daten sperrt der Skill.** Vor dem Rendern entfernt er E-Mail-Adressen, Telefonnummern, API-Schlüssel und Tokens, IBANs und Kartennummern (mit Luhn-Prüfung) aus Antworten, Begründungen, Erklärungen und Zitaten. Ein Zitat mit solchen Daten fällt weg und lässt sich nicht freigeben; Meldungen und `report.json` zeigen nur einen maskierten Wert.
- Längere Zitate werden auf 20 Wörter gekürzt („…“).

Die Beispieldaten (`examples/demo-v2.json`, `tools/daten/grenzfall-v2.json`) sind **erfunden**. Das steht in den Dateien, und auf den Postern steht „FIKTIVES BEISPIEL“. Es wurden keine echten Chats zitiert.

## Mehr Text

- **Story**: Antwort, Grund, 2–3 Sätze Erklärung und das Zitat in großer Kursivschrift. Würde der Text mehr als den unteren Teil des Fotos verdecken, bleibt die Story bei Antwort und Grund, und Erklärung und Zitat stehen auf einem eigenen Bild „Warum“ (Stil „Warum (Erklärung + Zitat)“), das du als nächste Story postest.
- **Feed**: bleibt ruhig, nur Grund und ein kurzes Zitat.
- **Schlussfolie „Woran Claude das festmacht“** (Stil „Woran die KI das festmacht“): alle zehn Antworten mit ihrem Zitat oder Grund.

## Stabil-Modus: gleiches Profil, gleiches Ergebnis

Fragst du zweimal, kommt im freien Modus vielleicht etwas anderes heraus. Der Stabil-Modus trennt Einschätzen und Auswählen:

1. **Prompt A**: Die KI bewertet dich auf zehn festen Merkmalen (Neugier, Tempo, Ruhe↔Energie, Kopf↔Gefühl, Allein↔Gesellig, Risiko, Ästhetik kühl↔warm, Struktur↔Spontan, Natur↔Stadt, Ernst↔Verspielt), je 1 bis 5 mit einem Beleg-Satz. Am besten dreimal in neuen Chats; die Seite nimmt pro Merkmal den Median.
2. **Die Seite wählt** jede Antwort aus einem festen, versionierten Katalog aus Wikidata: erst den nächsten von 8 bis 16 Typen je Kategorie („TYP: NEUGIERIG & WARM“), dann den nächsten Eintrag darin, mit einem kleinen Bonus für Bekanntes; bei Gleichstand gewinnt der bekanntere Eintrag, dann das Alphabet. Kein Zufall, keine KI. Browser und Skill rechnen gleich (ein Test vergleicht beide über 1.000 Profile).
3. **Einfrieren**: Das Profil bleibt im Browser gespeichert, als `profil.json` zum Herunterladen. Beim nächsten Mal steht da „Gleiches Profil = gleiches Ergebnis“ oder genau, was sich geändert hat: „Neugier ist von 4 auf 5 gestiegen → Film wechselt von X zu Y“. Du entscheidest, ob du das alte Profil behältst.
4. **Prompt B**: Die KI schreibt Gründe, Erklärungen und Zitate zu den nun festen Antworten. Die Seite setzt die Antworten in den Prompt ein.

**Ehrlich gesagt:** In den Chat-Apps kann niemand Temperatur oder Seed einstellen, und die Erinnerung ändert sich mit jedem Chat. Auch die Merkmale schwanken deshalb. Median und Typ-Grenzen dämpfen das (Messung in [`stabilitaet-v1.json`](skills/who-am-i-wrapped/assets/katalog/stabilitaet-v1.json)), verhindern es aber nicht. Vollständig gleich bleibt es nur mit eingefrorenem Profil. Die Katalog-Version steht in Caption und Report.

| Kategorie | Einträge (Ziel) | Typen | erreichbar | gleicher Typ / gleiche Antwort nach ±1 auf einem zählenden Merkmal, mit Hysterese | ohne Hysterese | gzip |
|---|---|---|---|---|---|---|
| Film | 5.961 (≥ 5.000) | 16 | 773 | 91 % / 90 % | 73 % / 23 % | 144 KB |
| Tier | 3.543 (≥ 2.000) | 16 | 178 | 88 % / 86 % | 71 % / 45 % | 71 KB |
| Wetter | 155 (≥ 100) | 12 | 86 | 96 % / 95 % | 72 % / 50 % | 3 KB |
| Farbe | 919 (≥ 1.000) ⚠ | 16 | 167 | 95 % / 94 % | 68 % / 44 % | 19 KB |
| Duft | 698 (≥ 500) | 14 | 228 | 92 % / 91 % | 69 % / 42 % | 15 KB |
| Stadt | 2.713 (≥ 2.000) | 16 | 175 | 95 % / 95 % | 67 % / 44 % | 39 KB |
| Song | 6.245 (≥ 5.000) | 16 | 210 | 91 % / 90 % | 71 % / 44 % | 140 KB |
| Jahreszeit | 48 (≥ 48) | 8 | 39 | 94 % / 93 % | 71 % / 58 % | 2 KB |
| Getränk | 1.554 (≥ 500) | 14 | 151 | 91 % / 90 % | 72 % / 49 % | 29 KB |
| Wort | 2.108 (≥ 2.000) | 16 | 531 | 91 % / 90 % | 66 % / 30 % | 38 KB |

Katalog `v1-371e9f70`: 23.944 Einträge, 499 KB gzip. Gemessen über 1.000 zufällige Profile (Seed 1), ein Merkmal um eine Stufe verschoben. Mittel über alle Kategorien: gleiche Antwort 91 % mit Hysterese gegenüber 43 % ohne, wenn das Merkmal in der Kategorie zählt; 96 % gegenüber 71 % für irgendeines der zehn Merkmale.

- „Erreichbar“ zählt die Antworten, die mindestens eine der 3.125 Kombinationen der fünf zählenden Merkmale liefert. Der Rest steht im Katalog, kann aber nie gewählt werden: Fünf Merkmale mit je fünf Stufen ergeben nur 3.125 Profile je Kategorie, und bei Gleichstand gewinnt das Bekanntere. Praktisch kommen die Antworten also aus den 2.538 erreichbaren Einträgen, den erkennbaren. Mehr erreichbare Antworten bräuchten mehr Merkmale oder eine feinere Skala.
- ⚠ Farbe liegt unter dem Ziel (919 von 1.000): Wikidata hat nicht mehr benannte Farben mit Hex-Wert und brauchbarem Namen.
- Tiere: Schmetterlinge und Käfer fehlen (die Wikidata-Abfragen liefen ins Zeitlimit).
- Die Merkmalswerte haben zwei Quellen mit verschiedener Skala: Metadaten-Regeln (je Kategorie in Fünftel verteilt) und eine einmalige LLM-Bewertung der rund 300 bekanntesten Einträge je Kategorie (absolut 1–5). Wetter, Jahreszeit und Wort nur LLM.

## Fotos per Auge, für 2.500 Bild-Tokens

Wer auf Commons nach „Wolf“ sucht, bekommt auch eine Achterbahn, ein Filmplakat von 1925 und einen Hubschrauber. Deshalb schaut die KI hin, und Hinschauen kostet Bild-Tokens (eins pro 28 × 28 Pixel), die bei jedem weiteren Schritt wieder mitgelesen werden. Version 1 zeigte einen Bogen mit 24 Fotos pro Antwort und am Ende zwei große Übersichten, rund 28.000 Bild-Tokens pro Serie. Seit 2.1 sortiert der Code vorher aus, was laut Titel oder Kategorie Plakat, Scan, Statue oder Satellitenbild ist, sucht zusätzlich über den Wikidata-Eintrag „zeigt“ und legt die besten vier Fotos jeder Antwort auf einen einzigen Bogen (`go.py --plan`, 1.320 Tokens). Am Ende kommt ein kleiner Prüfbogen dazu (1.139 Tokens), mit 3.2.0 am 16.12.2026 nachgemessen: zusammen 2.459. Messung und Bögen: [docs/messung-2026-12-15](docs/messung-2026-12-15/README.md).

Auch beim Text ist der Skill sparsam: Seit 3.2.0 hat `SKILL.md` 8,0 KB (vorher 14,3 KB), und die Skripte enden mit einem `NEXT:`-Block, der das nächste Bild und den genauen nächsten Befehl nennt. Ein normaler Lauf lässt das Modell rund 10 KB Text lesen (≈ 2,5k Tokens, vorher 28 KB ≈ 7,0k), in 5 statt 7 Werkzeugaufrufen. Antwortet die KI aus dem eigenen Gedächtnis, liest sie einen Prompt mit 2,4 KB statt 22 KB. Gleiche Antworten und Fotos durch beide Versionen: [docs/messung-2026-12-16](docs/messung-2026-12-16/README.md).

## Stile

**Foto** (Standard): ein echtes, frei lizenziertes Foto füllt das ganze Poster, darauf die Antwort groß, die Begründung deiner KI, in der Story auch Erklärung und Zitat, und die übrigen Antworten als Abspann. „Bilder suchen“ holt Fotos über Openverse, oder du lädst ein eigenes hoch. Tipp aufs Poster, um ein anderes Foto zu wählen. Beispiele in [`examples/`](examples/), Nachweise in [`CREDITS.md`](CREDITS.md).

Dazu „Warum“ und „Woran die KI das festmacht“ (siehe oben) und fünf weitere:

| Karte | Beleg | Kino | Stapel | Raster |
|---|---|---|---|---|
| ![](beispiele/beispiel-karte-story.jpg) | ![](beispiele/beispiel-beleg-story.jpg) | ![](beispiele/beispiel-kino-story.jpg) | ![](beispiele/beispiel-stapel-story.jpg) | ![](beispiele/beispiel-film-story.jpg) |
| Sammelkarte. Dein Wort des Jahres ist der Kartenname, dein Tier das Motiv, dein Wetter das Element. | Kassenbon über dich, unter dem Strich steht dein Wort des Jahres. | Filmplakat. Dein Wort ist der Titel, der Rest steht im Abspann. | Alle zehn Antworten untereinander, so groß wie möglich. | Acht Bilder zu einer Antwort im Raster (2 × 4), in der Mitte die Antwort als Titel, darunter die Begründung deiner KI und die übrigen Antworten als Abspann. Geht für alle zehn Antworten, jede mit eigener Schrift und Farbe; zusammen ergeben sie eine Serie. Im Beispiel stehen eigene Platzhalter, die Filmbilder holst du dir selbst (siehe unten). |

Die Farbe kommt aus deiner Farb-Antwort („Salbeigrün“ wird Salbeigrün). Gefällt sie dir nicht, wählst du eine andere.

Formate: Story 1080×1920, Feed 1080×1350 und ein Karussell mit 12 Folien (Titel, eine Folie pro Frage, Schluss). Heruntergeladen wird in doppelter Auflösung.

## Stil Raster: Bilder über TMDB, Openverse, Pexels oder Unsplash

Für den Film kommen die Bilder von TMDB, für alle anderen Antworten (Tier, Wetter, Stadt …) von Openverse (ohne Schlüssel), Pexels oder Unsplash. Ohne Bilder zeichnet die Seite eigene abstrakte Motive in der Farbe der Antwort.

### Film (TMDB)

1. Kostenlosen API-Schlüssel bei [TMDB](https://www.themoviedb.org/settings/api) holen (Konto nötig). Es geht der „API Key“ oder der „API Read Access Token“.
2. In `poster.html` den Stil „Raster“ wählen, Schlüssel unter „TMDB-Schlüssel“ einfügen, „Bilder suchen“.
3. Die Seite sucht deinen Film (Originaltitel auf Englisch klappt am besten) und lädt alle Szenenbilder ohne Text als kleine Vorschau. Im Browser misst sie für jedes Bild Lab-Farbmittel, Helligkeit, Sättigung und Hauptfarbton und nimmt die acht Bilder, die am engsten beieinanderliegen (kleinste Streuung, also die größte Farbgruppe). Sie ordnet sie von hell oben nach dunkel unten und lädt dann die acht in Originalgröße und das Titel-Logo.
4. Tippst du auf eine Kachel im Poster oder auf einen Platz, zeigt die Seite passende Alternativen aus derselben Farbgruppe. Der Regler „Farblook“ (0–100 %, Standard 30 %) legt einen gemeinsamen Farbton über alle Kacheln, damit sie wie ein Poster wirken. Unter „Titel“ wählst du Original-Logo oder eine Schrift.

### Tier, Wetter, Farbe, Duft, Stadt, Song, Jahreszeit, Getränk, Wort (Openverse ohne Schlüssel)

1. Unter „Antwort“ die Kategorie wählen, „Bilder von“ steht auf Openverse. Ein Schlüssel ist nicht nötig.
2. „Bilder suchen“ fragt `api.openverse.org` nach freien Fotos von Wikimedia Commons (nur CC0, Public Domain, CC BY, CC BY-SA, ab 1600 px, keine als heikel markierten). Englische Suchbegriffe liefern mehr Treffer.
3. Die Seite wählt die acht farblich stimmigsten Bilder (wie beim Film) und lädt sie von `upload.wikimedia.org`.
4. Unten im Poster steht eine kleine Nachweiszeile mit den Urhebern. Unter „Bildnachweise“ stehen Titel, Urheber, Lizenz und Link aller acht Bilder: kopier sie in deine Caption oder den ersten Kommentar, CC BY und CC BY-SA verlangen das. Prüf selbst, dass keine erkennbaren Personen oder Marken drauf sind, und tausch solche Kacheln per Klick.

### Dieselben Kategorien mit Pexels oder Unsplash

1. Unter „Antwort“ die Kategorie wählen, dann „Bilder von“ Pexels oder Unsplash.
2. Eigenen kostenlosen Schlüssel eintragen ([Pexels](https://www.pexels.com/api/), [Unsplash](https://unsplash.com/developers): neue App, „Access Key“). Er liegt nur im `localStorage` und geht nur an `api.pexels.com` bzw. `api.unsplash.com`.
3. Suchbegriff anpassen (englisch findet mehr) und „Bilder suchen“. Auswahl, Alternativen und Farblook funktionieren wie beim Film. Beim Song sucht die Seite nur nach Stimmung (Stadt bei Nacht, Neon), nie nach Titel oder Band.
4. Unter „Bildnachweise“ stehen Fotograf, Dienst und Link der acht Bilder zum Kopieren. Nenn sie in deinem Post. Bei Unsplash meldet die Seite den Download wie verlangt an `download_location`. Unsplash+-Bilder werden ausgelassen.

Ohne Schlüssel: „Eigene Bilder hochladen“ füllt die acht Plätze („Hell oben, dunkel unten“ sortiert sie) mit deinen Bildern. Ohne Logo steht der Titel in Archivo (SIL OFL), weit oder schmal.

Jeder Schlüssel liegt nur im `localStorage` deines Browsers (Knopf „Löschen“ entfernt ihn) und geht nur an die API seines Dienstes. Dieses Repo enthält keine Filmbilder und keine Film-Logos. Die Fotos in `examples/` stehen unter CC BY-SA (siehe `CREDITS.md`).

**Rechte:** Filmbilder und Titel-Logos gehören den Studios. Das Poster ist für deinen eigenen Post gedacht. Lade die Bilder nicht gesammelt woanders hoch und verkauf nichts damit.

<img src="assets/tmdb-logo-blue-short.svg" alt="TMDB" width="120">

This product uses the TMDB API but is not endorsed or certified by TMDB.

## Privatsphäre

`poster.html` ist eine einzige Datei ohne Server und ohne Tracking. Schriften und Code sind eingebettet. Die Content-Security-Policy erlaubt Verbindungen nur zu `api.themoviedb.org`, `image.tmdb.org`, `api.openverse.org`, `upload.wikimedia.org`, `api.pexels.com`, `images.pexels.com`, `api.unsplash.com` und `images.unsplash.com`. Die Seite baut sie nur auf, wenn du „Bilder suchen“ drückst. Deine Antworten, Zitate und dein Profil werden nie gesendet, an den Dienst geht nur der Suchbegriff. Der Katalog für den Stabil-Modus steckt in der Datei selbst und wird erst entpackt, wenn du ihn brauchst. Das Profil liegt nur im `localStorage` deines Browsers („Gespeichertes Profil löschen“ entfernt es).

## Für Entwickler

- `src/engine.js` zeichnet alle Stile auf ein `<canvas>`. Vorschau, Download und Beispielbilder nutzen denselben Code.
- `src/ui.html` ist die Oberfläche.
- `src/daten.js` liest jede KI-Antwort (toleranter JSON-Parser) und rechnet den Stabil-Modus, genau wie `answers.py` und `stable.py` im Skill. `tests/test_v2.py` prüft beide gegen dieselben Beispiele.
- `python3 tools/build.py` baut daraus `poster.html`, bettet Schriften und Katalog ein und schreibt `references/prompt.de.md` aus `PROMPT.md` und `references/prompt.en.md` aus `PROMPT.en.md`.
- `python3 tools/katalog_bauen.py holen|llm-export|llm-run|bauen|messen` baut die Kataloge aus Wikidata neu (siehe `CREDITS.md`).
- `tools/render.py daten.json ausgabe/` rendert alle Stile mit Playwright (Beispieldaten in `tools/daten/`, darunter ein Grenzfall mit sehr langen Antworten).
- `tools/test_template.py` klickt den Download in Chromium und WebKit und vergleicht ihn Pixel für Pixel mit der Engine (WebKit darf an wenigen Kantenpixeln minimal abweichen, Begründung im Test).
- CI testet jeden Branch-Push und Pull Request. Ein `v*`-Tag führt dieselben Tests noch einmal aus und veröffentlicht das Release (Zip und `poster.html`) nur, wenn sie grün sind.
- Lizenzen: Code MIT ([LICENSE](LICENSE)), Schriften SIL OFL 1.1 ([NOTICE](NOTICE)), Beispielfotos siehe [CREDITS.md](CREDITS.md). Poster aus CC-BY-SA-Fotos stehen unter CC BY-SA 4.0; Caption, `story.html` und `report.json` nennen sie.
- `tools/test_film.py` spielt den Stil Raster mit nachgebauter TMDB-API und selbst erzeugten Testbildern durch (keine echten Filmbilder). Er prüft, dass aus 14 Bildern genau die 8 der gleichen Farbfamilie gewählt und von hell nach dunkel sortiert werden, dass ein Klick auf eine Kachel Alternativen zeigt, dass der Tausch und der Farblook-Regler funktionieren, dass der Schlüssel nur in `localStorage` liegt und nur an `api.themoviedb.org` geht, dass keine anderen Hosts angefragt werden und dass der Download klappt. Dazu kommen Pexels, Unsplash und Openverse mit nachgebauten APIs (bei Openverse: kein Schlüsselfeld, Bilder mit NC-Lizenz fliegen raus, Nachweiszeile und acht Nachweise).
- Kategorien, Schriften und Farben stehen in `KATEGORIEN` in `engine.js`. Die Akzentfarbe folgt einer Regel (OKLCH, gleiche Helligkeit und Buntheit, anderer Farbton), die Motive ohne Bilder zeichnet `motiv()`.
- `assets/tmdb-logo-blue-short.svg` ist das offizielle TMDB-Logo für die Attribution (themoviedb.org/about/logos-attribution).

Neue Stile: eine Funktion `stilName(ctx, fmt, daten)` in `engine.js` schreiben und in `STILE` eintragen.

## English

Ask your AI (ChatGPT, Claude, Gemini, Copilot, Perplexity, Grok, Meta AI, Le Chat) ten questions about yourself, one word each, plus a reason, a short explanation and one moment from your earlier chats. Copy a prompt from `PROMPT.en.md`, open `poster.html` in any browser, paste the whole reply, check the quotes (or tick "Zitate weglassen") and download. Stable mode lets the AI rate ten fixed traits and picks the answers from a fixed Wikidata catalogue, so the same profile always gives the same answers. The "Raster" style can load film stills at runtime with your own free TMDB key (stored only in localStorage). Openly licensed photos come from Wikimedia Commons via Openverse, with credits to copy. Apart from these opt-in requests, the file makes no network requests. MIT licence, fonts under SIL OFL, catalogue data from Wikidata (CC0). This product uses the TMDB API but is not endorsed or certified by TMDB. Full English docs: [README.md](README.md).
