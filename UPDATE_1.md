# Update 1: first full data update, with the bar game page

Dec 23, 2026, on branch `game-data`. No CBBD or Odds API calls, no downloads, `tools/load_cbb.py` not run. Every build ran with the network blocked (`sandbox-exec … (deny network*)`). Nothing in `~/Downloads/trophycase-model`, `~/.trophycase-jobs` or launchd was touched by this section.

## Part 0: the bar game page
`play/index.html` (Roll Call), committed unedited as "Bar game page: Roll Call at /play/" (b5347c6). It adds **one file, 29,399 bytes**. It reads `../data/game/nfl/<code>.json` and `<code>-pre2010.json`.

## Part 1: starting point
- origin/main = 8956671, and game-data contains it. No stop.
- Baseball inputs on disk: **none of the four** (`data-raw/geo/us_cities.csv`, Lahman `Schools.csv`, Lahman `Pitching.csv`, the `geonamescache` package). So baseball was not rebuilt; every baseball file is exactly as committed.

## Part 2: featured rooms, Super Bowl years by season
Today's answer (darnell-wright) and tomorrow's (walter-jones) are not among the ten, so none was skipped. Bowl-game years are left as they are; stories are unchanged (they tell the year it happened).

| room | before | after |
|---|---|---|
| joe-gilliam | 1975, 1976 | 1974, 1975 |
| chuck-howley | ring 1972; Super Bowl MVP 1971 | ring 1971; MVP 1970 |
| rod-martin | 1981, 1984 | 1980, 1983 |
| jeff-hostetler | 1987, 1991 | 1986, 1990 |
| troy-brown | 2002, 2004, 2005 | 2001, 2003, 2004 |
| ahmad-bradshaw | 2008, 2012 | 2007, 2011 |
| albert-mcclellan | 2013, 2019 | 2012, 2018 |
| byron-leftwich | player 2009; coordinator 2021 | 2008; 2020 |
| bruce-irvin | XLVIII 2014 | 2013 |
| vinny-curry | LII 2018 | 2017 |

Side effect: check_awards loses one problem ("Super Bowl MVP 1971: 2 winners, chuck-howley and roger-staubach"). Commit c3d4a66.

## Part 3: the full rebuild
Football and basketball in full, using the person register; hockey and Olympics were rebuilt to see if they change. Build order nfl → hoops → nhl → olympics, then `exclude_russia.py`.

### Rooms added and removed
- **Added (5, all NFL 2026 signings in the Dec 17 rosters):** aidan-keanaaina (Lions), jackson-acker, joshua-pitsenberger, kc-eziomume, spencer-triplett.
- **Removed (2, expected):** dick-conn-2010, john-babinecz-2010. Both stay in `person.json`, now marked `alias_of`, and are never reused. The real players have rooms, so two `merge` entries in `data/room_fixes.json` make `data/aliases.json` send the old links to **dick-conn** and **john-babinecz**.
- **No other id changed in any wing.** Register: 98,458 → 98,463 entries.

### Fields changed, by wing and cause (rooms in both builds)

