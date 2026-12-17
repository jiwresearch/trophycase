Trophy Case: athlete trophy rooms. Live at https://trophycase.fyi

## Daily game schedule
`data/puzzles.json` sets hand-picked puzzles: `"YYYY-MM-DD": {"id": "<room id>", "clues": [five strings], "team": "...", "college": "..."}`.
`team` and `college` are optional and choose which links the solved screen shows. Days not listed use the automatic pick.
Run `python3 tools/check_puzzles.py` before pushing. Athletes in the schedule are held out of the automatic pick, so push schedule changes late at night.

## Finished rooms
`data/curated.json` holds written stories and hand corrections for generated rooms, keyed by room id: `line`, `stories` (`[year, headline, text]`), `add` (extra awards), `set` (fix an award's years or count), `born`, `region`, `lat`, `lon`, `teams`, `era`. The wing builds never touch it. A finished room joins the automatic daily pick unless it is in the schedule.

## Corrections
`data/room_fixes.json` holds corrections to built rooms: wrong source links, garbled names, and rooms merged because they were one person. Each has its reason, source and date. `tools/fix_rooms.py` applies it at the end of every wing build. `data/aliases.json` sends a merged room's old id to the room that stayed, so old links keep working. To correct one room's story, line or trophies, use `data/curated.json` as before.

## Automatic picks
Days without a hand-written puzzle use `data/auto_picks.json`, settled a year ahead by `tools/daily_picks.py`. A room qualifies only if it passes every check listed at the top of that script and is not in `data/model/review.json`. After rebuilding the shared tables run:

    python3 tools/daily_picks.py      # swaps picks that no longer pass; never today's or tomorrow's
    python3 tools/check_puzzles.py    # must pass before every push

## Shared tables
`data/model/` holds the tables every room can join to. Each row has a stable id, a source link and a checked date.

| File | Holds |
|---|---|
| `ids.json` | The id register. Never edit or delete it: it is what keeps an id meaning the same thing for good |
| `place.json`, `team.json`, `college.json`, `league.json` | Towns, franchises (with their names over time), schools, leagues |
| `season.json`, `team_season.json` | A league's year, and a team's year. Winter seasons are named by the year they end |
| `stint/<wing>.json` | Who played for which team in which season: rows of `[person, team_season, role, source]`, each a position in the lists at the top of the file |
| `external_id.json` | Our ids tied to Wikidata, Basketball Reference, Pro Football Reference, Lahman and others |
| `names.json`, `person_link.json` | The wing files' team, college and town names tied to our ids |
| `cbb/` | Men's Division I basketball: teams, games by season, records, AP poll. Appears after the first load |
| `review.json` | Everything that did not match cleanly, with reasons. Nothing in it was guessed or merged |

`data/model_decisions.json` holds calls made by hand (rooms that share an outside id, college spellings). The builds read it and never write it.

Rebuild after any wing build, in this order:

    python3 tools/fetch_entities.py      # slow; only fetches what is new
    python3 tools/build_entities.py
    python3 tools/build_stints.py
    python3 tools/check_model.py         # compares ids with main; must pass
    python3 tools/daily_picks.py
    python3 tools/check_puzzles.py

Football stints need nflverse's `rosters` files in `data-raw/sr/<year>.csv` and its `players.csv` in `data-raw/`.

College basketball comes from CollegeBasketballData.com. Save a free API key, alone on one line, in `~/.cbbd_key`, then run `python3 tools/load_cbb.py` (about 32 calls the first time, 8 a night after that) and `python3 tools/check_model.py`. To tie a school to a college by hand, add it to `cbb_colleges` in `data/model_decisions.json`. `python3 tools/test_load_cbb.py` tests the loader without a key. Odds, lines and predictions never go in this repo.
