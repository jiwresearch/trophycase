# PROGRESS — Trophy Case data work, Dec 21, 2026

Work done only in `~/code/trophycase`.
- No CBBD or Odds API calls; `tools/load_cbb.py` not run; no downloads.
- The model repo, `~/.trophycase-jobs` and launchd were not touched (checked at the end).
- `data-raw/` stays out of git.
- Data changes were applied as before: build twice from the same `data-raw` (old code, new code) and copy only the differences
  onto the committed files.

| Commit | Branch | What |
|---|---|---|
| 8956671 | fix-awards | Walter Payton Man of the Year: winners only |
| 50c9793 | game-data | merge of fix-awards (the one-line `data/nfl.json` conflicted; resolved by re-applying the 18-room change onto game-data's file) |
| 5be616e | game-data | Title years are season years |
| e140ac1 | game-data | All 32 franchise files, schema 2, `index.json` |

## Part 1 — Walter Payton Man of the Year (fix-awards)

### Cause

The user's guess was team nominees. That's true of only 2 rows. Most of the extra rows are a **different award**.

| Cause | Rows | Rooms |
|---|---|---|
| The NFLPA's **Byron "Whizzer" White NFL Man of the Year** (today the Alan Page Community Award). Its infobox name contains "NFL Man of the Year", and the rule in `wiki_awards.py` matched that phrase. | 16 | ray-may 1971, jim-hart 1975, reggie-williams 1985, george-martin 1986, deron-cherry 1988, mark-kelso 1993, nick-lowery 1993, derrick-thomas-1989 1995, bill-brooks 1996, hardy-nickerson 1997, doug-pelfrey 1999, michael-mccrary 2000, nnamdi-asomugha 2009, tony-richardson 2010, charlie-batch 2012, chad-greenway 2015 |
| **Team nominees** written in the player's own infobox | 2 | phil-simms 1993, bryan-scott 2012 (his infobox's source is the Bills' "named the team's nominee" story) |
| **Real co-winners**, flagged only because the check allowed one a year | 3 years | 2000 (Derrick Brooks, Jim Flanigan), 2006 (Drew Brees, LaDainian Tomlinson), 2016 (Larry Fitzgerald, Eli Manning) |

### Fix

- `wiki_awards.py`: a line naming "Whizzer" is now filed as **Byron "Whizzer" White Award (NFLPA)**, under its own name. The 16 rows keep the honour; they just no longer say Walter Payton.
- `build_nfl.py`: the Walter Payton list page names every winner from 1970 to 2025. So a year that list doesn't give a player is dropped from his row (`LIST_ONLY`). That removes the 2 nominees.
- `award_lists.py`: the list's co-winner rows sit under a year cell with `rowspan="2"`, and they had no year of their own, so they were skipped. They now take the year of the cell above.
  - All 58 award pages were compared before and after. The only change is these three co-winners being found.
- `check_awards.py`: the 2000, 2006 and 2016 co-winners added to `ALLOW`.

### Rows before and after

| | Before | After |
|---|---|---|
| Walter Payton Man of the Year rows | 74 (76 award-years) | 58 (58 award-years) |
| Seasons with more than one room | 17 | 3, the real co-winners |
| Byron "Whizzer" White Award rows | 0 | 16 |
| `check_awards.py` problems | 146 | 129 |

Rooms changed: 18. No room's story text changed, because none mentioned the award.

### Winners for each season, as the rooms now show them

| Season | Room(s) with the award | | Season | Room(s) with the award |
|---|---|---|---|---|
| 1970 | johnny-unitas | | 1998 | dan-marino |
| 1971 | john-hadl | | 1999 | cris-carter |
| 1972 | willie-lanier | | 2000 | derrick-brooks, jim-flanigan-1994 |
| 1973 | len-dawson | | 2001 | jerome-bettis |
| 1974 | george-blanda | | 2002 | troy-vincent |
| 1975 | ken-anderson | | 2003 | will-shields |
| 1976 | franco-harris | | 2004 | warrick-dunn |
| 1977 | walter-payton | | 2005 | peyton-manning |
| 1978 | roger-staubach | | 2006 | drew-brees, ladainian-tomlinson |
| 1979 | joe-greene | | 2007 | jason-taylor |
| 1980 | harold-carmichael | | 2008 | kurt-warner |
| 1981 | lynn-swann | | 2009 | brian-waters |
| 1982 | joe-theismann | | 2010 | madieu-williams |
| 1983 | rolf-benirschke | | 2011 | matt-birk |
| 1984 | none (Marty Lyons; see open questions) | | 2012 | jason-witten |
| 1985 | dwight-stephenson | | 2013 | charles-tillman |
| 1986 | reggie-williams | | 2014 | thomas-davis |
| 1987 | dave-duerson | | 2015 | anquan-boldin |
| 1988 | steve-largent | | 2016 | larry-fitzgerald, eli-manning |
| 1989 | warren-moon | | 2017 | j-j-watt |
| 1990 | mike-singletary | | 2018 | chris-long |
| 1991 | anthony-munoz | | 2019 | calais-campbell |
| 1992 | john-elway | | 2020 | russell-wilson |
| 1993 | derrick-thomas-1989 | | 2021 | andrew-whitworth |
| 1994 | junior-seau | | 2022 | dak-prescott |
| 1995 | boomer-esiason | | 2023 | cameron-heyward |
| 1996 | darrell-green | | 2024 | arik-armstead |
| 1997 | troy-aikman | | 2025 | bobby-wagner |

### Checks

- `tools/check_awards.py`: 129 problems, down from 146. All 17 Walter Payton years are gone. It still exits 1 on the known
  problems listed in FIX_AWARDS.md (Rimington, Hobey Baker, NHL season years and the rest).
- `tools/exclude_russia.py`: removed 0 in every wing.
- `tools/check_puzzles.py`: passes. 363 automatic picks are settled to 2027-12-18.

**No puzzle answer in the next 14 days changes.** `data/puzzles.json` and `data/auto_picks.json` are untouched. Dec 21 to Jan 4:
johnny-mize, joe-gilliam, darnell-wright, walter-jones, jerry-lucas, george-brett, elena-delle-donne, bobby-bell, ken-riley,
chipper-jones, don-maynard, david-ortiz, andre-reed, pee-wee-reese, dennis-eckersley. None of these rooms is among the 18.

The only pick whose room changes is **derrick-thomas-1989 on 2027-12-18**. His 1995 row now reads "Byron "Whizzer" White Award
(NFLPA)" instead of a second Man of the Year.

## Part 2 — game data (game-data)

### 3. other_teams: active_weeks

- Each entry is now `[franchise id, current name, first season, last season, active_weeks]`.
- active_weeks counts that team's seasons from 2016 on. It is null when he had no season with that team from 2016.
- A team with 0 active weeks stays in the list.

**Antonio Brown** (`antonio-brown-2010`, in pit.json):

| Team | Seasons | Active weeks |
|---|---|---|
| Las Vegas Raiders | 2019 | **1** |
| New England Patriots | 2019 | 1 |
| Tampa Bay Buccaneers | 2020–2021 | 24 |

The Raiders' 1 is what nflverse says, not a counting error. Its 2019 weekly file lists him "ACT" for Oakland in week 1. He
was released on Sept 7, before that game, so he never played for the Raiders, but the roster for that week was taken with him
on it. If the game needs 0 here, it needs a rule for a player cut before the game; I didn't add one.

### 4. Award level from when it was won

I checked every award-year where the name's level and the player's career disagree. That is a college, school or youth award
dated in or after his first NFL season, or a pro award dated more than a year before it. Halls of fame and anniversary teams
were left out, since they are given after the fact.

**Fixed: the Butkus Award.** It is the one award given at more than one level under one name: college, pro and high school
each year since 2008.
- `BY_WHEN` in `build_game_nfl.py` sets the level from the year: college before his first NFL season, pro from it.
- **20 award-years for 15 players in the league, 19 of them for the 14 players who are in the game files.** They are T.J. Watt
  2020, Khalil Mack 2016 and 2018, Luke Kuechly 2014, 2015 and 2017, Von Miller 2012, Patrick Willis 2009, Roquan Smith 2022
  and 2023, Micah Parsons 2021, DeMarcus Ware 2008 and 2011, Terrell Suggs 2011, Navorro Bowman 2013, Clay Matthews 2010,
  Chandler Jones 2019, Zack Baun 2024, and Jack Campbell 2025.
- A player with both (Kuechly, Willis, Miller, Smith, Campbell) gets two entries: college and pro.
- The 20th award-year is shawn-murphy 2021, whose NFL career began in 2008. It looks like another Shawn Murphy's award
  (open question). He is in no game file.

**Also fixed: conference all-teams.** "First-team All-Big Ten", "All-SEC" and the like were level "other", because the
conference name follows "All-". `award_level.py` now reads them as college (130 NFL award names, 318 basketball ones).
- No check changes. `hoops.json`'s stored level tags will pick this up at its next build.

Checked and **left alone** (none is a level error):

| Award-years | What | Why left |
|---|---|---|
| 15 | Rimington Trophy on long-retired centers (Dermontti Dawson 2013, Dwight Stephenson 2010, Jim Otto 2006, Kevin Mawae 2023 …) | Already an open question in FIX_AWARDS.md. Probably a different honour with the same name, unchecked. |
| 24 | Super Bowl Champion a season or more before the first roster season | Practice-squad or reserve players. See item 6. |
| 11 | All-American, Consensus All-American or an all-conference team in the same calendar year as the first NFL season | Real in the 1920s–40s (Red Grange 1925, Bob Steuber 1943) and for December college seasons. A few look like the wrong year (Brock Bowers 2024, Tory Taylor 2025). |
| 7 | CFP National Championship Game MVPs | Dated by the January game, the same year as his first NFL season (see item 5). |
| 1 | Pike Johnson, First-team All-Pro 1917 | Before the NFL existed: a pre-league pro team. |

### 5. Title years: all season years

The convention each team title uses:

| Title | Rows | Convention found | Change |
|---|---|---|---|
| Super Bowl Champion | 3,250 | Season year. Rows from rosters, and Roman numerals in infoboxes, give the season. An infobox's plain year was checked against the rosters. | 0 rows |
| NFL Championship | 1,151 | Season year. Every title game before 1970 was played in the season's calendar year. | 0 |
| AFL Championship | 332 | Season year, except one row written with the game's year | 1 row: Jerrel Wilson 1967 → 1966 (Chiefs, 1966 season, game on Jan 1, 1967) |
| AAFC Championship | 65 | Season year | 0 |
| Grey Cup | 343 | Season year (played in November or December) | 0 |
| **National Championship** (college) | 1,738 | **Mixed.** It depends how the player's infobox links the year. A link to the season's team article ("2014 Ohio State Buckeyes football team") gives the season. A link to the January game ("2015 College Football Playoff National Championship", "2007 BCS National Championship Game", "2006 Rose Bowl") gives the year after. | 93 rows re-dated |

**Fix.**
- `wiki_awards.title_seasons()` reads the link on each national-title line. A year linked to a January title game becomes the
  season before it. If the label already gives the season (`[[2010 BCS National Championship Game|2009]]`), the label is kept.
- `build_nfl.py`: a pro-title year that the player's team didn't win, when the year before is one it did win, becomes the year before.
- The title game's own MVP ("CFP National Championship Game Offensive MVP", "BCS National Championship Game MVP") had been read
  as a national title. That doubled title years: Ezekiel Elliott had "2014–2015 ×2" for one title. It is now its own award,
  kept at the game's year.

**Rows changed.**
- 97 NFL rooms in all.
- 93 national-title rows re-dated:
  - Nick Vannett 2015 → 2014.
  - Nico Johnson keeps 2009, 2011 and 2012; a Wikipedia link slip there is handled.
  - Christian Watson's FCS titles stay 2017–2019 and 2021.
- 1 AFL title re-dated.
- 20 title-game MVP rows split out as their own award, in 20 rooms. Three of those rooms had no title change: patrick-queen,
  fernando-mendoza, tim-tebow.

The notes in every game file now state the convention (`notes.years`). It says every award and title carries the season's
year, and the title game's MVP keeps the game's year.

**Not changed:** 168 national-title lines give a bare year with no link (for example "National champion (2002)"). There's
nothing in the line to tell which convention the writer used, so they stay as written. See open questions.

### 6. Champions' rosters: injured reserve and practice squad (nothing changed)

Players on the Super Bowl champion's roster only as injured reserve (RES) or practice squad (DEV), and never on the active
roster for a game:
- From 2016, the weekly rosters show whether a player was active for any game.
- Before 2016, nflverse gives one status for the season. So "IR only" there means he was on IR when the roster was taken; he may
  have played earlier that year. Ty Law, 2004, is an example.

"Carry the title" means the player's room has Super Bowl Champion for that season.

| Season | Champion | IR only | of them carry the title | Practice squad only | of them carry the title | Both IR and PS, never active |
|---|---|---|---|---|---|---|
| 2000 | BAL | 6 | 4 | 0 | 0 | 0 (0 carry) |
| 2001 | NE | 11 | 11 | 0 | 0 | 0 (0 carry) |
| 2002 | TB | 7 | 6 | 0 | 0 | 0 (0 carry) |
| 2003 | NE | 8 | 8 | 0 | 0 | 0 (0 carry) |
| 2004 | NE | 8 | 7 | 0 | 0 | 0 (0 carry) |
| 2005 | PIT | 3 | 3 | 0 | 0 | 0 (0 carry) |
| 2006 | IND | 3 | 3 | 2 | 2 | 0 (0 carry) |
| 2007 | NYG | 7 | 7 | 0 | 0 | 0 (0 carry) |
| 2008 | PIT | 4 | 4 | 3 | 3 | 0 (0 carry) |
| 2009 | NO | 9 | 9 | 1 | 1 | 0 (0 carry) |
| 2010 | GB | 14 | 14 | 1 | 1 | 0 (0 carry) |
| 2011 | NYG | 6 | 6 | 1 | 1 | 0 (0 carry) |
| 2012 | BAL | 7 | 7 | 0 | 0 | 0 (0 carry) |
| 2013 | SEA | 4 | 4 | 3 | 3 | 0 (0 carry) |
| 2014 | NE | 6 | 6 | 2 | 2 | 0 (0 carry) |
| 2015 | DEN | 4 | 4 | 2 | 2 | 0 (0 carry) |
| 2016 | NE | 6 | 3 | 7 | 7 | 0 (0 carry) |
| 2017 | PHI | 3 | 3 | 7 | 4 | 0 (0 carry) |
| 2018 | NE | 5 | 5 | 11 | 8 | 0 (0 carry) |
| 2019 | KC | 5 | 5 | 9 | 7 | 0 (0 carry) |
| 2020 | TB | 2 | 2 | 9 | 5 | 0 (0 carry) |
| 2021 | LA | 3 | 3 | 10 | 7 | 1 (1 carry) |
| 2022 | KC | 3 | 2 | 10 | 8 | 1 (1 carry) |
| 2023 | KC | 12 | 8 | 8 | 8 | 0 (0 carry) |
| 2024 | PHI | 3 | 3 | 11 | 6 | 0 (0 carry) |
| 2025 | SEA | 2 | 2 | 16 | 8 | 0 (0 carry) |
**Totals, 2000–2025:**

| | Players | Carry the title | Have no room |
|---|---|---|---|
| IR only | 151 | 139 | 5 |
| Practice squad only (from 2016 almost all of them; nflverse lists few before) | 113 | 83 | 8 |
| IR and practice squad, never active | 2 | 2 | 0 |

The 42 who don't carry it:
- 13 have no room at all.
- The rest have a room without that season's title, for example Ty Law 2004, Ryan Wendell 2016 and Josh Rosen 2020.
- The full list is in this job's scratch file `sb_irps.json`.

**Charlie Batch, Steelers 2008.** He is not on nflverse's 2008 Steelers roster at all, in any status (he broke his collarbone in
the preseason and spent the year on IR). His stints skip 2004 and 2008. **His room still carries Super Bowl Champion 2005 and 2008**,
from his own infobox. So for him the title comes from Wikipedia, not from the rosters. The 2008 Steelers rows that are IR or
practice squad only are Marvel Smith, Kendall Simmons, Greg Warren and Rashard Mendenhall (IR), and Dallas Baker, Donovan Woods
and Roy Lewis (practice squad). All 7 carry the 2008 title.