| wing | cause | changes | |
|---|---|---|---|
| NFL | newer raw files (Dec 17 nflverse), the stable-build fixes, code never applied in full | **2,143 in 1,002 rooms**: src 584, teams 257, jersey 232, era 202, grp 199, room text 196, born/region/lat/lon 88 each, awards 88, college 18, name 10, wv 4, pos 1 | dry run: 2,072 + 56 + 28 = 2,156 in about 1,000 rooms |
| NFL | new fix today: tony-washington | 1 room: src, birthplace and pin removed (they were the linebacker's) | see below |
| basketball | code committed after the last build | 8 in 7 rooms (room text 4, awards 2, teams 1, wv 1) | dry run: 10 in 9 |
| hockey | stable-build fix: Olympic medals in (year, color) order instead of set order | **order only** in 52 rows: no award, year or count changes | dry run said 0; the committed file happened to hold a set order |
| Olympics | none | 0 | identical |
| baseball | not rebuilt (inputs missing) | 0 | as committed |

**New fix found in this rebuild:** the Dec 17 raw files tie the WR **tony-washington** (Appalachian State; Jaguars and Patriots, 2015–2017) to the Wikipedia article about the linebacker (Oregon; Texans and Titans), who is `tony-washington-2016`. A `wrong_link` entry in `data/room_fixes.json` puts back the roster facts and his own Pro-Football-Reference page (WashTo00). Without it, review.json flagged him twice (article teams don't match; shared Wikidata id with tony-washington-2016). With it, both flags are gone.

**Code change:** `tools/build_entities.py` skips a `merge` entry with no `drop_source`. The two new merges have none, because the dropped rooms had no source link.

### Ten examples to check by eye
1. **aiden-fisher**: Houston Texans → Kansas City Chiefs; era "2026" → "2026–present".
2. **aaron-rodgers**: era "2005–present" → "2005–2026".
3. **a-j-cruz**: gains birthplace Lake Forest, CA and a Wikipedia link.
4. **a-j-haulcy**: name "A.J. Haulcy" → "AJ Haulcy" (id kept).
5. **malick-meiga**: Seattle Seahawks → Miami Dolphins; jersey 83 → 35.
6. **walt-zirinsky**: "AFL Championship 1947" → "AFL Championship (1946–1950 league) 1947".
7. **mark-clayton**: Pro Bowl "1985" → "1984–1986, 1988, 1991".
8. **drew-ferris**: gains birthplace Carlsbad, CA and a Wikipedia link.
9. **kenny-kadji** (basketball): "Basketball Löwen Braunschweig" → "Phantoms Braunschweig".
10. **dick-conn-2010**: the old link opens **dick-conn** (the 1974–1979 defensive back).

### Two builds, same output
Two fresh builds, each in its own clean worktree with the final `room_fixes.json`, were **byte-identical** to each other and to the committed result. That covers every wing file, every room shard and `aliases.json`. `person.json` differs only by the two `alias_of` marks, which were added by hand to the register.

## Game files (stints and all 64 files rebuilt)
`build_entities.py` → `build_stints.py` → `build_game_nfl.py` → `build_game_nfl.py --pre2010`.

- **Schema 3 is unchanged.** All 64 files: same header keys, same record keys. Headers changed only in `built`. index.json changed only in byte counts.
- **Records added: 17** (11 players, 0 removed). All come from the newer rosters: aiden-fisher (hou), avery-smith (lac, sea), bishop-fitzgerald (det), demonte-capehart (tb, ten), dillon-bell (cle, min), jacob-de-jesus (kc), joey-aguilar (ari), malcolm-dewalt-iv (atl, car), robert-henry-jr (sea, was), tanner-arkin (gb, ne), tj-quinn (atl).
- **The 5 new 2026 rooms are in no game file.** They have no stint, because the stint build leaves out cut, practice-squad and retired seasons (that count rose from 10,240 to 10,268).
- **Records changed: 173 (101 players)**, by cause:

| cause | records | players (examples) |
|---|---|---|
| outside ids from the rebuilt rooms' links (newer raw files): `ids`, and `draft` where the PFR id now finds a draft entry | 94 records, 60 players | a-j-cruz, akil-blount, anthony-dable, anthony-lucas, basil-okoye, billy-baber, chad-brown, deandre-johnson, diego-fagot, gabe-hall, gregg-briggs, jon-brown, marcus-harris, mike-hughes, rod-williams, samuel-giguere, tony-washington (WashTo00 back on the WR, his draft entry with it), trevor-reid … |
| awards from the rebuilt rooms (All-American years, Pro Bowl years, the 1946–1950 AFL, code never applied in full) | 77 records, 41 players | al-brosky, bo-jackson, brock-bowers, charles-woodson, chris-spielman, ed-reed, jim-parker, john-hannah, lee-roy-selmon, leon-lett, mark-clayton, randy-white, tim-brown, ty-law, vince-young … |
| Part 2 featured Super Bowl years | 3 records, 2 players | joe-gilliam (pit-pre2010), chuck-howley (chi-pre2010, dal-pre2010) |
| names (stable-build renames and newer rosters) | 18 records, 7 players | a-j-haulcy, audric-estime, d-j-wonnum, foley-fatukasi, kenny-dyson, mike-jackson, riley-wilson |
| `same_name` knock-on (the 2010 duplicates gone, or a name change) | 21 records, 10 players | dick-conn, john-babinecz, d-j-johnson(-2005), eric-johnson(-2000/-2001), michael-jackson(-1991), mike-jackson |
| colleges | 11 records, 5 players | armani-taylor-prioleau, john-saunders-jr, marlen-sewell, mookie-moore, robert-coons |
| position | 1 | haggai-ndubuisi (OL → DL) |

A record with several causes is counted under each one. The full per-record list (player, files, changed keys) is in the commit diff. Every changed record traces to a changed room above.

## Part 4: checks
- **check_awards.py:** 128 problems, all of them already there before this update (129 on fix-awards; the one fewer is chuck-howley's MVP). Exit 1 as before. One new note: "team title one season before the era": 69 → 70.
- **exclude_russia.py:** 0 removed, "0 new ids claimed … 98463 in all".
- **check_puzzles.py:** exit 0. `puzzles.json` and `auto_picks.json` are unchanged. **No puzzle answer in the next 14 days changes** (Dec 23 darnell-wright … Jan 5 ozzie-smith).
- **check_model.py:** exit 0.
- **Puzzle athletes whose room changed:**
  - aaron-rodgers (Dec 13, already played): era → 2005–2026;
  - jim-parker (Jan 30): + All-American 1955;
  - chuck-howley (Apr 9): Part 2 years;
  - tim-brown (Apr 20): + All-American 1987;
  - mark-clayton (Jun 3): Pro Bowl 1984–1986, 1988, 1991;
  - charles-woodson (Jun 25): + All-American 1996.

  None is in the next 14 days.
- **inputs.json:** re-checked; only its date changed. No raw file changed since Dec 21, and the four baseball inputs are still listed as missing.

## Step 11: local serve
`python3 -m http.server` at the repo root:
- `/play/`: 200 (29,399 bytes);
- `/data/game/nfl/mia.json`: 200 (597,302);
- `/data/game/nfl/mia-pre2010.json`: 200 (813,426);
- `/data/game/nfl/index.json`: 200.

play/ adds 29,399 bytes to the site.

## Change log (for the working doc)
`claude/working-doc.md` could not be found locally or in Claude Docs, so these lines are kept here to paste in.
- Dec 23: Trophy Case adds `/play/` (Roll Call bar game), reading `data/game/nfl/*.json`.
- Dec 23: first full NFL and basketball rebuild. 5 NFL rooms added, dick-conn-2010 and john-babinecz-2010 now redirect, and about 2,150 room fields changed. The game files were rebuilt (schema 3 unchanged).
- Dec 23: featured rooms file Super Bowl titles by season year.

| inbox | item |
|---|---|
| Game / play page | 17 new records and 173 changed in the NFL game files; schema 3 unchanged. |
| Model | None. The CBB model reads nothing here that changed. |

## HANDOFF (Dec 23, evening: Mac shutting down, Section C not run)

**Done**
- Section A (model repo, pushed; report in its `SECTION_A.md`):
  - A1 late-pull fix (2133d89);
  - A2 availability tags (fa8ccae);
  - A3 Monday diagnostics (workflow + `fyi.trophycase.diagnostics` Mac job; test run 295f745);
  - A4 counts.
- Section B (this file, game-data ff3c999): Parts 0–4 and steps 1–12 above.
- State at shutdown:
  - origin/main = 8956671 (unchanged);
  - game-data = origin/game-data, with a clean tree;
  - model repo clean, nothing unpushed (behind GitHub only by the scheduled "Lines" commits).
  - No local server or build is left running.

**Not done**
- **C1:** tonight's "Lines … 21:25" commit was not checked, so the A1 fix is unconfirmed. Tonight's Mac run won't happen if the Mac is off, so check the next night the Mac is on at 9:25 pm.
- **Part 5 (C2–C5):** game-data is not on main, so the live site still has the old data and no /play/.

**To resume Part 5** (late at night, after 11:30 pm Eastern; never alter today's daily answer before then):
1. `cd ~/code/trophycase && git fetch origin && git checkout game-data && git pull --ff-only`
2. Stop if `git rev-parse origin/main` is not 8956671, or if `git merge-base --is-ancestor origin/main game-data` fails (no clean fast-forward). Stop if told to hold.
3. Run `python3 tools/check_puzzles.py` (must exit 0) and confirm that today's and tomorrow's answers equal what the live site shows. If the date has moved on, re-run `python3 tools/check_puzzles.py` on the new days; nothing in this update changes puzzles.json or auto_picks.json.
4. Run `python3 tools/exclude_russia.py`, which should report 0 removed.
5. `git checkout main && git merge --ff-only game-data && git push origin main`, then `git checkout game-data`.
6. Wait for the Pages build (`gh api repos/:owner/:repo/pages/builds/latest`, status "built" for the new sha).
7. Live checks on trophycase.fyi:
   - `data/nfl.json` holds no `dick-conn-2010` or `john-babinecz-2010`;
   - `data/game/nfl/index.json` and `pit.json` load;
   - Heisman 2021 is on bryce-young only;
   - a new room opens (e.g. aidan-keanaaina);
   - `/play/` and `/data/game/nfl/mia-pre2010.json` return 200.
8. Append the result here and confirm that nothing in the model repo or `~/.trophycase-jobs` was changed by Section B.

**To resume C1:** on GitHub, check the model repo for a "Lines <date> 21:25 ET" commit after 9:40 pm on a night the Mac was on. Read only. Add the result to `SECTION_A.md`'s findings.
