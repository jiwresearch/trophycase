# GAME_DATA.md — NFL data for the bar game

Branch `game-data`, made from `fix-awards` (2e6eb7b; FIX_AWARDS.md is written). Nothing is merged and nothing is pushed.
Built and checked on Sunday, Dec 20, 2026.

| Commit | What |
|---|---|
| 8f757ce | Part A1: franchise names over time |
| bbfdaaf | Part A2: college code, the per-player college list, Miami and five other spellings |
| 85b9782 | Part B: status and jersey numbers on every NFL stint |
| b156306 | Part C, plus A2a: active_weeks, stints from the weekly rosters, colleges applied to the rooms |
| cc1b948 | Part D: `data/game/nfl/pit.json` |

Every change is made in a build script; the built files are outputs of those scripts. One exception: the college change was
applied to `data/nfl.json` and two room shards as a difference on top of the committed rooms. That is the same method
FIX_AWARDS.md used, and the reason is the same: a full NFL rebuild doesn't reproduce today's files (about 1,000 fields drift,
and 9 ids are renamed). The script compares two clean builds, before and after the change, and copies across only the
college differences. Where a committed room no longer holds the "before" value, it is left alone.

## Part A — quick fixes

### 1. Franchise names (`data/model/team.json`)
`build_entities.py` now reads each NFL team's own infobox ("Infobox NFL team"):
- the `hist_misc`, `hist_misc2` and `hist_misc3` lists of earlier names, with their years;
- `hist_yr`, the years under the current name. The last span is open-ended.

| | Before | After |
|---|---|---|
| Current franchises with no name history | 19 | 0 |
| Current franchises whose last name is open-ended and is the current name | 6 of 32 | **32 of 32** |
| Franchises wrong or cut short | Bears, Colts, Chiefs, Patriots, Eagles, Steelers, Chargers, Rams | — |

- **Washington:** Boston Braves 1932, Boston Redskins 1933–36, Washington Redskins 1937–2019, Washington Football Team
  2020–21, **Washington Commanders 2022–**.
- **Pittsburgh:** Pirates 1933–39, Steelers 1940–42, Phil-Pitt Steagles 1943, Card-Pitt 1944, Steelers 1945–.

Only `team.json` changed, and `check_model.py origin/main` passes.

### 2a. Rooms from 2010 on with no college: 492 → 456
**The premise didn't hold: 482 of the 492 do not have a college in `players.csv`.** For those players the
`college_name` column holds the text `NA`, which is how nflverse writes a missing value; it does so in 475 rows of
`players.csv` and in the 2025–26 season rosters. The build was reading `NA` as a college name. That hid the Wikipedia
fallback, and the room ended up as "—".

Fixes (`nfl_rosters.py`):
- `NA` counts as missing.
- A player is also matched to `players.csv` by Elias id (Al-Jay Henderson).
- A college still missing after that is filled from the weekly rosters' college column.

**36 rooms from 2010 on gained a college.** The other **456 have no college anywhere on disk.** None of the season rosters,
weekly rosters or `players.csv` has one, and only 4 of them have a Wikipedia article. Most are 2026 (179), 2025 (126) and
2016 (141) practice-squad and fringe players.

### 2b. Colleges as a list per player, each tied to an id
- **New file:** `data/model/person_college.json`, written by `build_entities.py`. It covers 27,119 NFL rooms, featured rooms
  included. Shape: `{room: {"colleges": [[college id or null, name], ...], "order": ...}}`.
- **Order:** where the player's own Wikipedia infobox lists the schools, the list follows it; infoboxes list schools in the
  order attended. That covers 1,637 rooms. For 1,490 rooms the only list is nflverse's, which is not known to be in that
  order, and the `order` field says so.
- **None:** 79 rooms say "No College" or "None". They are stored as `{"colleges": [], "none": true}`, which means none,
  not unknown. "Unknown" is treated as missing.
- **Infobox reading:** the reader (`wiki_awards.school_list`) now keeps every school in the infobox, one per link. For
  example, "Clemson (2020–21) / South Florida (2022)" becomes ["Clemson", "South Florida"]. It no longer keeps only the
  first.
