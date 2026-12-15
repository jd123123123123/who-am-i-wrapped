# Credits

The example images in `examples/` (`feed/`, `story/`, `hero.jpg`, `carousel.gif`, `sheet-story.jpg`) and the test fixture `tests/fixtures/wolf.jpg` are made from these photos on Wikimedia Commons. They are **not** covered by the MIT licence of the code: each photo keeps its own licence, and posters made from CC BY-SA photos are shared under CC BY-SA too.

Changes made to every photo: scaled, cropped to 4:5 or 9:16, darkened towards the top and bottom, film grain and text added. `examples/make-demo.sh` rebuilds the whole series from the originals.

| Poster | Photo | Author | Licence | Source |
|---|---|---|---|---|
| film | 035 Vertical panorama of the Milky Way during Perseids seen from Oeschinensee Photo by Giles Laurent.jpg | Giles Laurent | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:035_Vertical_panorama_of_the_Milky_Way_during_Perseids_seen_from_Oeschinensee_Photo_by_Giles_Laurent.jpg) |
| animal | Winter-wolf-snow - West Virginia - ForestWander.jpg | ForestWander | CC BY-SA 3.0 US | [Commons](https://commons.wikimedia.org/wiki/File:Winter-wolf-snow_-_West_Virginia_-_ForestWander.jpg) |
| weather | 004 2018 05 14 Extremes Wetter.jpg | Friedrich Haag | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:004_2018_05_14_Extremes_Wetter.jpg) |
| colour | One World Trade Center at blue hour, New York City.jpg | Christian David | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:One_World_Trade_Center_at_blue_hour,_New_York_City.jpg) |
| scent | Las w porannej mgle, gmina Czernichów, Rudniański Park Krajobrazowy, 20240225 0810 6625.jpg | Jakub Hałun | CC BY 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:Las_w_porannej_mgle,_gmina_Czernich%C3%B3w,_Rudnia%C5%84ski_Park_Krajobrazowy,_20240225_0810_6625.jpg) |
| city | Kopenhagen (DK), Nyhavn -- 2017 -- 1447.jpg | Dietmar Rabich | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:Kopenhagen_(DK),_Nyhavn_--_2017_--_1447.jpg) |
| song | Manhattan at night north of Rockefeller Center (11226).jpg | Rhododendrites | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:Manhattan_at_night_north_of_Rockefeller_Center_(11226).jpg) |
| season | Magnolia (Magnolia) (15).jpg | Gzen92 | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:Magnolia_(Magnolia)_(15).jpg) |
| drink | Gray espresso cup with amaretto 1.jpg | Friedrich Haag | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:Gray_espresso_cup_with_amaretto_1.jpg) |
| word | Dülmen, Umland, Sonnenaufgang -- 2012 -- 8069.jpg | Dietmar Rabich | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:D%C3%BClmen,_Umland,_Sonnenaufgang_--_2012_--_8069.jpg) |

Fonts: Archivo (Omnibus-Type), Anton (Vernon Adams), Bricolage Grotesque (Mathieu Triay), Instrument Serif (Instrument), Inter (Rasmus Andersson), Space Mono (Colophon). All SIL Open Font License 1.1; licence texts in `fonts/`.

## Catalogues for the stable mode (`skills/who-am-i-wrapped/assets/katalog/v1/`)

- **Wikidata** ([wikidata.org](https://www.wikidata.org)), data under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Fetched on 14 Dec 2026 through the Wikidata Query Service with `tools/katalog_bauen.py holen`: films, songs, animals, cities, colours (with hex values, P465), drinks, scents and words. Only names, Q-IDs and metadata such as genres, population, latitude, hex colour and sitelink counts are used; no texts, no images. The sitelink count (number of Wikipedia language editions and other sister sites) serves as the recognisability filter and the popularity prior.
- **Hand lists** in `tools/katalog/hand/` (weather, micro-seasons, scents, words): written for this project, MIT like the code.
- **Trait scores** in `tools/katalog/llm/`: scored once on 14 Dec 2026 by Claude Haiku 5.5 running as a subagent in Claude Code (no API call, so no fixed temperature), for the 300 best-known items per category and all hand-list items. 950 further words for the word list were written and scored by Claude Sonnet as a subagent; six that hit the privacy warning list were dropped. The files are frozen; nothing is scored at runtime. All other items get their scores from metadata rules in `tools/katalog/vektoren.py`.
