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

Done at 11:32 pm Eastern, Dec 21.
- `git fetch`: origin/main was 795f5d7 and fix-awards 8956671, a clean fast-forward. Local main (1a31738) was first brought up to origin/main.
- On fix-awards, check_puzzles passed. Today's answer (Dec 21, johnny-mize) and tomorrow's (Dec 22, joe-gilliam) are unchanged.
- main was fast-forwarded to 8956671 and pushed (795f5d7..8956671).
- Pages: `pages/builds/latest` reports status built, commit 8956671, 04:32 UTC.
- Live check: trophycase.fyi's `data/nfl.json` is byte-identical to main's. Heisman Trophy 2021 is on **bryce-young only**, with no featured room carrying it.
- The model repo (~/Downloads/trophycase-model) is unchanged: HEAD e068d788, empty status.
- ~/.trophycase-jobs: every changed file was written by the jobs themselves. Those are dispatch.log, the job copy's git pull of the model's main, today's morning/1pm/3pm/5pm line snapshots, odds_credits.csv, odds_name.csv and paper_bet/2027.csv. No script changed. The launchd jobs weren't touched.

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

## Data ask 2 (Dec 21) — all-time coverage for the bar game (game-data only)

The 32 schema-3 files are unchanged byte for byte. In index.json, every existing key is unchanged byte for byte too ("franchises" included); only the new `pre2010` key was added. The 2010 code path in `tools/build_game_nfl.py` still rebuilds all 32 files exactly; I checked them against the committed files, ignoring only `built`. New command: `python3 tools/build_game_nfl.py --pre2010 [codes]`. It builds `data/game/nfl/<code>-pre2010.json` and adds them to index.json. exclude_russia removes 0; check_puzzles passes (exit 0). No CBBD, Odds API or downloads were used. main was not touched.

**What's in a file.** Every player whose last season with the franchise was 2009 or earlier. A player with any season with the franchise from 2010 is in its main file instead, so no player is in both of a team's files. The per-player layout is the same as schema 3, and a field that can't be filled is null, never left out. Specifically:
- `team.active_weeks`, `active_weeks_by_season` and `roster_only_seasons` are null.
- `numbers`, `position`, `colleges`, `draft` and `ids` are null when unknown.
- `team.merged_seasons` is new. It marks a 1943 or 1944 merged-team season, and is null otherwise.
- `same_name` has `in_file`, `in_team_2010_file` and `in_league`.

### Files

32 files: 32,186 player records, 19,216 different players (a player is in every franchise's file he played for), 27,836,509 bytes. **Largest: ari-pre2010.json** (1,633 players, 1,288,058 bytes). No file is over 1.3 MB.

| file | players | bytes | | file | players | bytes |
|---|---|---|---|---|---|---|
| ari | 1,633 | 1,288,058 | | kc | 965 | 855,496 |
| atl | 970 | 819,838 | | lv | 877 | 811,977 |
| bal | 308 | 288,548 | | lac | 1,047 | 917,668 |
| buf | 1,004 | 857,143 | | lar | 1,286 | 1,141,128 |
| car | 373 | 336,813 | | mia | 911 | 812,698 |
| chi | 1,321 | 1,142,635 | | min | 870 | 778,330 |
| cin | 786 | 667,652 | | ne | 993 | 864,950 |
| cle | 1,125 | 1,013,563 | | no | 980 | 846,813 |
| dal | 853 | 800,992 | | nyg | 1,450 | 1,201,379 |
| den | 1,032 | 890,610 | | nyj | 1,006 | 863,064 |
| det | 1,486 | 1,241,100 | | phi | 1,434 | 1,197,640 |
| gb | 1,498 | 1,282,451 | | pit | 1,309 | 1,071,240 |
| hou | 195 | 170,254 | | sf | 1,101 | 987,443 |
| ind | 1,048 | 919,786 | | sea | 735 | 639,332 |
| jax | 379 | 336,585 | | tb | 808 | 699,851 |
| | | | | ten | 941 | 821,156 |
| | | | | was | 1,462 | 1,270,316 |

### Gaps: players with no position, no college, no number

| | records | no position | no college | no number |
|---|---|---|---|---|
| all | 32,186 | 332 (1.0%) | 5,180 (16.1%) | 21,750 (67.6%) |
| last season 1996 or later | 10,132 | 0 | 24 (0.2%) | 40 (0.4%) |

Counted once per player (19,216): 278 have no position, 3,845 have no college, and 175 have none of the three. Among the 5,494 players whose last season was 1996 or later, 0 have no position and 18 have no college. Numbers are per franchise, so the records row is the one to use for them.

### Jersey numbers (item 3)
`build_stints` already writes no number when the roster file has none, and none for a 0 before 2023. These files filter again: `numbers` holds only real numbers from the roster files, and is null when there are none. Before 1996 the roster files have almost no numbers, which is why 67.6% are null. The 32 main files carry no placeholder 0s. 9 players there have a 0, all worn in 2023 or later.

### Titles after the playing career (item 4)
`title_status` now covers Super Bowl, NFL, AFL and AAFC titles in the pre-2010 files. "after playing career" is used when the title season is after the player's last season on any roster file and the champion's roster files don't list him that season.

For an NFL, AFL or AAFC title, the champion is the franchise most of that title's holders were with that season. I checked this against the record for every season: 1920 Akron Pros … 1945 Cleveland Rams … 1958–59 Baltimore Colts … 1969 Vikings; AFL 1960–61 Oilers … 1969 Chiefs; AAFC 1946–49 Browns.

Counted once per player and title year:

| title | active | injured reserve | practice squad | released | **after playing career** | not on roster file |
|---|---|---|---|---|---|---|
| Super Bowl | 2,190 | 124 | 1 | 82 | **314** | 78 |
| NFL | 1,517 | — | — | 32 | **43** | 1 |
| AFL | 414 | — | — | 6 | **13** | 8 |
| AAFC | 139 | — | — | — | **0** | — |

**370 title-years for 232 people** are "after playing career". Examples: Tom Landry, Don Shula, Tony Dungy, George Halas (1940), Lou Saban (AFL 1964), Russ Grimm (2005), Dick Hoak (Steelers coach, 4 + 1).

Caution: 48 of the 370 are only one season after the player's last roster season (e.g. kendyll-pope 2006, last roster 2004). Some of those may be players the roster files miss rather than coaches.

The 32 main files are unchanged, so they still use their four values. If rebuilt, 65 of their 151 "not on roster file" entries would become "after playing career".

### Franchise rules (item 6; in each file's `notes.franchise_rules`)
- **1943 Phil-Pitt Steagles and 1944 Card-Pitt.** The roster files treat each as a club of its own (`P-P`, `C-P`). Steagles players are in **phi-pre2010 and pit-pre2010**, Card-Pitt players in **ari-pre2010 and pit-pre2010**. In each, `team.merged_seasons` names the merged team, and the other parent shows in other_teams when he played for it separately. 52 players in pit-pre2010 have a merged season.
- **Browns and Ravens.** Cleveland's 1946–1995 seasons (the AAFC's 1946–49 included) are in cle-pre2010. The Ravens start in 1996, so bal-pre2010 has only Ravens 1996–2009 players (308). The 1953–83 Baltimore Colts are in ind-pre2010. The roster files use CLE/CLV for the Browns and BAL/BLT for the Ravens, and BAL for the 1953–83 Colts as well. That's told apart by year, and it agrees with the franchise ids.
- **Other places where the roster data and the franchise record disagree:**
  - Cardinals 1920–21: the roster files say "Chicago Cardinals", but the team record says "Racine (Street) Cardinals" until 1921.
  - Jets 1960–62: the roster files say "New York Titans", the team record "Titans of New York".
  - Lions: the roster files' Detroit clubs of 1920–28 (Heralds, Tigers, Panthers, Wolverines) have no team id, so those rosters are in no file. The franchise starts with the 1930–33 Portsmouth Spartans.
  - Also dropped for having no team id: 1921–23 and 1926 Louisville Colonels, 1921 Tonawanda Kardex, 1921 Washington Senators, 1931 Cleveland Indians. All 8 dropped team-seasons (281 roster rows) belong to clubs outside the 32.
  - Team records missing a name for a season the rosters have: 1945 Boston Yanks (merged with the Brooklyn Tigers that year), 1949 AAFC New York Yankees, 1932 Staten Island Stapletons. None of these is one of the 32.
  - Clubs kept out of the modern franchises, which is correct as the NFL counts them: the 1947–50 Baltimore Colts (not the Colts), the 1952 Dallas Texans (not the Chiefs), the AAFC Buffalo Bills (not the Bills), and the 1921 New York Brickley Giants. They show in other_teams.