### 7. Inactive weeks

INA weeks still count toward active_weeks, as decided. No change.

### 8. The 32 game files

- `tools/build_game_nfl.py` builds all 32 with no arguments, at schema 2, written compact (no indentation).
- `data/game/nfl/index.json` lists each franchise: id, code, current name, file name, player count and bytes.

**What changed from schema 1:**
- `steeler_years` is renamed `team_years`, now that the files cover every team. Anything reading pit.json schema 1 must follow.
- `other_teams` gained active_weeks (item 3).
- Awards can split by level (item 4).
- New notes: `other_teams`, `years`, `level`.

### 9. Per-file report

| File | Franchise | Size | Players | No number | No college (unknown) | No college (none) | No draft info | Over 500 KB |
|---|---|---|---|---|---|---|---|---|
| ari.json | Arizona Cardinals | 640 KB | 659 | 4 | 7 | 0 | 10 | yes |
| atl.json | Atlanta Falcons | 548 KB | 569 | 0 | 8 | 2 | 10 | yes |
| bal.json | Baltimore Ravens | 560 KB | 551 | 2 | 2 | 1 | 6 | yes |
| buf.json | Buffalo Bills | 569 KB | 583 | 0 | 4 | 3 | 3 | yes |
| car.json | Carolina Panthers | 600 KB | 622 | 0 | 0 | 1 | 1 | yes |
| chi.json | Chicago Bears | 608 KB | 630 | 5 | 8 | 0 | 18 | yes |
| cin.json | Cincinnati Bengals | 450 KB | 464 | 1 | 10 | 0 | 13 |  |
| cle.json | Cleveland Browns | 686 KB | 707 | 2 | 6 | 0 | 11 | yes |
| dal.json | Dallas Cowboys | 551 KB | 561 | 4 | 8 | 1 | 10 | yes |
| den.json | Denver Broncos | 542 KB | 545 | 0 | 0 | 0 | 3 | yes |
| det.json | Detroit Lions | 622 KB | 639 | 0 | 4 | 0 | 4 | yes |
| gb.json | Green Bay Packers | 472 KB | 491 | 3 | 0 | 0 | 6 |  |
| hou.json | Houston Texans | 626 KB | 643 | 0 | 2 | 1 | 4 | yes |
| ind.json | Indianapolis Colts | 633 KB | 661 | 2 | 7 | 2 | 8 | yes |
| jax.json | Jacksonville Jaguars | 640 KB | 677 | 1 | 1 | 1 | 6 | yes |
| kc.json | Kansas City Chiefs | 548 KB | 561 | 2 | 3 | 1 | 7 | yes |
| lv.json | Las Vegas Raiders | 654 KB | 672 | 1 | 3 | 0 | 8 | yes |
| lac.json | Los Angeles Chargers | 569 KB | 600 | 1 | 5 | 0 | 9 | yes |
| lar.json | Los Angeles Rams | 505 KB | 506 | 0 | 1 | 0 | 1 | yes |
| mia.json | Miami Dolphins | 646 KB | 672 | 0 | 2 | 1 | 9 | yes |
| min.json | Minnesota Vikings | 510 KB | 519 | 0 | 6 | 1 | 6 | yes |
| ne.json | New England Patriots | 604 KB | 603 | 5 | 2 | 0 | 4 | yes |
| no.json | New Orleans Saints | 583 KB | 595 | 2 | 5 | 1 | 9 | yes |
| nyg.json | New York Giants | 657 KB | 679 | 1 | 4 | 2 | 8 | yes |
| nyj.json | New York Jets | 658 KB | 678 | 0 | 5 | 1 | 7 | yes |
| phi.json | Philadelphia Eagles | 563 KB | 562 | 0 | 4 | 1 | 7 | yes |
| pit.json | Pittsburgh Steelers | 482 KB | 490 | 3 | 0 | 0 | 4 |  |
| sf.json | San Francisco 49ers | 590 KB | 592 | 2 | 0 | 2 | 3 | yes |
| sea.json | Seattle Seahawks | 579 KB | 589 | 5 | 3 | 0 | 12 | yes |
| tb.json | Tampa Bay Buccaneers | 547 KB | 565 | 1 | 7 | 0 | 7 | yes |
| ten.json | Tennessee Titans | 631 KB | 652 | 1 | 7 | 0 | 9 | yes |
| was.json | Washington Commanders | 610 KB | 629 | 0 | 3 | 2 | 3 | yes |