- **Effect on rooms:** 433 rooms gained a second school, for example arnie-herber "Wisconsin; Regis" and art-donovan
  "Notre Dame; Boston College".
- **Single school:** a room with one school keeps the exact spelling it had.
- **Draft lines in stories** still name one school. Two room texts changed: oscar-roan ("out of SMU; UCLA" → "out of SMU")
  and terry-metcalf ("out of Long Beach State &" → "out of Long Beach State").

### 2c. College names with no id
- **"Miami": settled for all 432 rooms.** Before, 7 were unresolved: michael-jackson-2019, eddie-brown-1985,
  jack-del-bello, jacolby-george, jeff-feagles, rick-tuten and tom-smith.
  - The rule: in nflverse's players table, plain "Miami" is always the University of Miami (Florida). Ohio's school is
    written "Miami (Ohio)" or "Miami, O." (64 rows).
  - Evidence: all 76 plain-"Miami" rows that carry a conference say ACC; none say MAC.
  - So a room whose players-table entry says plain "Miami" is linked to university-of-miami (354 links). The source is
    marked "nflverse spelling".
  - Old roster-only players whose own article says Miami (Ohio) stay with miami-university.
  - Now: 409 University of Miami, 23 Miami University.
  - The "165 recent players" in the brief are all the Florida school; none are Ohio's.
- **Hand decisions,** added to `data/model_decisions.json` (`college_names`):

| Name | Decision | Evidence |
|---|---|---|
| Hawaii | University of Hawaiʻi at Mānoa | 107 of 110 checked players. Hilo is written "Hawaii–Hilo". The 3 that pointed at the system now point at Mānoa (Jim Mills, John Hoffman, Raphel Cherry all played at Mānoa). |
| Southern Illinois | SIU Carbondale | 55 of 58. The 2 that pointed at the system (Kevin House, Sam Silas) played at Carbondale. |
| South Dakota | University of South Dakota | 33 of 34 |
| Northwest Mississippi CC | Northwest Mississippi Community College | exact name |
| Mesa CC | Mesa Community College | exact name |

