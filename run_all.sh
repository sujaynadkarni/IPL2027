#!/bin/bash
# Rebuilds everything from scratch. Takes about 10 minutes after the download.
set -e
cd "$(dirname "$0")"
bash scripts/download_data.sh
python3 scripts/parse_balls.py                        # every ball since 2021 -> derived/balls.pkl
python3 scripts/map_ids.py > derived/map_candidates.txt   # match squad names to Cricsheet player ids
python3 scripts/chase.py                              # chase win-probability model -> derived/values.pkl
python3 scripts/rank.py                               # rate players, pick each best 12, rank teams
