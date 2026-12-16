# Prompts für jede KI mit Erinnerung

Generated from PROMPT.md by tools/build.py.

Die Prompts funktionieren mit jeder KI, die sich an frühere Chats erinnert: ChatGPT, Claude, Gemini, Copilot, Perplexity, Grok, Meta AI und Le Chat. Wie die Einstellung jeweils heißt, steht in der Tabelle unten. Ohne Erinnerung rät die KI nur. Dann hilft der [Ersatz ohne Erinnerung](#ohne-erinnerung).

Es gibt zwei Modi:

- **Frei:** Ein Prompt, die KI wählt die zehn Antworten selbst. Das geht schnell, aber beim nächsten Mal kommt vielleicht etwas anderes heraus.
- **Stabil:** Die KI bewertet nur zehn feste Merkmale (Prompt A). Daraus wählt der Code die Antworten aus einem festen Katalog. Danach schreibt die KI die Begründungen (Prompt B). Gleiches Profil heißt gleiche Antworten, und beim nächsten Mal siehst du, was sich geändert hat.

**Datenschutz:** Das Ergebnis landet öffentlich auf Instagram. Jeder Prompt verbietet der KI deshalb Zitate zu Gesundheit, Geld, Beziehungen, anderen Personen, Arbeit und Wohnort. Lies trotzdem jedes Zitat, bevor du postest. Das Webtool und der Skill zeigen dir alle Zitate vorher, und mit „Zitate weglassen“ verschwinden sie überall.

---

## Erinnerung einschalten

Stand 14.12.2026. Die Menüs ändern sich oft. Wo „nicht bestätigt“ steht, habe ich keine offizielle Quelle gefunden.

| KI | Einstellung | Wo | Hinweise | Quelle |
|---|---|---|---|---|
| **ChatGPT** | „Gespeicherte Erinnerungen berücksichtigen“ und „Chatverlauf berücksichtigen“ | Einstellungen → Personalisierung → Erinnerung | Kein temporärer Chat: der nutzt keine Erinnerung | [help.openai.com/de-de/articles/8590148](https://help.openai.com/de-de/articles/8590148-memory-faq) |
| **Claude** | „Speicher aus Chats generieren“ und „Chats durchsuchen und referenzieren“ | Einstellungen → Ihr Claude (früher: Einstellungen → Funktionen) | Chats durchsuchen laut Hilfe ab Pro. Kein Inkognito-Chat | [support.claude.com/de/articles/11817273](https://support.claude.com/de/articles/11817273) |
| **Gemini** | „Gemerkte Informationen“ (frühere Chats) | Einstellungen → Persönlicher Kontext | Ab 18, privates Google-Konto, „Aktivitäten speichern“ an. Kein temporärer Chat | [support.google.com/gemini/answer/16598469](https://support.google.com/gemini/answer/16598469) |
| **Microsoft Copilot** | „Personalization and memory“ | Profil → Name → Memory (ältere App). Pfad in der neuen App nicht bestätigt | Nur private Microsoft-Konten | [support.microsoft.com, Copilot privacy controls](https://support.microsoft.com/en-us/microsoft-copilot/microsoft-copilot-privacy-controls) |
| **Perplexity** | „Memory“, „Use search history“ | Settings → Memory | Gratis nur Suchverlauf, volle Erinnerung ab Pro. Inkognito schaltet sie ab | [perplexity.ai/help-center, Memory](https://www.perplexity.ai/help-center/en/articles/10968016-memory) |
| **Grok** | „Personalize with Memories“ | Settings → Data Controls (nicht bestätigt) | In der EU laut Drittquellen nur teilweise verfügbar (nicht bestätigt) | keine offizielle Quelle gefunden |
| **Meta AI** | „Memory“ | Meta-AI-App → Profilbild → Memory (nicht bestätigt) | In der EU nicht bestätigt | Meta-Hilfeseite war nicht abrufbar |
| **Le Chat (Mistral)** | „Memories“ | Menü Intelligence → Memories | Alle Pläne. Inkognito schaltet sie ab | [docs.mistral.ai, Memories](https://docs.mistral.ai/vibe/chat-legacy/memories) |

Nimm immer einen neuen, normalen Chat, keinen temporären und keinen Inkognito-Chat.

### Ohne Erinnerung

Hat deine KI keine Erinnerung, oder ist sie aus? Dann setz vor den Prompt 5 bis 10 eigene Texte, die du ohnehin zeigen würdest, z. B. Notizen, Posts oder ein paar Sätze über dein Jahr:

```text
Du kennst mich noch nicht. Hier sind ein paar Texte von mir. Stütz dich für alles Folgende nur auf diese Texte und zitiere nur daraus:

<<< deine Texte hier einfügen >>>
```

---

## Modus Frei: ein Prompt

In einen neuen, normalen Chat kopieren:

```text
Beantworte zehn Fragen über mich. Stütz dich nur auf das, was du aus unseren früheren Chats und deiner Erinnerung über mich weißt. Wenn du zu wenig weißt, schreib das unter "hinweis" und rate nicht wild.

Fragen: film = Welcher Film bin ich? (internationaler Originaltitel) · tier = Welches Tier bin ich? · wetter = Welches Wetter bin ich? · farbe = Welche Farbe bin ich? · duft = Welcher Duft bin ich? · stadt = Welche Stadt bin ich? · song = Welcher Song bin ich? (Originaltitel) · jahreszeit = Welche Jahreszeit bin ich? · getraenk = Welches Getränk bin ich? · wort = Welches Wort beschreibt mein Jahr?

Jede Antwort ist ein Wort oder ein kurzer Titel. Zu jeder Antwort:
- "gruende": ein Satz, höchstens 15 Wörter, warum sie zu mir passt.
- "erklaerungen": 2 bis 3 konkrete Sätze, woran du das in unseren Chats festmachst (Themen, Gewohnheiten, Fragen).
- "momente": ein kurzer Moment aus früheren Chats, auf dem die Antwort beruht, als Zitat oder sinngemäß, höchstens 20 Wörter, z. B. „Im März hast du gefragt, wie …“.

Datenschutz, streng: Das Ergebnis wird öffentlich gepostet. Erwähne und zitiere nichts zu Gesundheit, Geld, Beziehungen oder Familie, keine Namen anderer Personen, nichts über Arbeitgeber, Kunden oder Arbeitsinhalte, keine Adressen oder Wohnorte, nichts zu Religion, Politik oder Sexualität. Im Zweifel umschreib allgemein („Du hast oft nach Reisezielen am Meer gefragt“) oder lass "momente" für diese Antwort leer. Erfinde keine Zitate: Wenn du dich nicht an einen konkreten Satz erinnerst, umschreib sinngemäß und schreib nicht „Du hast geschrieben“.

Gib nur diesen JSON-Block zurück, ohne Text davor oder danach:
{"ki": "<dein Name, z. B. ChatGPT, Claude, Gemini>", "lang": "de", "hinweis": "",
 "antworten": {"film": "", "tier": "", "wetter": "", "farbe": "", "duft": "", "stadt": "", "song": "", "jahreszeit": "", "getraenk": "", "wort": ""},
 "gruende": {"film": "", "tier": "", "wetter": "", "farbe": "", "duft": "", "stadt": "", "song": "", "jahreszeit": "", "getraenk": "", "wort": ""},
 "erklaerungen": {"film": "", "tier": "", "wetter": "", "farbe": "", "duft": "", "stadt": "", "song": "", "jahreszeit": "", "getraenk": "", "wort": ""},
 "momente": {"film": "", "tier": "", "wetter": "", "farbe": "", "duft": "", "stadt": "", "song": "", "jahreszeit": "", "getraenk": "", "wort": ""}}
```

Dann `poster.html` öffnen, „Antwort deiner KI einfügen“ aufklappen, die ganze Antwort einfügen und „Übernehmen“ drücken. Die Seite liest auch Antworten mit Code-Zaun, mit Text drumherum, mit englischen Schlüsseln oder mit fehlenden Feldern. Im Skill geht dieselbe Antwort als `answers.json` durch.

---

## Modus Stabil: Profil, dann Begründungen

### Prompt A: Profil

```text
Schätze mich auf zehn festen Merkmalen ein. Stütz dich nur auf das, was du aus unseren früheren Chats und deiner Erinnerung über mich weißt. Skala 1 bis 5, 3 = Mitte oder unklar. Nimm ganze Zahlen.

neugier: 1 = bleibt beim Bewährten, 5 = sucht ständig Neues
tempo: 1 = gemächlich, 5 = schnell
energie: 1 = ruhig, 5 = energiegeladen
gefuehl: 1 = entscheidet mit dem Kopf, 5 = entscheidet mit dem Gefühl
gesellig: 1 = am liebsten für sich, 5 = am liebsten mit anderen
risiko: 1 = vorsichtig, 5 = wagemutig
waerme: 1 = mag es kühl, klar und reduziert, 5 = mag es warm, weich und üppig (Geschmack, Ästhetik)
spontan: 1 = plant und strukturiert, 5 = spontan
urban: 1 = zieht die Natur vor, 5 = zieht die Stadt vor
humor: 1 = eher ernst, 5 = eher verspielt

Zu jedem Merkmal ein "beleg": ein Satz, woran du das festmachst, höchstens 20 Wörter. Datenschutz, streng: nichts zu Gesundheit, Geld, Beziehungen oder Familie, keine Namen anderer Personen, nichts über Arbeitgeber, Kunden oder Arbeitsinhalte, keine Adressen, nichts zu Religion, Politik oder Sexualität. Im Zweifel allgemein umschreiben. Keine erfundenen Zitate.

Gib nur diesen JSON-Block zurück:
{"ki": "<dein Name>", "profil": {"neugier": {"wert": 3, "beleg": ""}, "tempo": {"wert": 3, "beleg": ""}, "energie": {"wert": 3, "beleg": ""}, "gefuehl": {"wert": 3, "beleg": ""}, "gesellig": {"wert": 3, "beleg": ""}, "risiko": {"wert": 3, "beleg": ""}, "waerme": {"wert": 3, "beleg": ""}, "spontan": {"wert": 3, "beleg": ""}, "urban": {"wert": 3, "beleg": ""}, "humor": {"wert": 3, "beleg": ""}}}
```

**Glätten (empfohlen):** Schick Prompt A dreimal, jeweils in einem neuen Chat, und füg alle drei Antworten zusammen ein. Das Webtool und `stable.py` nehmen pro Merkmal den Median. Ein Ausreißer in einem Lauf ändert dann nichts.

Das Webtool (Modus „Stabil“) oder `python3 scripts/stable.py profil-1.json profil-2.json profil-3.json` rechnet daraus die zehn Antworten und speichert das Profil (`profil.json` bzw. im Browser). Beim nächsten Mal zeigt es „Gleiches Profil = gleiches Ergebnis“ oder genau, was sich geändert hat, z. B. „Neugier ist von 4 auf 5 gestiegen → Film wechselt von Arrival zu Interstellar“.

### Prompt B: Begründungen zu festen Antworten

Das Webtool setzt deine Antworten hier ein. Von Hand: die Zeile `ANTWORTEN:` ausfüllen.

```text
Meine zehn Antworten stehen fest. Ändere keine davon, auch wenn du eine andere wählen würdest.
ANTWORTEN: film = …, tier = …, wetter = …, farbe = …, duft = …, stadt = …, song = …, jahreszeit = …, getraenk = …, wort = …

Schreib zu jeder Antwort, gestützt nur auf unsere früheren Chats und deine Erinnerung:
- "gruende": ein Satz, höchstens 15 Wörter, warum sie zu mir passt.
- "erklaerungen": 2 bis 3 konkrete Sätze, woran du das festmachst.
- "momente": ein kurzer Moment aus früheren Chats, als Zitat oder sinngemäß, höchstens 20 Wörter.

Datenschutz, streng: Das Ergebnis wird öffentlich gepostet. Nichts zu Gesundheit, Geld, Beziehungen oder Familie, keine Namen anderer Personen, nichts über Arbeitgeber, Kunden oder Arbeitsinhalte, keine Adressen, nichts zu Religion, Politik oder Sexualität. Im Zweifel allgemein umschreiben oder "momente" leer lassen. Erfinde keine Zitate.

Gib nur diesen JSON-Block zurück und übernimm die Antworten unverändert:
{"ki": "<dein Name>", "lang": "de", "antworten": {…die zehn Antworten von oben…}, "gruende": {…}, "erklaerungen": {…}, "momente": {…}}
```

**Ehrlich gesagt:** In den Chat-Apps (ChatGPT, Claude, Gemini) kannst du weder Temperatur noch Seed einstellen, und die Erinnerung selbst ändert sich mit jedem Chat. Auch Prompt A schwankt deshalb. Der Median aus drei Läufen und die festen Katalog-Grenzen dämpfen das, verhindern es aber nicht. Vollständig gleich bleibt das Ergebnis nur, wenn du das Profil einfrierst (`profil.json` bzw. „Altes Profil behalten“).

---

## Das Bild direkt von der KI

Bildmodelle verschreiben sich noch manchmal, und Gratis-Pläne begrenzen die Zahl der Bilder. Wenn jeder Buchstabe stimmen muss, nimm das JSON oben mit `poster.html` oder dem Skill. Wer es trotzdem probieren will, hängt das an eine der Antworten an:

```text
Erstelle danach ein Bild im Hochformat 4:5 zu der Antwort „Tier“ als Filmplakat: eine fotorealistische Szene, die die Stimmung trifft, unten dunkel. Text, exakt so geschrieben: oben klein „MEIN TIER LAUT <dein Name in Großbuchstaben>“, unten groß die Antwort, darunter klein kursiv der Grund, ganz unten „frag <dein Name>: wer bin ich?“. Kein weiterer Text, keine Logos, keine echten Personen.
```