### Names by year (item 7)
The main files carry only the current name, and adding names would change them. So `names_by_year` goes at the top of each pre-2010 file, and in index.json under `pre2010.names_by_year` for all 32 franchises. That covers the main files too. Format: `[name, first season, last season or null]`. Example: the Titans franchise is Houston Oilers 1960–1996, Tennessee Oilers 1997–98, Tennessee Titans 1999–. The merged teams are included (ari gets Card-Pitt 1944 added).

### Limits stated in each file (item 8)
`notes.limits`:
- jersey numbers are unreliable before 1996;
- there are no active weeks before 2010;
- players cut mid-season are often missing (the season rosters mostly reflect the end of the season);
- positions and colleges are thinner for older players.

### index.json (item 9)
New key `pre2010`, holding:
- `files`: id, code, name, file, players and bytes for each franchise;
- `names_by_year`;
- `shadowed_names`: for each franchise, names (as said, without Jr./III) that are in both the pre-2010 and the main file. Each entry has the pre-2010 and 2010 ids. There are 62 in all, most in ten (5). Example: Joey Porter (pre) / Joey Porter Jr. (main) at PIT.

### Room ids on the live site
All **19,216** ids in the pre-2010 files exist on origin/main (795f5d7) as NFL rows or featured rooms. **None are missing.**

### NFL rooms with no team seasons (in no file)
3,233 of 33,261 NFL rooms (featured rooms included) have no stint, so they're in no file. By the decade their era starts:

| 1890s | 1910s | 1920s | 1930s | 1940s | 1950s | 1960s | 1970s | 1980s | 1990s | 2000s | 2010s | 2020s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 | 134 | 18 | 3 | 1 | 10 | 18 | 22 | 182 | 203 | 1,103 | 1,536 |

Most of the 2010s–2020s rooms are practice-squad-only, cut-only or unsigned players: the stints leave out seasons with only those statuses. Most 1920s rooms are on the clubs with no team id.

### Five sample records
<details><summary>Dan Marino, mia-pre2010.json</summary>