- **Not settled (I didn't guess).** These remain in `review.json` → college, 140 names in all. The largest:

| Name | Rooms | Why it's open |
|---|---|---|
| Northeast Oklahoma | 32 | could be NEO A&M or Northeastern State; not in the college table |
| Glendale Community College | 15 | California or Arizona |
| Middle Georgia College | 6 | — |
| Kemper Military Junior College | 6 | — |
| West Hills Community College | 6 | — |
| Southwestern | 6 | several schools have this name |
| Regina | 5 | — |
| Western Ontario | 5 | — |
| Tallahassee CC | 5 | — |
| Lambuth | 4 | — |

  Others: Dean JC, Florida CC at Jacksonville, Iowa Central CC-Eagle Grove, Manitoba, McMurry, Northwestern College (Ia),
  Calgary, College of the Desert, Concordia College (several), Doane. **205 rooms** have at least one college with no id.

**College counts:**

| | Before | After |
|---|---|---|
| Player-college links settled | 38,689 / 39,068 | 39,282 / 39,599 |
| College names in review | 147 | 140 |

## Part B — status and jersey numbers on stints
Every row of `data/model/stint/nfl.json` now has two more columns:
- `status`: every nflverse roster status for that team-season. The codes are explained in `status_codes` in the same file.
- `jerseys`: every number worn for that team that season.

The rule for who gets a stint is unchanged. Rows that are only CUT, DEV (practice squad), RET, UFA or RFA still don't
make a stint from the season rosters, but the status is stored, so such players can be told apart later.

**Jersey numbers.** The first good season is **1996**:

| Season | Rows with a number |
|---|---|
| 1920–1985 | about 0% (written as 0) |
| 1986 | 13% |
| 1988–1995 | 1–19% |
| **1996** | **99%** |
| 1996–2026 | 98–100% |

Your 1975-empty / 1999-full reading is right, and the switch happens in 1996. A 0 counts as a real number only from 2023,
when the NFL allowed it. 2,119 stints have two or more numbers.

## Part C — players cut mid-season (2010–2026)

**Download.** 17 files from nflverse-data release `weekly_rosters` went into `data-raw/weekly/` (which git ignores).
- Total: **222,304,697 bytes (212 MB)**, under the 1 GB limit.
- This was the only network access in the job.

| File | Bytes |
|---|---|
| roster_weekly_2010.csv | 9,235,707 |
| roster_weekly_2011.csv | 9,209,943 |
| roster_weekly_2012.csv | 9,418,388 |
| roster_weekly_2013.csv | 9,719,304 |
| roster_weekly_2014.csv | 9,934,776 |
| roster_weekly_2015.csv | 10,200,469 |
| roster_weekly_2016.csv | 11,053,490 |
| roster_weekly_2017.csv | 16,354,824 |
| roster_weekly_2018.csv | 16,911,307 |
| roster_weekly_2019.csv | 16,896,085 |
| roster_weekly_2020.csv | 14,559,580 |
| roster_weekly_2021.csv | 15,499,086 |
| roster_weekly_2022.csv | 15,137,280 |
| roster_weekly_2023.csv | 14,994,700 |
| roster_weekly_2024.csv | 15,314,124 |
| roster_weekly_2025.csv | 15,674,308 |
| roster_weekly_2026.csv | 12,191,326 |

**active_weeks.** This new stint column applies to 2010 on; it is null before. It counts the weeks a player was on the
active roster for a regular-season or playoff game (REG, WC, DIV, CON, SB). The statuses that count are ACT, and INA
(on the 53-man roster but declared inactive that game). **It is not games played.**
- 3,318 stints from 2010 on have 0 active weeks: injured reserve all year, and the like.
- 137 weekly rows have no gsis id or birth date and were skipped.

**Stints added: 3,903.** Each is a player who was active for at least a week but who, in the season rosters, is cut, on
the practice squad, or missing from that team-season. The source is marked as the weekly-roster release.

Season-roster status of the added stints: not in the season rosters 1,797, DEV 1,489, CUT 608, RET 9.

| Season | Added |
|---|---|
| 2010 | 0 |
| 2011 | 0 |
| 2012 | 0 |
| 2013 | 0 |
| 2014 | 0 |
| 2015 | 0 |
| 2016 | 418 |
| 2017 | 235 |
| 2018 | 254 |
| 2019 | 275 |
| 2020 | 373 |
| 2021 | 498 |
| 2022 | 376 |
| 2023 | 347 |
| 2024 | 376 |
| 2025 | 386 |
| 2026 | 365 |

**2010–2015 add nothing, and this is not a bug.** For those years nflverse's weekly files list exactly the player-teams in
the season files: 2,120 of 2,120 in 2012, for example. They appear to be built from the same source, so they hold no extra
cut players. The real week-by-week data starts in 2016.

**Ten to check by eye:**

| Player | Room | Team-season | Active weeks | Season-roster status |
|---|---|---|---|---|
| Griff Whalen | griff-whalen | New England Patriots 2016 | 1 | CUT |
| D.J. White | d-j-white | Kansas City Chiefs 2017 | 8 | not in the season rosters |
| Erik Swoope | erik-swoope | Indianapolis Colts 2018 | 11 | DEV |
| Bennie Fowler | bennie-fowler | New York Giants 2019 | 9 | CUT |
| Brandin Bryant | brandin-bryant | Buffalo Bills 2020 | 1 | DEV |
| Rodney Smith | rodney-smith-2020 | Carolina Panthers 2021 | 2 | not in the season rosters |
| Nickell Robey-Coleman | nickell-robey-coleman | Las Vegas Raiders 2022 | 3 | DEV |
| Chris Blair | chris-blair | Atlanta Falcons 2023 | 1 | DEV |
| Jonathan Harris | jonathan-harris | Carolina Panthers 2024 | 8 | not in the season rosters |
| Pat O'Connor | pat-o-connor | Detroit Lions 2025 | 9 | DEV |

## Part D — `data/game/nfl/pit.json`
`tools/build_game_nfl.py pit` builds it. It runs only for franchises in `FRANCHISES`, which is `pit` alone.
**I stopped here and did not build the other 31.**

- **Size:** 492,397 bytes, **490 players**. That is everyone with a Steelers stint from 2010 on, featured rooms
  included (Ryan Switzer). 90 of their Steelers stints come from the weekly rosters.
- **Top of the file:**
  - `schema` 1, `built` 2026-12-20, `franchise`, current `name`, `from` 2010;
  - a `credit` line: nflverse CC BY 4.0, Wikipedia CC BY-SA 4.0, Wikidata CC0;
  - `sources` (links) and `checked` dates;
  - `notes` explaining active_weeks, numbers, steeler_years and the status codes.
- **Per player:**
  - id, name and position. Featured rooms have no position, so it comes from nflverse's players table.
  - `team`: seasons, active_weeks total and by season, numbers worn for the Steelers, and status by season.
  - `colleges`, `colleges_order` and `no_college`.
  - `other_teams`: [franchise id, current name, first season, last season], in career order.
  - `awards`: name, level, years, and `steeler_years`. steeler_years is null for awards that aren't for a season, such
    as halls of fame or a retired number.
  - `draft`: year, round and pick, or `undrafted: true`. The source is nflverse's players table, or the infobox where that
    is missing.
  - `known`: the parts of a "how well known" score, kept apart: seasons_with_team, pro_bowls, first_team_all_pro,
    second_team_all_pro, draft_round, draft_pick, undrafted, position.
  - `same_name`: other rooms with the same name, in this file and in the league. It is null when there are none.
  - `ids`: PFR, Wikidata and Wikipedia ids.
- **Gaps:**
  - 4 have no draft information: alfonzo-graham, dorian-brooks, joseph-cheek, rod-williams. They have no ids and no unique
    players-table match.
  - 157 are undrafted.
  - 3 have no number: antonio-crawford 2017, karlos-williams 2016, kevin-anderson 2016. All three were on reserve or not
    with the team all season.
  - 41 have a same-name flag; one pair is inside the file: brandon-johnson and brandon-johnson-2022.

### Five sample records
**Star — T.J. Watt**
```json
{
 "id": "t-j-watt",
 "name": "T.J. Watt",
 "position": "LB",
 "team": {
  "seasons": [
   2017,
   2018,
   2019,
   2020,
   2021,
   2022,
   2023,
   2024,
   2025,
   2026
  ],
  "active_weeks": 163,
  "active_weeks_by_season": {
   "2017": 17,
   "2018": 16,
   "2019": 16,
   "2020": 18,
   "2021": 18,
   "2022": 10,
   "2023": 18,
   "2024": 18,
   "2025": 18,
   "2026": 14
  },
  "numbers": [
   90
  ],
  "status_by_season": {
   "2017": [
    "ACT"
   ],
   "2018": [
    "ACT"
   ],
   "2019": [
    "ACT"
   ],
   "2020": [
    "ACT",
    "INA"
   ],
   "2021": [
    "ACT",
    "INA"
   ],
   "2022": [
    "ACT",
    "RES"
   ],
   "2023": [
    "ACT",
    "INA"
   ],
   "2024": [
    "ACT"
   ],
   "2025": [
    "ACT",
    "INA"
   ],
   "2026": [
    "ACT"
   ]
  }
 },
 "colleges": [
  [
   "university-of-wisconsin-madison",
   "Wisconsin"
  ]
 ],
 "colleges_order": "one school",
 "no_college": false,
 "other_teams": [],
 "awards": [
  {
   "award": "NFL Defensive Player of the Year",
   "level": "pro",
   "years": [
    2021
   ],
   "steeler_years": [
    2021
   ]
  },
  {
   "award": "First-team All-Pro",
   "level": "pro",
   "years": [
    2019,
    2020,
    2021,
    2023
   ],
   "steeler_years": [
    2019,
    2020,
    2021,
    2023
   ]
  },
  {
   "award": "Second-team All-Pro",
   "level": "pro",
   "years": [
    2019,
    2024
   ],
   "steeler_years": [
    2019,
    2024
   ]
  },
  {
   "award": "Pro Bowl",
   "level": "pro",
   "years": [
    2018,
    2019,
    2020,
    2021,
    2022,
    2023,
    2024,
    2025
   ],
   "steeler_years": [
    2018,
    2019,
    2020,
    2021,
    2022,
    2023,
    2024,
    2025
   ]
  },
  {
   "award": "Butkus Award",
   "level": "college",
   "years": [
    2020
   ],
   "steeler_years": []
  },
  {
   "award": "PFWA All-Rookie Team",
   "level": "other",
   "years": [
    2017
   ],
   "steeler_years": [
    2017
   ]
  },
  {
   "award": "All-American",
   "level": "college",
   "years": [
    2016
   ],
   "steeler_years": []
  },
  {
   "award": "First-team All-Big Ten",
   "level": "other",
   "years": [
    2016
   ],
   "steeler_years": []
  }
 ],
 "draft": {
  "year": 2017,
  "round": 1,
  "pick": 30,
  "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"
 },
 "known": {
  "seasons_with_team": 10,
  "pro_bowls": 8,
  "first_team_all_pro": 4,
  "second_team_all_pro": 2,
  "draft_round": 1,
  "draft_pick": 30,
  "undrafted": false,
  "position": "LB"
 },
 "same_name": null,
 "ids": {
  "pro_football_reference": "WattT.00",
  "wikidata": "Q27671277",
  "wikipedia": "T. J. Watt"
 }
}
```

**Journeyman — Nick Vannett** (9 other franchises)
```json
{
 "id": "nick-vannett",
 "name": "Nick Vannett",
 "position": "TE",
 "team": {
  "seasons": [
   2019
  ],
  "active_weeks": 13,
  "active_weeks_by_season": {
   "2019": 13
  },
  "numbers": [
   88
  ],
  "status_by_season": {
   "2019": [
    "ACT"
   ]
  }
 },
 "colleges": [
  [
   "ohio-state-university",
   "Ohio State"
  ]
 ],
 "colleges_order": "one school",
 "no_college": false,
 "other_teams": [
  [
   "nfl-seattle-seahawks",
   "Seattle Seahawks",
   2016,
   2019
  ],
  [
   "nfl-denver-broncos",
   "Denver Broncos",
   2020,
   2020
  ],
  [
   "nfl-new-orleans-saints",
   "New Orleans Saints",
   2021,
   2022
  ],
  [
   "nfl-new-york-giants",
   "New York Giants",
   2022,
   2022
  ],
  [
   "nfl-los-angeles-chargers",
   "Los Angeles Chargers",
   2023,
   2023
  ],
  [
   "nfl-tennessee-titans",
   "Tennessee Titans",
   2024,
   2024
  ],
  [
   "nfl-los-angeles-rams",
   "Los Angeles Rams",
   2025,
   2025
  ],
  [
   "nfl-minnesota-vikings",
   "Minnesota Vikings",
   2025,
   2025
  ],
  [
   "nfl-baltimore-ravens",
   "Baltimore Ravens",
   2026,
   2026
  ]
 ],
 "awards": [
  {
   "award": "National Championship",
   "level": "other",
   "years": [
    2015
   ],
   "steeler_years": []
  }
 ],
 "draft": {
  "year": 2016,
  "round": 3,
  "pick": 94,
  "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"
 },
 "known": {
  "seasons_with_team": 1,
  "pro_bowls": 0,
  "first_team_all_pro": 0,
  "second_team_all_pro": 0,
  "draft_round": 3,
  "draft_pick": 94,
  "undrafted": false,
  "position": "TE"
 },
 "same_name": null,
 "ids": {
  "pro_football_reference": "VannNi00",
  "wikidata": "Q22279405",
  "wikipedia": "Nick Vannett"
 }
}
```

**Cut mid-season — Adetokunbo Ogundeji** (2024. The season rosters list him only as CUT; the weekly rosters have him active
for 3 weeks, so the stint was added.)
```json
{
 "id": "adetokunbo-ogundeji",
 "name": "Adetokunbo Ogundeji",
 "position": "LB",
 "team": {
  "seasons": [
   2024
  ],
  "active_weeks": 3,
  "active_weeks_by_season": {
   "2024": 3
  },
  "numbers": [
   48
  ],
  "status_by_season": {
   "2024": [
    "ACT",
    "CUT",
    "DEV"
   ]
  }
 },
 "colleges": [
  [
   "university-of-notre-dame",
   "Notre Dame"
  ]
 ],
 "colleges_order": "one school",
 "no_college": false,
 "other_teams": [
  [
   "nfl-atlanta-falcons",
   "Atlanta Falcons",
   2021,
   2023
  ]
 ],
 "awards": [],
 "draft": {
  "year": 2021,
  "round": 5,
  "pick": 182,
  "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"
 },
 "known": {
  "seasons_with_team": 1,
  "pro_bowls": 0,
  "first_team_all_pro": 0,
  "second_team_all_pro": 0,
  "draft_round": 5,
  "draft_pick": 182,
  "undrafted": false,
  "position": "LB"
 },
 "same_name": null,
 "ids": {
  "pro_football_reference": "OgunAd01",
  "wikidata": "Q105357940",
  "wikipedia": "Ade Ogundeji"
 }
}
```

**Transfer — Cordarrelle Patterson** (junior college, then Tennessee, in the order his article gives)
```json
{
 "id": "cordarrelle-patterson",
 "name": "Cordarrelle Patterson",
 "position": "WR",
 "team": {
  "seasons": [
   2024
  ],
  "active_weeks": 18,
  "active_weeks_by_season": {
   "2024": 18
  },
  "numbers": [
   84
  ],
  "status_by_season": {
   "2024": [
    "ACT",
    "INA"
   ]
  }
 },
 "colleges": [
  [
   "hutchinson-community-college",
   "Hutchinson CC"
  ],
  [
   "university-of-tennessee",
   "Tennessee"
  ]
 ],
 "colleges_order": "as the player's own article lists them",
 "no_college": false,
 "other_teams": [
  [
   "nfl-minnesota-vikings",
   "Minnesota Vikings",
   2013,
   2016
  ],
  [
   "nfl-las-vegas-raiders",
   "Las Vegas Raiders",
   2017,
   2017
  ],
  [
   "nfl-new-england-patriots",
   "New England Patriots",
   2018,
   2018
  ],
  [
   "nfl-chicago-bears",
   "Chicago Bears",
   2019,
   2020
  ],
  [
   "nfl-atlanta-falcons",
   "Atlanta Falcons",
   2021,
   2023
  ]
 ],
 "awards": [
  {
   "award": "Super Bowl Champion",
   "level": "pro",
   "years": [
    2018
   ],
   "steeler_years": []
  },
  {
   "award": "First-team All-Pro",
   "level": "pro",
   "years": [
    2013,
    2016,
    2019,
    2020
   ],
   "steeler_years": []
  },
  {
   "award": "Second-team All-Pro",
   "level": "pro",
   "years": [
    2015,
    2018,
    2019
   ],
   "steeler_years": []
  },
  {
   "award": "Pro Bowl",
   "level": "pro",
   "years": [
    2013,
    2016,
    2019,
    2020
   ],
   "steeler_years": []
  },
  {
   "award": "NFL 2010s All-Decade Team",
   "level": "pro",
   "years": [],
   "steeler_years": null
  },
  {
   "award": "PFWA All-Rookie Team",
   "level": "other",
   "years": [
    2013
   ],
   "steeler_years": []
  },
  {
   "award": "First-team All-SEC",
   "level": "other",
   "years": [
    2012
   ],
   "steeler_years": []
  },
  {
   "award": "All-American",
   "level": "college",
   "years": [
    2010,
    2011
   ],
   "steeler_years": []
  }
 ],
 "draft": {
  "year": 2013,
  "round": 1,
  "pick": 29,
  "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"
 },
 "known": {
  "seasons_with_team": 1,
  "pro_bowls": 4,
  "first_team_all_pro": 4,
  "second_team_all_pro": 3,
  "draft_round": 1,
  "draft_pick": 29,
  "undrafted": false,
  "position": "WR"
 },
 "same_name": null,
 "ids": {
  "pro_football_reference": "PattCo00",
  "wikidata": "Q5169899",
  "wikipedia": "Cordarrelle Patterson"
 }
}
```

**Same name — Brandon Johnson** (two different Steelers named Brandon Johnson, plus a third in the league)
```json
{
 "id": "brandon-johnson-2022",
 "name": "Brandon Johnson",
 "position": "WR",
 "team": {
  "seasons": [
   2024,
   2026
  ],
  "active_weeks": 6,
  "active_weeks_by_season": {
   "2024": 3,
   "2026": 3
  },
  "numbers": [
   82,
   89
  ],
  "status_by_season": {
   "2024": [
    "ACT",
    "DEV"
   ],
   "2026": [
    "ACT",
    "DEV"
   ]
  }
 },
 "colleges": [
  [
   "university-of-tennessee",
   "Tennessee"
  ],
  [
   "university-of-central-florida",
   "UCF"
  ]
 ],
 "colleges_order": "as the player's own article lists them",
 "no_college": false,
 "other_teams": [
  [
   "nfl-denver-broncos",
   "Denver Broncos",
   2022,
   2023
  ]
 ],
 "awards": [],
 "draft": {
  "undrafted": true,
  "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"
 },
 "known": {
  "seasons_with_team": 2,
  "pro_bowls": 0,
  "first_team_all_pro": 0,
  "second_team_all_pro": 0,
  "draft_round": null,
  "draft_pick": null,
  "undrafted": true,
  "position": "WR"
 },
 "same_name": {
  "in_file": [
   "brandon-johnson"
  ],
  "in_league": [
   "brandon-johnson-2025",
   "brandon-johnson"
  ]
 },
 "ids": {
  "pro_football_reference": "JohnBr23",
  "wikidata": "Q115805150",
  "wikipedia": "Brandon Johnson (wide receiver)"
 }
}
```

## Checks
- `tools/exclude_russia.py`: removed 0 everywhere; no file changed.
- `tools/check_puzzles.py`: passes (exit 0). 364 automatic picks settled to 2027-12-18; 14 puzzles scheduled.
- `tools/check_model.py origin/main`: passes (exit 0).
- **Rooms changed vs `fix-awards`:** 472 NFL rooms' college field, and 2 room texts (oscar-roan, terry-metcalf). No other
  field and no other wing changed.
- **Puzzle answers: none changed.** Today's (Dec 20, eddie-mathews) and tomorrow's (johnny-mize) are untouched.
  - Five future automatic picks are rooms that gained a second school: otis-wilson 2027-02-15, bob-st-clair 2027-07-08,
    art-donovan 2027-07-11, arnie-herber 2027-07-26, cal-hubbard 2027-11-29.
  - Their answers are the same. Their automatic "College:" clue will read e.g. "College: Wisconsin; Regis".

## Open questions
1. **College display.** The page shows a wing room's college string as one hub link, so "Wisconsin; Regis" becomes one
   link. That was already the case for 2,682 rooms and is now the case for 3,127. Should the page split on "; " (a page
   change I didn't make), or use `person_college.json`?
2. **Inactive weeks.** Should INA (on the 53-man roster but inactive for the game) count toward active_weeks? I counted it.
   213 added stints rest only on INA weeks. Leaving INA out would drop those stints and lower active_weeks.
3. **Aaron Rodgers.** He shows as a Steeler in 2025 and 2026: 28 active weeks, and 2026 status ACT, then CUT. That is
   what nflverse's 2026 files say; worth a look by eye.
4. **"—" in the page.** A room with "—" for college shows "None" on the page (`a.college==="—"?"None"`), but "—" means
   *unknown* for the 456 rooms in 2a. The page can't tell unknown from none. `person_college.json` can: `none: true`
   versus no entry.
5. **The 140 unsettled college names** listed in 2c.

## Model repo and jobs
- **Model repo** (`~/Downloads/trophycase-model`). The baseline at the start was c63087d; it is now a1a08c0. The commits in
  between:
  - e1f25fb "Paper bets 21:19" and cc9eeb9 "Lines 21:25": the scheduled jobs.
  - a1a08c0: the separate, requested alias fix in `data/odds_name.csv` ("GW Revolutionaries" → 96 George Washington,
    "UMKC Kangaroos" → 130 Kansas City). It was pushed after the 9:25 pm pull had committed.
  - This job (game-data) touched nothing there. Its working tree is clean.
- **~/.trophycase-jobs:** of the 12 files hashed at the start, only `dispatch.log` changed, because the 9:25 pm dispatch
  appended its line. No script or plist changed. launchd jobs are untouched.
- **Nothing pushed from trophycase.** origin has main = 795f5d7 (unchanged) and no `fix-awards` or `game-data` branch.
