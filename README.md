# IPL 2027: strongest teams on paper

A ranking of the 10 IPL 2027 squads after the December 2026 auction, built from ball-by-ball data.

Each team's score is the number of runs per match its best 12 players (impact player included) are worth over 12 average IPL players.

## Results

| # | Team | Total | Batting | Bowling | Biggest contributors |
|---|---|---|---|---|---|
| 1 | RCB | 13.1 | 5.1 | 8.0 | Hazlewood, Kohli, Krunal |
| 2 | SRH | 11.9 | 9.1 | 2.7 | Abhishek, Klaasen, Kishan |
| 3 | MI | 8.9 | 3.1 | 5.8 | Bumrah, Suryakumar, Tilak |
| 4 | KKR | 8.4 | -1.1 | 9.5 | Narine, Varun |
| 5 | GT | 8.3 | 4.2 | 4.0 | Sudharsan, Rashid, Rabada |
| 6 | RR | 7.0 | 5.7 | 1.4 | Sooryavanshi, Archer, Jadeja |
| 7 | DC | 4.5 | 2.4 | 2.2 | KL Rahul, Ashutosh, Axar |
| 8 | PBKS | 3.5 | 2.2 | 1.3 | Shreyas, Priyansh, Gleeson |
| 9 | LSG | 3.3 | 0.3 | 3.1 | Pooran, Kuldeep, Mohsin |
| 10 | CSK | 2.3 | 0.3 | 2.0 | Noor Ahmad, Mhatre |

RCB came first or tied for first in all 10 settings tested, and CSK came last in all 10. MI, KKR and GT are too close to separate. So are PBKS and LSG.

Full output:

- `derived/team_strength.csv`: the table above.
- `derived/best12.csv`: the 12 players picked for each team and the runs each adds.
- `derived/player_ratings_2027.csv`: ratings for all 249 squad players.

## This is not a prediction

The same method was run on the 2023 to 2026 seasons. Strength on paper had almost no link to where teams finished (correlation 0.05). It rated Mumbai strongest before 2026, and they won 4 of 14 league games.

Read the ranking as a description of how the squads look on recent numbers, not as a forecast of the table.

## How it works

1. **Data.** Every ball since January 2021 from the IPL, T20 internationals between full members, and 12 other T20 leagues: 909,053 balls. Source: [Cricsheet](https://cricsheet.org).
2. **Value of a ball.** Runs scored, plus the change in how many more runs the batting side should expect from that point. A wicket costs whatever it really costs at that stage of the innings.
3. **Chases.** For most second-innings balls, half the value comes from how much the ball changed the chance of winning. On average, 1 run is worth 0.86% of win chance in an IPL chase.
4. **Player ratings.** A ridge regression compares each batter and bowler with an average IPL player in the same over. It adjusts for the opposition and for the strength of each league. Recent balls count more (half-life 600 days). Players with little data are pulled toward average.
5. **Best 12.** For each squad, an optimiser picks the 12 players that add the most runs, under these rules:
   - at most 4 overseas players
   - at least 1 wicketkeeper
   - no bowler more than 4 overs, and all 20 overs covered
   - no player more than about 20 to 25% above the balls he normally bats or bowls

## Run it yourself

Needs Python 3.9 or later, `curl` and `unzip`.

```bash
pip install -r requirements.txt
```

```bash
bash run_all.sh
```

That downloads about 60 MB from Cricsheet (870 MB unzipped) and takes about 10 minutes. Run every script from the repo root.

The results here use Cricsheet data downloaded on 16 December 2026. Cricsheet adds matches daily, so a fresh run will give slightly different numbers.

## Files

| File | What it does |
|---|---|
| `scripts/download_data.sh` | Downloads ball-by-ball JSON from Cricsheet |
| `scripts/parse_balls.py` | Turns the JSON into one table of balls |
| `scripts/map_ids.py` | Matches squad names to Cricsheet player ids |
| `scripts/chase.py` | Fits the chase win-probability model |
| `scripts/rate.py` | Player ratings and the best-12 optimiser |
| `scripts/rank.py` | Scores the 10 squads and tests 10 other settings |
| `scripts/backtest.py` | Runs the method on the 2023 to 2026 seasons |
| `scripts/tune.py`, `scripts/test_fix.py`, `scripts/validate_players.py` | Checks used to choose settings, scored on balls from the following season |
| `scripts/rate_v1.py`, `derived/*_v1.csv` | The first version, before chases were target-aware |
| `scripts/build_squads.py` | How the squad list was compiled (needs saved copies of the source pages, which are not in this repo) |
| `derived/squads_raw.csv` | The squads used |

Columns in `player_ratings_2027.csv`:

- `bat`, `bowl`: runs added per ball faced or bowled, against an average IPL player. A value of -0.25 with a weight of 0 means there was no data, so a low default was used.
- `bat_w`, `bowl_w`: how much evidence the rating rests on, in recency-weighted balls.
- `bpm`, `opm`: balls faced and balls bowled per match.
- `pos`: average batting position.

## Squads

Squads are as published on 16 December 2026, the day of the auction. Two published lists agree on every auction buy:

- [India TV](https://www.indiatvnews.com/sports/cricket/ipl-2027-full-squads-of-all-10-teams-after-blockbuster-auction-2026-12-16-1062067)
- [Cricket Times](https://crickettimes.com/2026/12/ipl-2027-auction-complete-squads-of-all-10-teams-after-the-bidding-event/)
- [Wikipedia](https://en.wikipedia.org/wiki/List_of_2027_Indian_Premier_League_personnel_changes), for retentions, trades and nationalities

Marco Jansen, Mitchell Marsh and Liam Livingstone are left out. They withdrew from the IPL after being retained.

## Known limits

- **Auction price is ignored.** Matheesha Pathirana (Rs 28 crore) rates as average on past numbers and misses Mumbai's best 12. Siddharth Joon (Rs 19.75 crore) has no senior matches in the data and gets a low default.
- **Players with no data.** Eight squad players have no balls in the data.
- **No fielding, captaincy or injuries.**
- **Bowling phases.** The model checks how many overs a bowler can bowl, not whether a team has enough death or powerplay bowlers.
- **Small gaps mean little.** A difference of under about one run a match between two players is too close to call.
- **Chase model.** It underrated chasing teams when tested on IPL 2026.

## Credits

Ball-by-ball data is from [Cricsheet](https://cricsheet.org). The raw data is not included in this repo. Download it with the script above.