```json
{"id": "dan-marino", "name": "Dan Marino", "position": "QB", "team": {"seasons": [1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999], "active_weeks": null, "active_weeks_by_season": null, "numbers": [13], "status_by_season": {"1983": ["ACT"], "1984": ["ACT"], "1985": ["ACT"], "1986": ["ACT"], "1987": ["ACT"], "1988": ["ACT"], "1989": ["ACT"], "1990": ["ACT"], "1991": ["ACT"], "1992": ["ACT"], "1993": ["RES"], "1994": ["ACT"], "1995": ["ACT"], "1996": ["ACT"], "1997": ["ACT"], "1998": ["ACT"], "1999": ["ACT"]}, "roster_only_seasons": null, "merged_seasons": null}, "colleges": [["university-of-pittsburgh", "University of Pittsburgh"]], "colleges_order": "one school", "no_college": false, "other_teams": [], "awards": [{"award": "NFL MVP", "level": "pro", "years": [1984], "team_years": [1984]}, {"award": "NFL Offensive Player of the Year", "level": "pro", "years": [1984], "team_years": [1984]}, {"award": "NFL Comeback Player of the Year", "level": "pro", "years": [1994], "team_years": [1994]}, {"award": "Walter Payton Man of the Year", "level": "pro", "years": [1998], "team_years": [1998]}, {"award": "Rookie of the Year", "level": "other", "years": [1983], "team_years": [1983]}, {"award": "First-team All-Pro", "level": "pro", "years": [1984, 1985, 1986], "team_years": [1984, 1985, 1986]}, {"award": "Second-team All-Pro", "level": "pro", "years": [1983, 1988, 1992, 1994, 1995], "team_years": [1983, 1988, 1992, 1994, 1995]}, {"award": "Pro Bowl", "level": "pro", "years": [1983, 1984, 1985, 1986, 1987, 1991, 1992, 1994, 1995], "team_years": [1983, 1984, 1985, 1986, 1987, 1991, 1992, 1994, 1995]}, {"award": "NFL passing yards leader", "level": "pro", "years": [1984, 1985, 1986, 1988, 1992], "team_years": [1984, 1985, 1986, 1988, 1992]}, {"award": "NFL passing touchdowns leader", "level": "pro", "years": [1984, 1985, 1986], "team_years": [1984, 1985, 1986]}, {"award": "NFL 100th Anniversary All-Time Team", "level": "pro", "years": [], "team_years": null}, {"award": "PFWA All-Rookie Team", "level": "other", "years": [1983], "team_years": [1983]}, {"award": "Miami Dolphins No. 13 retired", "level": "other", "years": [], "team_years": null}, {"award": "First-team All-American", "level": "college", "years": [1981], "team_years": []}, {"award": "NCAA passing touchdowns leader", "level": "college", "years": [1981], "team_years": []}, {"award": "First-team All-East", "level": "other", "years": [1981], "team_years": []}, {"award": "Pittsburgh Panthers No. 13 retired", "level": "other", "years": [], "team_years": null}, {"award": "Pro Football Hall of Fame", "level": "other", "years": [2005], "team_years": null}, {"award": "College Football Hall of Fame", "level": "college", "years": [2002], "team_years": null}, {"award": "Bert Bell Award", "level": "pro", "years": [1984], "team_years": [1984]}, {"award": "Consensus All-American", "level": "college", "years": [1981], "team_years": []}], "draft": {"year": 1983, "round": 1, "pick": 27}, "known": {"seasons_with_team": 17, "pro_bowls": 9, "first_team_all_pro": 3, "second_team_all_pro": 5}, "same_name": null, "ids": {"pro_football_reference": "MariDa00", "wikidata": "Q195367", "wikipedia": "Dan Marino"}}
```
</details>

<details><summary>Earl Campbell, ten-pre2010.json (names_by_year shows Houston Oilers 1960-1996)</summary>

```json
{"id": "earl-campbell", "name": "Earl Campbell", "position": "RB", "team": {"seasons": [1978, 1979, 1980, 1981, 1982, 1983, 1984], "active_weeks": null, "active_weeks_by_season": null, "numbers": null, "status_by_season": {"1978": ["ACT"], "1979": ["ACT"], "1980": ["ACT"], "1981": ["ACT"], "1982": ["ACT"], "1983": ["ACT"], "1984": ["TRC"]}, "roster_only_seasons": null, "merged_seasons": null}, "colleges": [["university-of-texas-at-austin", "Texas"]], "colleges_order": "one school", "no_college": false, "other_teams": [["nfl-new-orleans-saints", "New Orleans Saints", 1984, 1985, null, false]], "awards": [{"award": "NFL MVP", "level": "pro", "years": [1979], "team_years": [1979]}, {"award": "NFL Offensive Player of the Year", "level": "pro", "years": [1978, 1979, 1980], "team_years": [1978, 1979, 1980]}, {"award": "NFL Offensive Rookie of the Year", "level": "pro", "years": [1978], "team_years": [1978]}, {"award": "First-team All-Pro", "level": "pro", "years": [1978, 1979, 1980], "team_years": [1978, 1979, 1980]}, {"award": "Pro Bowl", "level": "pro", "years": [1978, 1979, 1980, 1981, 1983], "team_years": [1978, 1979, 1980, 1981, 1983]}, {"award": "NFL rushing yards leader", "level": "pro", "years": [1978, 1979, 1980], "team_years": [1978, 1979, 1980]}, {"award": "NFL rushing touchdowns leader", "level": "pro", "years": [1979, 1980], "team_years": [1979, 1980]}, {"award": "NFL 1970s All-Decade Team", "level": "pro", "years": [], "team_years": null}, {"award": "NFL 100th Anniversary All-Time Team", "level": "pro", "years": [], "team_years": null}, {"award": "Titans/Oilers Ring of Honor", "level": "other", "years": [], "team_years": null}, {"award": "Houston Oilers No. 34 retired", "level": "other", "years": [], "team_years": null}, {"award": "Heisman Trophy", "level": "college", "years": [1977], "team_years": []}, {"award": "Consensus All-American", "level": "college", "years": [1977], "team_years": []}, {"award": "First-team All-American", "level": "college", "years": [1975], "team_years": []}, {"award": "Texas Longhorns No. 20 retired", "level": "other", "years": [], "team_years": null}, {"award": "Pro Football Hall of Fame", "level": "other", "years": [1991], "team_years": null}, {"award": "College Football Hall of Fame", "level": "college", "years": [1990], "team_years": null}, {"award": "Bert Bell Award", "level": "pro", "years": [1979], "team_years": [1979]}, {"award": "PFWA All-Rookie Team", "level": "other", "years": [1978], "team_years": [1978]}, {"award": "Davey O'Brien Award", "level": "college", "years": [1977], "team_years": []}, {"award": "All-American", "level": "college", "years": [1975], "team_years": []}], "draft": {"year": 1978, "round": 1, "pick": 1}, "known": {"seasons_with_team": 7, "pro_bowls": 5, "first_team_all_pro": 3, "second_team_all_pro": 0}, "same_name": null, "ids": {"pro_football_reference": "CampEa00", "wikidata": "Q522372", "wikipedia": "Earl Campbell"}}
```
</details>

<details><summary>Al Wistert, 1943 Phil-Pitt Steagles, phi-pre2010.json (the same record is in pit-pre2010.json, with the Eagles in other_teams)</summary>

