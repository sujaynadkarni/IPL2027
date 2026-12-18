#!/bin/bash
# Downloads ball-by-ball JSON from Cricsheet (https://cricsheet.org) into data/.
# Usage: bash scripts/download_data.sh            (all 14 sources, about 60 MB zipped, 870 MB unzipped)
#        bash scripts/download_data.sh ipl psl    (only the ones you name)
set -e
cd "$(dirname "$0")/.."
mkdir -p data/zips derived
LEAGUES=${@:-ipl t20s bbl ntb psl cpl sat hnd ilt mlc sma lpl bpl ssm}
for k in $LEAGUES; do
  echo "downloading $k"
  curl -sSL --fail -o "data/zips/$k.zip" "https://cricsheet.org/downloads/${k}_male_json.zip"
  mkdir -p "data/$k"
  unzip -qo "data/zips/$k.zip" -d "data/$k"
  echo "  $(ls "data/$k" | grep -c json) matches"
done
curl -sSL --fail -o data/people.csv https://cricsheet.org/register/people.csv
curl -sSL --fail -o data/names.csv https://cricsheet.org/register/names.csv
echo done
