Trophy Case: athlete trophy rooms. Live at https://trophycase.fyi

## Daily game schedule
`data/puzzles.json` sets hand-picked puzzles: `"YYYY-MM-DD": {"id": "<room id>", "clues": [five strings], "team": "...", "college": "..."}`.
`team` and `college` are optional and choose which links the solved screen shows. Days not listed use the automatic pick.
Run `python3 tools/check_puzzles.py` before pushing. Athletes in the schedule are held out of the automatic pick, so push schedule changes late at night.

## Finished rooms
`data/curated.json` holds written stories and hand corrections for generated rooms, keyed by room id: `line`, `stories` (`[year, headline, text]`), `add` (extra awards), `set` (fix an award's years or count), `born`, `region`, `lat`, `lon`, `teams`, `era`. The wing builds never touch it. A finished room joins the automatic daily pick unless it is in the schedule.

## Shared tables
`data/model/` holds teams, colleges and places as their own tables, each row with a stable id, a source and a checked date. `external_id.json` ties our ids to Wikidata, Basketball Reference, Pro Football Reference, Lahman and others. Names that did not match cleanly are in `review.json`; none of them were guessed.
Rebuild after any wing build: `python3 tools/fetch_entities.py` (slow, only fetches what is new), `python3 tools/build_entities.py`, then `python3 tools/check_model.py`.
Never delete or edit `data/model/ids.json` by hand: it is what keeps an id meaning the same thing for good.