```json
{"id": "al-wistert", "name": "Al Wistert", "position": "OL", "team": {"seasons": [1943, 1944, 1945, 1946, 1947, 1948, 1949, 1950, 1951], "active_weeks": null, "active_weeks_by_season": null, "numbers": null, "status_by_season": {"1943": ["ACT"], "1944": ["ACT"], "1945": ["ACT"], "1946": ["ACT"], "1947": ["ACT"], "1948": ["ACT"], "1949": ["ACT"], "1950": ["ACT"], "1951": ["ACT"]}, "roster_only_seasons": null, "merged_seasons": {"1943": "Phil-Pitt Steagles"}}, "colleges": [["university-of-michigan", "Michigan"]], "colleges_order": "one school", "no_college": false, "other_teams": [], "awards": [{"award": "NFL Championship", "level": "pro", "years": [1948, 1949], "team_years": [1948, 1949], "title_status": {"1948": "active", "1949": "active"}}, {"award": "First-team All-Pro", "level": "pro", "years": [1944, 1945, 1946, 1947], "team_years": [1944, 1945, 1946, 1947]}, {"award": "Second-team All-Pro", "level": "pro", "years": [1948], "team_years": [1948]}, {"award": "Pro Bowl", "level": "pro", "years": [1950], "team_years": [1950]}, {"award": "NFL 1940s All-Decade Team", "level": "pro", "years": [], "team_years": null}, {"award": "Philadelphia Eagles Hall of Fame", "level": "other", "years": [], "team_years": null}, {"award": "Philadelphia Eagles No. 70 retired", "level": "other", "years": [], "team_years": null}, {"award": "Consensus All-American", "level": "college", "years": [1942], "team_years": []}, {"award": "All-American", "level": "college", "years": [1941], "team_years": []}, {"award": "First-team All-Big Ten", "level": "college", "years": [1942], "team_years": []}, {"award": "Michigan Wolverines No. 11 retired", "level": "other", "years": [], "team_years": null}, {"award": "College Football Hall of Fame", "level": "college", "years": [1968], "team_years": null}], "draft": {"year": 1943, "round": 5, "pick": 32, "source": "https://en.wikipedia.org/wiki/Al_Wistert"}, "known": {"seasons_with_team": 9, "pro_bowls": 1, "first_team_all_pro": 4, "second_team_all_pro": 1}, "same_name": null, "ids": {"pro_football_reference": "WistAl00", "wikidata": "Q954939", "wikipedia": "Al Wistert"}}
```
</details>

<details><summary>Tom Landry, nyg-pre2010.json: Giants player 1950-1955; 1956 NFL title as a Giants coach, 1971 and 1977 Super Bowls as the Cowboys' coach</summary>

```json
{"id": "tom-landry", "name": "Tom Landry", "position": "DB", "team": {"seasons": [1950, 1951, 1952, 1953, 1954, 1955], "active_weeks": null, "active_weeks_by_season": null, "numbers": null, "status_by_season": {"1950": ["ACT"], "1951": ["ACT"], "1952": ["ACT"], "1953": ["ACT"], "1954": ["ACT"], "1955": ["ACT"]}, "roster_only_seasons": null, "merged_seasons": null}, "colleges": [["university-of-texas-at-austin", "Texas"]], "colleges_order": "one school", "no_college": false, "other_teams": [["football-new-york-yankees-aafc", "New York Yankees (AAFC)", 1949, 1949, null, false]], "awards": [{"award": "First-team All-Pro", "level": "pro", "years": [1954], "team_years": [1954]}, {"award": "Pro Bowl", "level": "pro", "years": [1954], "team_years": [1954]}, {"award": "Super Bowl Champion", "level": "pro", "years": [1971, 1977], "team_years": [], "title_status": {"1971": "after playing career", "1977": "after playing career"}}, {"award": "NFL 100th Anniversary All-Time Team", "level": "pro", "years": [], "team_years": null}, {"award": "Dallas Cowboys Ring of Honor", "level": "other", "years": [], "team_years": null}, {"award": "NFL Championship", "level": "pro", "years": [1956], "team_years": [], "title_status": {"1956": "after playing career"}}, {"award": "Pro Football Hall of Fame", "level": "other", "years": [1990], "team_years": null}, {"award": "Second-team All-Pro", "level": "pro", "years": [1955], "team_years": [1955]}], "draft": {"year": 1947, "round": 20, "pick": 184, "source": "https://en.wikipedia.org/wiki/Tom_Landry"}, "known": {"seasons_with_team": 6, "pro_bowls": 1, "first_team_all_pro": 1, "second_team_all_pro": 1}, "same_name": null, "ids": {"pro_football_reference": "LandTo00", "wikidata": "Q1374361", "wikipedia": "Tom Landry"}}
```
</details>

<details><summary>Joey Porter, pit-pre2010.json: shadowed by joey-porter-jr in pit.json</summary>

```json
{"id": "joey-porter", "name": "Joey Porter", "position": "OLB", "team": {"seasons": [1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006], "active_weeks": null, "active_weeks_by_season": null, "numbers": [55], "status_by_season": {"1999": ["ACT"], "2000": ["ACT"], "2001": ["ACT"], "2002": ["ACT"], "2003": ["ACT"], "2004": ["ACT"], "2005": ["ACT"], "2006": ["ACT"]}, "roster_only_seasons": null, "merged_seasons": null}, "colleges": [["colorado-state-university", "Colorado State"]], "colleges_order": "one school", "no_college": false, "other_teams": [["nfl-miami-dolphins", "Miami Dolphins", 2007, 2009, null, false], ["nfl-arizona-cardinals", "Arizona Cardinals", 2010, 2011, 17, false]], "awards": [{"award": "Super Bowl Champion", "level": "pro", "years": [2005], "team_years": [2005], "title_status": {"2005": "active"}}, {"award": "First-team All-Pro", "level": "pro", "years": [2002, 2008], "team_years": [2002]}, {"award": "Second-team All-Pro", "level": "pro", "years": [2004, 2005], "team_years": [2004, 2005]}, {"award": "Pro Bowl", "level": "pro", "years": [2002, 2004, 2005, 2008], "team_years": [2002, 2004, 2005]}, {"award": "NFL 2000s All-Decade Team", "level": "pro", "years": [], "team_years": null}, {"award": "Pittsburgh Steelers All-Time Team", "level": "other", "years": [], "team_years": null}, {"award": "Pittsburgh Steelers Hall of Honor", "level": "other", "years": [], "team_years": null}, {"award": "First-team All-WAC", "level": "college", "years": [1998], "team_years": []}], "draft": {"year": 1999, "round": 3, "pick": 73}, "known": {"seasons_with_team": 8, "pro_bowls": 4, "first_team_all_pro": 2, "second_team_all_pro": 2}, "same_name": {"in_file": [], "in_team_2010_file": ["joey-porter-jr"], "in_league": ["joey-porter-jr"]}, "ids": {"pro_football_reference": "PortJo00", "wikidata": "Q709348", "wikipedia": "Joey Porter"}}
```
</details>