All 32 files: **19,131,939 bytes and 19,166 player entries.** A player is in each file for a franchise he played for from 2010.

**What the "no" columns mean:**
- **No number:** no jersey number for any season with the franchise. That's 48 players, mostly a one-week stint with no
  number in the weekly file.
- **No college:** whether the person-college table has no school, split two ways:
  - unknown: 127;
  - "none": 24, players whose source says they didn't attend college.
- **No draft information:** `draft` is null. That's 226 players. nflverse's players table has no draft row and no rookie
  season, and the infobox gives no draft either. Undrafted players are not counted here: they carry `"undrafted": true`.

**Seasons that look wrong.** I checked for these:
- a season after 2026;
- a season before the draft year;
- a span over 22 years;
- a gap over 4 years;
- seasons outside the room's own era.

No season list conflicts with the rosters. Two patterns came up, neither an error in the files:
- **100 gaps of 5+ years.** These are real returns to a team. For example Calais Campbell with the Cardinals in 2008–2016 and
  2025, Matt Schaub with the Falcons in 2004–2006 and 2016, and Brandon Stokley with the Ravens in 1999–2002 and 2013.
- **29 players with 2026 seasons beyond their room's era.** For example Bobby Wagner (Lions 2026, room says 2012–2025), Justin
  Tucker (Chiefs 2026, room says 2012–2024) and Thomas Morstead (Titans 2026). The 2026 weekly rosters show them; the site's
  rooms were built before that. These rooms will update at the next room build.
  - The full list: zay-jones, delarrin-turner-yell, tre-davious-white, ja-markis-weston, bobby-wagner, cedrick-wilson-jr,
    chris-hubbard, deandre-carter, kelvin-beachum, charlie-heck, harrison-bryant, sean-mckeon, keith-taylor-2021,
    justin-tucker, jalyn-armour-davis, kyu-blu-kelly, brandon-mcmanus, jake-mcquaide, jon-rhattigan, joshua-karty,
    matthew-butler, zane-gonzalez, andrew-rupcich, dean-lowry, elijah-mitchell-2021, mike-badgley, matthew-wright,
    thomas-morstead, daniel-ekuale.

