#!/usr/bin/env bash
# Rebuild the example series from scratch: downloads the ten Commons photos, then renders.
# Run from the repo root: bash examples/make-demo.sh
set -euo pipefail
S=skills/who-am-i-wrapped/scripts
W=work/demo
mkdir -p $W/photos
cp examples/demo.json $W/answers.json
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:035_Vertical_panorama_of_the_Milky_Way_during_Perseids_seen_from_Oeschinensee_Photo_by_Giles_Laurent.jpg" --name film --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:Winter-wolf-snow_-_West_Virginia_-_ForestWander.jpg" --name animal --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:004_2018_05_14_Extremes_Wetter.jpg" --name weather --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:One_World_Trade_Center_at_blue_hour,_New_York_City.jpg" --name colour --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:Las_w_porannej_mgle,_gmina_Czernich%C3%B3w,_Rudnia%C5%84ski_Park_Krajobrazowy,_20240225_0810_6625.jpg" --name scent --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:Kopenhagen_(DK),_Nyhavn_--_2017_--_1447.jpg" --name city --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:Manhattan_at_night_north_of_Rockefeller_Center_(11226).jpg" --name song --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:Magnolia_(Magnolia)_(15).jpg" --name season --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:Gray_espresso_cup_with_amaretto_1.jpg" --name drink --out $W/photos >/dev/null; sleep 2
python3 $S/find_photo.py get "https://commons.wikimedia.org/wiki/File:D%C3%BClmen,_Umland,_Sonnenaufgang_--_2012_--_8069.jpg" --name word --out $W/photos >/dev/null; sleep 2
cp examples/series.json $W/series.json
python3 $S/series.py $W/series.json --out $W/out