### What didn't build cleanly
- Nothing failed, and every stint person has a room (0 left out).
- 1 + 78 + 8 title-years stay "not on roster file", meaning the title isn't backed by the roster files.
- The 48 one-season "after playing career" cases need a look.
- The source error found in the rebuild diagnosis (`sr/2025.csv` lists Bob Stein, Dick Capp and Ernie Koy as 2025 reserves) doesn't reach these files: their 2025 rows aren't in the committed stints.

## Follow-up (Dec 21, evening): stable-build merged into game-data

**1. Merge.** I merged stable-build into game-data (commit 5c7006e). The only conflict was in `tools/nfl_rosters.py`, where both branches had changed how "NA" is read. **I kept stable-build's version**, `read_csv()`, which reads NA as missing in every field of every nflverse file. I dropped game-data's college-only `MISSING = ("", "NA")` check, because read_csv already covers it. game-data's two college fallbacks stay: the Elias-id lookup in players.csv and the college from the weekly rosters. `build_stints` (weekly rosters) and `build_game_nfl` (season rosters, weekly rosters, players.csv) now read their raw files the same way, so no nflverse file is read without the NA rule.

**2. Rebuild.** I rebuilt the NFL stints and all 64 game files (commit 4113207). Schema 3 is unchanged: the same keys and the same header in every file. check_puzzles passes and exclude_russia removes 0.

**`dick-conn-2010` and `john-babinecz-2010` are gone from ne.json and chi.json.** Their 7 stints (NE 2010–2015, CHI 2010) were built only from rows that are now rejected.

Every other change, by cause. I compared three builds:
- a rebuild of the old game-data code, which matched the committed files exactly (0 changes, so the build is stable);
- the merged code with the row rejection switched off;
- the final build.

| cause | change |
|---|---|
| impossible roster rows rejected | chi.json −1 player (630 → 629), ne.json −1 (603 → 602); stints −7 rows; `review.json`: the stint counts change by 1 and 2. Bernard Williams loses his 2023 PHI CUT row, which wasn't a stint, so his records are unchanged |
| the same, knock-on | `john-babinecz` (chi-pre2010) and `dick-conn` (ne-pre2010) no longer list the removed rooms in `same_name.in_team_2010_file`. index.json: the players and bytes for chi, ne, chi-pre2010 and ne-pre2010 change, and two shadowed names go (John Babinecz at CHI, Dick Conn at NE) |
| "NA" read as missing (merge) | **no change in any game file.** The NA colleges only reach the wing rooms (`nfl.json`), which weren't rebuilt here |

No other record in the 64 files changed. Bob Stein, Dick Capp and Ernie Koy were never in a 2010 file and still aren't. Their pre-2010 records are unchanged.

**3. The three shared PFR ids. In all three cases they are two different people, and one room carries a wrong PFR link.** Nothing has been merged.

| rooms | evidence | verdict |
|---|---|---|
| richie-brown / ryan-brown | Different gsis ids (00-0033423 / 00-0032539), birth dates (1994-04-15 / 1994-06-10), positions (LB / DL), teams (CAR, ATL 2017–19 / CIN 2016–17). The rosters and players.csv give Richie Brown **BrowRi00** and Ryan Brown **BrowRy00**. Richie Brown's Wikipedia infobox says `pfr = BrowRy00`, and Wikidata lists both ids on Richie Brown's item (Q29613715) | **wrong link on richie-brown**, which came from Wikipedia/Wikidata. His id is BrowRi00 |
| tony-washington / tony-washington-2016 | Different gsis ids (00-0030856 / 00-0031931), birth dates (1990-10-18 / 1992-06-01), positions (WR, Appalachian State / LB, Oregon). The rosters and players.csv give **WashTo00** to the WR (2015–17 rows). The LB has no PFR id in nflverse. His Wikipedia infobox ("Tony Washington (linebacker)") and Wikidata (Q16886455) say WashTo00 | **wrong link on tony-washington-2016**, which came from Wikipedia/Wikidata. His real PFR id is not on disk |
| anthony-lucas / anthony-lucas-2026 | Different gsis ids (00-0019730 / 00-0041458), birth dates (1976-11-20 / 2004-10-08), positions (WR, Arkansas, GB 2000 / DL, USC and Texas A&M, DET 2026). Today's players.csv gives **LucaAn00** to the 2026 player. The 2000 WR has no PFR id in the rosters or players.csv, and his room's LucaAn00 comes from an earlier build | **two people, one id. Which side is wrong can't be settled from disk.** PFR gives "00" to the first player of a name, which would make the 1976-born WR LucaAn00 and nflverse's 2026 row the mistake |

**4. The 48 "after playing career" title-years one season after the last roster season.** For each, I checked the player's Wikipedia infobox, already on disk. It lists playing teams (`pastteams`/`teams`) and coaching or front-office jobs (`pastcoaching`) by season. I also checked the season rosters for any row that season. Results:
- **31 were players that season.** Wikipedia's playing career covers the title season, but the roster files end a year early. These are probably seasons on injured reserve, or a late signing.
- **6 were coaches:** Art Shell, Bennie Thompson, Brian Young, Curly Lambeau (player through 1929, Packers head coach through 1949), Steve Owen, and Tom Landry (Giants defensive coordinator 1954–59).
- **11 can't be settled.** For 9 of them, Wikipedia also ends the playing career the season before, yet lists the title (Super Bowls XVII, XV, XVI, IX, XIX, V); they were likely on reserve all season, but nothing on disk says so. jeff-miller and joe-gilliam have no infobox.
  - **joe-gilliam** is a featured room, and **tomorrow's puzzle answer**. Its awards list Super Bowls "1975, 1976", the years the games were played. As seasons, the Steelers' titles are 1974 and 1975; there was no 1976 title for them. I didn't touch it, so tomorrow's answer is unchanged. It's worth a fix after tomorrow.
  - **larry-steinbach**: his "AFL Championship 1934" is the 1934 American Football League, a different league from the 1960s AFL. The "after playing career" label is wrong for him either way.

So "after playing career" is right for 6 of the 48 and wrong for 31, plus the AFL-1934 oddity. The rule needs Wikipedia's career lines as a second check. That's a fix for you to decide; I haven't made it.