**Files over 500 KB: 29 of 32.** Only Cincinnati (450 KB), Green Bay (472 KB) and Pittsburgh (482 KB) are under. The largest
is Cleveland at 686 KB.

Where the bytes go, across all 32 files:

| Field | Share | Note |
|---|---|---|
| team | 17.6% | Of that: status_by_season 6.2%, active_weeks_by_season 4.7%, seasons 2.4%, active_weeks 1.8%, numbers 1.6%. Season keys are repeated as strings in two maps. |
| known | 16.1% | Repeats position, draft round and pick, which are already in `position` and `draft`. |
| other_teams | 13.0% | Repeats each team's current name on every entry; `index.json` and the team ids could carry it once. |
| awards | 12.5% | The keys `award`, `level`, `years` and `team_years` are spelled out on every entry. |
| draft | 11.0% | Mostly the same source URL repeated on every player (about 70 bytes × 19,000). |
| ids | 9.5% | Up to four outside ids per player. |
| colleges + colleges_order + no_college | 11.7% | `colleges_order` is a sentence repeated on every player. |

The biggest savings would come from:
1. storing the draft source, the team names and the colleges_order sentences once per file;
2. dropping the copies in `known`;
3. making the by-season maps lists aligned with `seasons`.

Together these would take roughly a third off. I didn't change the layout: that is the game's decision.