**player — 31**

| room | title | last roster season | evidence (Wikipedia infobox career lines covering the title season) |
|---|---|---|---|
| arnold-harrison | Super Bowl 2008 | 2007 | pastteams: Pittsburgh Steelers 2005-2009 |
| billy-miller | Super Bowl 2009 | 2008 | pastteams: New Orleans Saints 2006-2009 |
| brian-baschnagel | Super Bowl 1985 | 1984 | pastteams: Chicago Bears 1976-1985 |
| brian-witherspoon | Super Bowl 2011 | 2010 | pastteams: New York Giants 2010-2012 |
| carlton-williamson | Super Bowl 1988 | 1987 | pastteams: San Francisco 49ers 1981-1988 |
| cedric-james | Super Bowl 2004 | 2003 | pastteams: New England Patriots 2004-2005 |
| charley-young | Super Bowl 1977 | 1976 | pastteams: Dallas Cowboys 1974-1977 |
| dan-campbell | Super Bowl 2009 | 2008 | pastteams: New Orleans Saints 2009-2009 |
| howard-simpson | AFLship 1965 | 1964 | pastteams: Minnesota Vikings 1964-1965; pastteams: Buffalo Bills 1965-1965 |
| james-mungro | Super Bowl 2006 | 2005 | pastteams: Indianapolis Colts 2002-2006 |
| jeff-fisher | Super Bowl 1985 | 1984 | pastteams: Chicago Bears 1981-1985 |
| jeff-stover | Super Bowl 1989 | 1988 | pastteams: San Francisco 49ers 1982-1989; pastteams: San Francisco 49ers 1989-1989 |
| jim-eidson | Super Bowl 1977 | 1976 | pastteams: Dallas Cowboys 1976-1977 |
| jim-finn | Super Bowl 2007 | 2006 | pastteams: New York Giants 2003-2007 |
| johnathan-goddard | Super Bowl 2006 | 2005 | teams: Indianapolis Colts 2005-2006 |
| josh-bell | Super Bowl 2010 | 2009 | pastteams: Green Bay Packers 2009-2010 |
| karl-noonan | Super Bowl 1972 | 1971 | teams: Miami Dolphins 1966-1972 |
| kay-jay-harris | Super Bowl 2007 | 2006 | pastteams: New York Giants 2007-2008 |
| kelvin-korver | Super Bowl 1976 | 1975 | pastteams: Oakland Raiders 1972-1976 |
| larry-steinbach | AFLship 1934 | 1933 | pastteams: St. Louis/Kansas City Blues 1934-1934 |
| mark-simoneau | Super Bowl 2009 | 2008 | pastteams: New Orleans Saints 2006-2009 |
| marvin-thomas | Super Bowl 1998 | 1997 | pastteams: Detroit Lions 1997-1998; pastteams: Denver Broncos 1998-1999 |
| mike-jennings | Super Bowl 2007 | 2006 | pastteams: New York Giants 2004-2007 |
| monte-johnson | Super Bowl 1980 | 1979 | pastteams: Oakland Raiders 1973-1980 |
| na-shan-goddard | Super Bowl 2009 | 2008 | pastteams: Seattle Seahawks 2008-2009; pastteams: New Orleans Saints 2009-2010 |
| phil-francis | Super Bowl 1981 | 1980 | pastteams: San Francisco 49ers 1979-1981 |
| ryan-kuehl | Super Bowl 2007 | 2006 | pastteams: New York Giants 2003-2007 |
| ryan-mcbean | Super Bowl 2012 | 2011 | pastteams: Baltimore Ravens 2012-2012 |
| todd-shell | Super Bowl 1988 | 1987 | teams: San Francisco 49ers 1984-1988 |
| tony-dimidio | Super Bowl 1968 | 1967 | pastteams: New York Jets 1968-1968 |
| travis-curtis | Super Bowl 1991 | 1990 | pastteams: Washington Redskins 1991-1991 |

**coach/executive — 6**

| room | title | last roster season | evidence (Wikipedia infobox career lines covering the title season) |
|---|---|---|---|
| art-shell | Super Bowl 1983 | 1982 | pastcoaching: Los Angeles Raiders 1983-1989 |
| bennie-thompson | Super Bowl 2000 | 1999 | pastcoaching: Baltimore Ravens 2000-2005 |
| brian-young | Super Bowl 2009 | 2008 | pastcoaching: New Orleans Saints 2009-2026; pastcoaching: New Orleans Saints 2009-2010 |
| curly-lambeau | NFLship 1930 | 1929 | pastcoaching: {{Ubl/Green Bay Packers 1920-1949 |
| steve-owen | NFLship 1934 | 1933 | pastcoaching: New York Giants 1930-1953 |
| tom-landry | NFLship 1956 | 1955 | pastcoaching: New York Giants 1954-1959 |

**can't settle — 11**

| room | title | last roster season | evidence (Wikipedia infobox career lines covering the title season) |
|---|---|---|---|
| brad-dusek | Super Bowl 1982 | 1981 | infobox has no career line for the year |
| charlie-phillips | Super Bowl 1980 | 1979 | infobox has no career line for the year |
| cris-crissy | Super Bowl 1982 | 1981 | infobox has no career line for the year |
| dale-mccullers | Super Bowl 1970 | 1969 | infobox has no career line for the year |
| henry-davis | Super Bowl 1974 | 1973 | infobox has no career line for the year |
| jeff-miller | Super Bowl 1996 | 1995 | no infobox |
| joe-gilliam | Super Bowl 1976 | 1975 | no infobox |
| ken-bungarda | Super Bowl 1981 | 1980 | infobox has no career line for the year |
| rickey-claitt | Super Bowl 1982 | 1981 | infobox has no career line for the year |
| ron-saul | Super Bowl 1982 | 1981 | infobox has no career line for the year |
| tim-collier | Super Bowl 1984 | 1983 | infobox has no career line for the year |

**5. person.json, one person per line.** The register is now written one person per line, in id order, after a short header (`person_register.write`). It's 98,464 lines and 17,484,364 bytes, up from a single 17,385,901-byte line. Loaded back, the content is **identical** to stable-build's `person.json`: the same people, ids, names and links, in the same order (checked with `==` on the parsed JSON). A future add or rename will show as a one- or two-line difference.

## Follow-up 2 (Dec 21, evening): title_status from career lines, the older AFLs, featured title years, two PFR ids

**1–2. title_status from the player's own career lines** (`tools/build_game_nfl.py`; it's rule-driven, with no hand list). The rule only looks at a title that the roster files call "after playing career", meaning one from a season after the player's last on any roster. The builder reads the player's own Wikipedia infobox (the article in `ids.wikipedia`), from `data-raw/wiki_infobox.jsonl.gz`:
- `pastteams`/`teams` give the playing lines. Each line's team is matched to a franchise through build_entities' article→team table.
- `pastcoaching`/`pastexec` give the coaching and executive lines.

The rule then decides:
- **A playing line with the title's champion covers the season, and no coaching or executive line does → "not on roster file".** A starred line (Wikipedia's mark for "offseason or practice squad only") doesn't count.
- **A coaching or executive line covers the season → left as "after playing career".**
- **No line covers the season, and the title is one season after the last → "unsettled".** If it's later than that, it stays "after playing career".

The source goes into each pre-2010 file's header, under `sources.career_lines` and `checked.career_lines` (the infobox file's date, 2026-10-20). The per-player article is the record's existing `ids.wikipedia`. The header's `notes.title_status` describes the rule. "unsettled" is a new value for title_status, not a new field.

Applied to all **369** unique "after playing career" titles:

| | one season after the last (the 48) | later (321 more) |
|---|---|---|
| playing line with the champion → **not on roster file** | 25 | **3** (Kendyll Pope 2006, Percy Howard 1977, Walter Young 2005) |
| only a starred line with the champion → **unsettled** (48) / unchanged (later) | 5 | 2 unchanged (Jeff Shoate 2007, Martin Nance 2008) |
| no line for the season → **unsettled** (48) / unchanged (later) | 11 (2 with no article) | 56 unchanged (e.g. Bobby Mitchell, George Halas, John Elway's executive years) |
| coaching or executive line → unchanged | 6 (Art Shell, Bennie Thompson, Brian Young, Curly Lambeau, Steve Owen, Tom Landry) | 260 unchanged |
| moved to its own award (item 3) | 1 (Larry Steinbach) | — |

**This corrects last report's count of 31 players.** Four of them (Cedric James, Marvin Thomas, Tony DiMidio, Na'Shan Goddard) and Howard Simpson's AFL 1965 title only have a *starred* line with the champion that season. My earlier check missed the star. The rule doesn't count those as clear, so they're "unsettled", not "not on roster file". Larry Steinbach's title is now the 1934 league's award (item 3), which carries no title_status. That leaves 25 of the 31.

*Changed to not on roster file (28). The 25 from the 48, plus the 3 marked † from item 2:*

| room | title | files |
|---|---|---|
| arnold-harrison | Super Bowl 2008 | pit-pre2010 |
| billy-miller | Super Bowl 2009 | den-pre2010, hou-pre2010, no-pre2010 |
| brian-baschnagel | Super Bowl 1985 | chi-pre2010 |
| brian-witherspoon | Super Bowl 2011 | det-pre2010, jax-pre2010 |
| carlton-williamson | Super Bowl 1988 | sf-pre2010 |
| charley-young | Super Bowl 1977 | dal-pre2010 |
| dan-campbell | Super Bowl 2009 | dal-pre2010, det-pre2010, nyg-pre2010 |
| james-mungro | Super Bowl 2006 | ind-pre2010 |
| jeff-fisher | Super Bowl 1985 | chi-pre2010 |
| jeff-stover | Super Bowl 1989 | sf-pre2010 |
| jim-eidson | Super Bowl 1977 | dal-pre2010 |
| jim-finn | Super Bowl 2007 | ind-pre2010, nyg-pre2010 |
| johnathan-goddard | Super Bowl 2006 | ind-pre2010 |
| josh-bell | Super Bowl 2010 | den-pre2010, gb-pre2010 |
| karl-noonan | Super Bowl 1972 | mia-pre2010 |
| kay-jay-harris | Super Bowl 2007 | lar-pre2010 |
| kelvin-korver | Super Bowl 1976 | lv-pre2010 |
| kendyll-pope † | Super Bowl 2006 | ind-pre2010 |
| mark-simoneau | Super Bowl 2009 | atl-pre2010, no-pre2010, phi-pre2010 |
| mike-jennings | Super Bowl 2007 | nyg-pre2010 |
| monte-johnson | Super Bowl 1980 | lv-pre2010 |
| percy-howard † | Super Bowl 1977 | dal-pre2010 |
| phil-francis | Super Bowl 1981 | sf-pre2010 |
| ryan-kuehl | Super Bowl 2007 | cle-pre2010, nyg-pre2010, was-pre2010 |
| ryan-mcbean | Super Bowl 2012 | pit-pre2010 |
| todd-shell | Super Bowl 1988 | sf-pre2010 |
| travis-curtis | Super Bowl 1991 | ari-pre2010, min-pre2010, nyj-pre2010, was-pre2010 |
| walter-young † | Super Bowl 2005 | car-pre2010 |