### Checks

- `check_model.py origin/main`: exit 0.
- `check_puzzles.py`: passes.
- `exclude_russia.py`: 0 removed in every wing.

## Part 3 — backup branches

- `fix-awards` and `game-data` were pushed to origin as branches. Main was not touched.
- No file in either branch holds betting data (odds, lines, predictions, bets, grades).


## Part 4 — the award fix to the live site

Pending: waits until 11:30 pm Eastern.

## Open questions

1. **Antonio Brown, Raiders 2019 = 1 active week.** nflverse's weekly file has him ACT for week 1, though he was released before
   that game. Should a player released before a team's first game count 0? That needs a release date, which the weekly rows
   don't have.
2. **Own team versus other teams.** `team.active_weeks` (the franchise's own) still counts from 2010, as the stint model does.
   `other_teams` counts from 2016, as asked. Should the franchise's own count also start in 2016, so the two agree? The
   2010–2015 weekly files do list a status each week, but they never add a cut or added player.
3. **168 national-title lines with a bare year** have no link that shows the convention. Leave them, or check them against a
   list of champions by season? That list would be a new source (no download was allowed today).
4. **Title-game MVPs** keep the game's year (January), so a CFP MVP shows the same year as the first NFL season. Should they
   move to the season year like the titles?
5. **Marty Lyons, 1984 Man of the Year.** His room (`marty-lyons`) has no awards and no source link at all. The room was built
   without his Pro Football Reference id, so nothing joins to it. The list page does name him. This was there before today.
6. **shawn-murphy, Butkus Award 2021.** His career began in 2008, so this looks like another Shawn Murphy's award.
7. **Rimington Trophy on retired centers** (15 award-years). Still unchecked, as in FIX_AWARDS.md.
8. **Byron "Whizzer" White Award level** is "other". Its name doesn't match the NFL pattern. Should NFLPA awards count as pro?
9. **Titles from rosters versus infoboxes.** Charlie Batch's 2008 title comes from his infobox, because nflverse has no 2008
   Steelers row for him. Of the IR and practice-squad players on champions' rosters, 42 don't carry the title. Is there a rule
   for who should?
10. **Game file size.** 29 of 32 files are over 500 KB. Should the layout change (item 9's list)?
11. **Still open from GAME_DATA.md:** splitting colleges on the page, the Aaron Rodgers 2026 data, "—" meaning both unknown and
    none, and the 140 unsettled college names.

## Follow-up (Dec 21, afternoon) — schema 3 (game-data only)

### 1. Are the 2010–2015 weekly counts real?

**Yes, as roster weeks.** **Ben Roethlisberger, Steelers 2010** (suspended for the first four games) in
`roster_weekly_2010.csv`:

| Week | 1–5 | 6–17 (REG) | 18 (WC) | 19 (DIV) | 20 (CON) | 21 (SB) |
|---|---|---|---|---|---|---|
| Row | **none** | ACT each week | ACT | ACT | ACT | ACT |

- He has 16 counted weeks; a Steelers player there all year has 21.
- So he is **5 short: the 4 suspended games, plus week 5**, the Steelers' bye. The file lists the team in its bye week, and he
  wasn't on the roster yet.
- The counts follow real roster changes, so other teams' active_weeks now start in 2010, matching the franchise's own count.

**One difference from 2016 on:** the 2010–2015 files list every team in its bye week, including a first-round playoff bye. The
Steelers have 54 rows for bye week 5 of 2010 and for the WC round they sat out. From 2016 there are no bye rows; the Steelers'
2017 file skips week 9. So a 2010–2015 count can be 1 or 2 high. The files don't show which week was the bye, and there's no
schedule in `data-raw`, so I didn't correct it. The file notes say so (`notes.weeks_before_2016`).

### 2. roster_only

- `other_teams` entries gained a 6th element, `roster_only`. It is true at 1 active week or fewer, and null when the weeks are
  unknown (seasons before 2010 only).
  - 3,785 of 37,189 entries are flagged, and 1,777 have unknown weeks.
  - Antonio Brown: Raiders 2019 `[…, 1, true]`. The Patriots 2019 entry is also flagged: it's 1 week, as his one game there was.
- `team.roster_only_seasons` lists the franchise's own seasons from 2010 with 1 week or fewer: 5,527 player-seasons across the
  32 files.
- Every team is still listed.

### 3. title_status on Super Bowl titles

- Each Super Bowl Champion award entry carries `title_status`: `{season: status}`. No title was added or removed.
- Two statuses beyond the four asked for came out of the data:
  - **"released"**: on the champion's files that season only as cut, traded, retired or a free agent. These players were never
    active, never on IR, never on the practice squad.
  - **"injured reserve"** covers every reserve list: RES, PUP, non-football injury, suspended and the like. The file notes say so.

Counts per status. Each player-season is counted once; a player can sit in two franchise files, so per-file totals are higher.

| Status | Player-seasons | From 2010 | Before 2010 |
|---|---|---|---|
| active | 1,216 | 998 | 218 |
| injured reserve | 111 | 96 | 15 |
| practice squad | 91 | 90 | 1 |
| released | 47 | 47 | 0 |
| not on roster file | 93 | 79 | 14 |
| **all** | **1,558** | | |

These cover the Super Bowl titles of the 19,166 player entries in the game files, not the whole league.
- Charlie Batch: 2005 is "active"; **2008 is "not on roster file"**.
- The 47 "released" players, for example Troy Niklas (Patriots 2018) and Sergio Kindle (Ravens 2012), carry a title only because
  the room build gives a title to anyone with a row of any kind on the champion's roster file. That is a question for the
  title rules.
- "Not on roster file" covers infobox titles. Some of those were won as coaches, for example Larry Foote (Buccaneers 2020).

### 4. Smaller layout

- The draft source link moved to the top of the file as `draft_source`. A player's `draft.source` remains only when the draft
  came from his Wikipedia page.
- `known` lost `position`, `draft_round`, `draft_pick` and `undrafted`, which were copies of `position` and `draft`. It keeps
  the counts: seasons with the team, Pro Bowls, first- and second-team All-Pros.

| | Schema 2 | Schema 3 |
|---|---|---|
| All 32 files | 19,131,939 bytes | 17,305,597 bytes (−9.5%) |
| Files over 500 KB | 29 | 23 |
| Largest | Cleveland 686 KB | Cleveland 619 KB |
| Smallest | Cincinnati 450 KB | Cincinnati 406 KB |

Schema 3 adds `title_status`, `roster_only` and `roster_only_seasons`, which take back part of the saving. To get every file
under 500 KB would also need a further layout change, which I didn't make:
- the by-season maps as lists aligned with `seasons`;
- team names once per file;
- short award keys.

Per-file players and bytes are in `data/game/nfl/index.json`.

### 5. Every field name changed since schema 1

| Field | Schema | Change |
|---|---|---|
| `schema` | 2, 3 | 1 → 3 |
| `draft_source` (top level) | 3 | new: the draft source link, once per file |
| `players[].awards[].steeler_years` | 2 | **renamed `team_years`** |
| `players[].awards[]` | 2 | an award given at more than one level (Butkus) can appear twice, once per `level` |
| `players[].awards[].title_status` | 3 | new, on Super Bowl Champion only: `{"<season>": "active" \| "injured reserve" \| "practice squad" \| "released" \| "not on roster file"}` |
| `players[].other_teams[]` | 2, 3 | was `[id, name, first, last]`; now `[id, name, first, last, active_weeks, roster_only]`. Element 5 added in schema 2 (counted from 2016), counted from 2010 in schema 3. Element 6 added in schema 3. |
| `players[].team.roster_only_seasons` | 3 | new: list of seasons |
| `players[].draft.source` | 3 | **removed**, except where the draft came from Wikipedia: then it stays, as the Wikipedia link. Otherwise use the top-level `draft_source`. |
| `players[].known.position` | 3 | **removed**: use `players[].position` |
| `players[].known.draft_round` | 3 | **removed**: use `players[].draft.round` |
| `players[].known.draft_pick` | 3 | **removed**: use `players[].draft.pick` |
| `players[].known.undrafted` | 3 | **removed**: use `players[].draft.undrafted` (absent means not undrafted) |
| `notes.steeler_years` | 2 | renamed `notes.team_years` |
| `notes.other_teams`, `notes.years`, `notes.level` | 2 | new (`other_teams` rewritten in schema 3) |
| `notes.weeks_before_2016`, `notes.roster_only_seasons`, `notes.title_status`, `notes.draft` | 3 | new |
| `data/game/nfl/index.json` | 2 | new: `{schema, built, from, franchises: [{id, code, name, file, players, bytes}]}` |

Unchanged: `id`, `name`, `position`, `team.{seasons, active_weeks, active_weeks_by_season, numbers, status_by_season}`,
`colleges`, `colleges_order`, `no_college`, `draft.{year, round, pick, undrafted}`, `same_name`, `ids`, `sources`, `checked`,
`credit`, `from`, `franchise`, `name`, `built`.

**Checks:** `check_model.py origin/main` exit 0, `check_puzzles.py` passes, `exclude_russia.py` removed 0.