*Changed to unsettled (16). The 11 from last time, plus the 5 marked ‡ whose only line with the champion that season is starred (Wikipedia's mark for offseason or practice squad only):*

| room | title | files |
|---|---|---|
| brad-dusek | Super Bowl 1982 | was-pre2010 |
| cedric-james ‡ | Super Bowl 2004 | dal-pre2010, min-pre2010 |
| charlie-phillips | Super Bowl 1980 | lv-pre2010 |
| cris-crissy | Super Bowl 1982 | was-pre2010 |
| dale-mccullers | Super Bowl 1970 | mia-pre2010 |
| henry-davis | Super Bowl 1974 | nyg-pre2010, pit-pre2010 |
| howard-simpson ‡ | AFLship 1965 | min-pre2010 |
| jeff-miller | Super Bowl 1996 | gb-pre2010 |
| joe-gilliam | Super Bowl 1976 | pit-pre2010 |
| ken-bungarda | Super Bowl 1981 | sf-pre2010 |
| marvin-thomas ‡ | Super Bowl 1998 | det-pre2010 |
| na-shan-goddard ‡ | Super Bowl 2009 | nyg-pre2010, nyj-pre2010, sea-pre2010 |
| rickey-claitt | Super Bowl 1982 | was-pre2010 |
| ron-saul | Super Bowl 1982 | ten-pre2010, was-pre2010 |
| tim-collier | Super Bowl 1984 | ari-pre2010, kc-pre2010, sf-pre2010 |
| tony-dimidio ‡ | Super Bowl 1968 | kc-pre2010 |

**3. The older AFLs.** "AFL Championship" was given to titles from four earlier leagues of the same name. `tools/wiki_awards.py` now names the league: from the article's link (for example "American Football League (1934)"), or else from a title season outside 1960–1969. The award becomes "AFL Championship (1934 league)", "(1926 league)", "(1936–1937 league)", "(1940–1941 league)", "(1944 league)" or "(1946–1950 league)". The game builder applies the same rule when it reads a room's awards. Like any non-league title, these carry no title_status.

| room | was | now | game files |
|---|---|---|---|
| larry-steinbach | AFL Championship 1934 | AFL Championship (1934 league) | ari-, chi-, phi-pre2010 |
| george-grosvenor | AFL Championship 1934 | AFL Championship (1934 league) | ari-, chi-pre2010 |
| tony-kaska | AFL Championship 1934 | AFL Championship (1934 league) | det-pre2010 |
| gordon-paschka | AFL Championship 1946 | AFL Championship (1946–1950 league) | nyg-, phi-, pit-pre2010 |
| walt-zirinsky | AFL Championship 1947 | AFL Championship (1946–1950 league) | lar-pre2010 |
| joel-williams | AFL Championship 1949 | AFL Championship (1946–1950 league) | sf-pre2010 |
| george-tully | AFL Championship 1926 | AFL Championship (1926 league) on the next room rebuild | in no game file: his only stint is the 1927 Frankford Yellow Jackets, a defunct club |

**No titles from the 1936 or 1940 AFLs** are filed anywhere: not in the rooms, not in the featured rooms, not in any infobox highlight line. Wayland Becker's 1941 Columbus Bullies line is a team line, not a title.

The rooms (`data/nfl.json`, `data/rooms/`) still say "AFL Championship" for these 7 rooms. I didn't rebuild them: a room rebuild today also picks up the newer raw files. That would change 584 source links, 257 team lists, 232 jerseys and 89 birthplaces, and add 5 new 2026 rooms, which is well beyond this job. The new names reach the rooms at their next full rebuild.

**4. Featured rooms whose title years look like game years (report only, nothing changed).** I checked every hand-built room's Super Bowl, NFL, AFL, AAFC, college and bowl titles against the champion of each season.

**Every featured Super Bowl title uses the year the game was played, not the season.** That's 10 rooms; the rooms built by the scripts use seasons.

| room | as shown | the seasons | puzzle answer in the next 30 days |
|---|---|---|---|
| joe-gilliam | Super Bowl Champion 1975, 1976 | 1974, 1975 | **yes: Dec 22 (tomorrow)** |
| chuck-howley | Super Bowl Champion 1972; Super Bowl MVP 1971 | 1971; 1970 | no |
| rod-martin | Super Bowl Champion 1981, 1984 | 1980, 1983 | no |
| jeff-hostetler | Super Bowl Champion 1987, 1991 | 1986, 1990 | no |
| troy-brown | Super Bowl Champion 2002, 2004, 2005 | 2001, 2003, 2004 | no |
| ahmad-bradshaw | Super Bowl Champion 2008, 2012 | 2007, 2011 | no |
| albert-mcclellan | Super Bowl Champion 2013, 2019 | 2012, 2018 | no |
| byron-leftwich | Super Bowl Champion (player) 2009; (coordinator) 2021 | 2008; 2020 | no |
| bruce-irvin | Super Bowl XLVIII Champion 2014 | 2013 | no |
| vinny-curry | Super Bowl LII Champion 2018 | 2017 | no |

Bowl titles are shown by game year: pat-white and steve-slaton (Sugar Bowl 2006), pat-white and bill-stewart (Fiesta Bowl 2008), tavon-austin and geno-smith (Orange Bowl 2012). That's how bowls are named ("2006 Sugar Bowl"), but the seasons are 2005, 2007 and 2011. **All the other featured titles are filed by season and match the champion:**
- the NFL and AAFC titles (sam-huff, frank-gatski, gino-marchetti, greasy-neale, marshall-goldberg, buzz-nutter, bill-karr, alex-hawkins, lonnie-warwick, joe-stydahar);
- the college and I-AA national titles;
- the Grey Cups and the ArenaBowl.

Of the 31 puzzle answers from Dec 21 to Jan 20, **joe-gilliam is the only hand-built room**; the others are automatic picks of regular rooms.

**5. Two PFR ids.** `data/model_decisions.json` has a new `outside_ids` section, which build_entities reads. Each entry names the room, the id its article wrongly gives, and the right one (or null), with the reason, the source and the date checked.
- **richie-brown → BrowRi00** (was BrowRy00, Ryan Brown's).
- **tony-washington-2016 → no PFR id** (was WashTo00, the receiver Tony Washington's; his own isn't on disk).

`external_id.json` changes in just those two places.
- In the game files, tony-washington-2016 (hou.json) loses `ids.pro_football_reference` and the "undrafted" draft entry that came from the receiver's players.csv row. `draft` is now null.
- richie-brown is in no game file: he has no stints, because the stint builder finds no roster row matching his room.
- **Open: anthony-lucas / anthony-lucas-2026** share LucaAn00, and which one PFR means can't be settled from disk. It's listed under `outside_ids.open`; nothing has changed.

**6. Rebuild.** I rebuilt all 64 game files. **Schema 3 is unchanged**: there's no new or missing key in any header or any player record, and `schema` is still 3. Every record that changed:
- the 28 + 16 title_status changes above (44 unique titles, 77 records in 27 pre-2010 files);
- the 6 AFL renames (title_status removed with them);
- tony-washington-2016 in hou.json.

The 32 pre-2010 headers gain `sources.career_lines`, `checked.career_lines` and a longer `notes.title_status`. index.json changes only in the byte counts. No main (2010-on) file changed apart from hou.json. The stint files and review.json are unchanged. check_puzzles passes, and exclude_russia removes 0. **Today's and tomorrow's answers are unchanged** (johnny-mize, joe-gilliam; no featured room was touched).
