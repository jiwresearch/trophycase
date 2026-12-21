# FIX_AWARDS — award build fixes (branch `fix-awards`, Dec 20, 2026)

Work done only in `~/code/trophycase` on branch `fix-awards` (made from `data-model` at 795f5d7). No network, no CBBD or Odds API
calls, `tools/load_cbb.py` not run. Nothing was merged or pushed, and `main` was not touched. `data/room_fixes.json` was not needed:
every fix is in the build code.

## A. Is the live site built from main, and does main have these errors?

Yes and yes.
- The site is GitHub Pages' legacy build from `main`, and the Dec 19 push was confirmed as built.
- `origin/main` is 795f5d7, the same commit as `data-model`, which this branch starts from.
  `git diff --quiet origin/main data-model` finds no difference. So every error below is live on trophycase.fyi.
- The local `main` ref is stale (1a31738) because nothing was fetched. That's expected, since this job allowed no network.

## B. Puzzle and pick athletes in the next 14 days with an affected award row

`data/puzzles.json` ends on Dec 13, so every day from Dec 20 to Jan 3 comes from `data/auto_picks.json`.

| Day | Athlete | Affected? |
|---|---|---|
| Dec 20 (today) | eddie-mathews | no |
| Dec 21 | johnny-mize | no |
| Dec 22 | joe-gilliam | no |
| Dec 23 | darnell-wright | no |
| Dec 24 | walter-jones | no |
| Dec 25 | jerry-lucas | bug 5 only: 5 college rows before his pro career (NCAA Champion 1960, Final Four MOP, national player of the year, All-American). The rows were right and stay; only the new level tag is added. Nothing on the page changes. |
| Dec 26 | george-brett | no |
| Dec 27 | elena-delle-donne | bug 5 only: 10 college rows (All-American, Academic All-American …). Tag only, as for Lucas. |
| Dec 28 | bobby-bell | no |
| Dec 29 | ken-riley | no |
| Dec 30 | chipper-jones | no |
| Dec 31 | don-maynard | yes, from bug 1's cause. Pro Football Hall of Fame "1987, 2024 (×2)" becomes "1987": the 2024 came from prose on the Hall of Fame list page. |
| Jan 1 | david-ortiz | no |
| Jan 2 | andre-reed | no |
| Jan 3 | pee-wee-reese | no |

**Do any puzzle answers change?** No.
- `puzzles.json` and `auto_picks.json` are unchanged, and `check_puzzles.py` passes (364 automatic picks settled to 2027-12-18).
- Today's answer (Eddie Mathews) is untouched.
- The only visible change to an upcoming answer's room is Don Maynard's Hall of Fame year, on Dec 31.

## The bugs: causes, fixes, rows before and after

The "before" figures are the committed data at 795f5d7; "after" is this branch.

### 1. Heisman 2021 on nine rooms

**Cause.** `award_lists.rows_of` split the whole page on `|-`, so a table's last row ran on into everything after the table. `single_list` then took the people in the first four cells of that row.
- On the Heisman page, the last table is the ceremony venues, and it ends with "Jazz at Lincoln Center … 2021–present".
- Its 4th "cell" was the prose under it, which links runners-up and other players. Fifteen players got 2021, and eight of them have rooms.
- So this was not a non-winners table read as winners. It was prose read as part of the last row.

**Same fault on the other pages read by this code** (all 58 pages compared before and after):
- **AFL MVP 1960:** Lance Alworth and Daryle Lamonica got it, along with two players without rooms. These came from links in the prose after the table.
- **Pro Football Hall of Fame:** 21 rooms got a false 2024 or 1993 year from prose, for example "the Texans (Andre Johnson, class of 2024)".
- **First-team All-AFL 1961 and 1962:** Larry Garron and Gene Mingo, from "Other selections" prose. They were second-team picks.
- No other year of the Heisman list had the fault.

**Fix.**
- `rows_of` now reads rows only inside `{| … |}` tables.
- The All-Pro and All-AFL season pages before about 1960 have no tables (each team is a list of lines), so `team_page` keeps reading those line by line (`lines_and_rows`). That keeps their 518 All-Pro rows.
- A second cause of false Heisman rows sat in `wiki_awards.py`. Its rule matched any line containing "heisman":
  - Ray Buivid: "Third in Heisman Trophy voting (1936)"
  - Marques Tuiasosopo: "8th in Heisman voting (2000)"
  - Joe Guyon: "Tech All-Era Team (John Heisman era)"
  
  It now matches only the award itself.

**Two more resolver faults, found while checking the gains and losses:**
- **Name matching (`by_name`) on pro awards.** It accepted a namesake who hadn't played yet, because the window starts at rookie season −6. Larry Brown the 1978 tackle got Larry Brown the running back's 1972 MVP.
  - Pro awards now rule out a namesake whose first season (if after 1974) is more than a year after the award.
  - players.csv starts every pre-1974 career in 1974, so that's as far as the rule can be trusted.
  - This also restored Dexter Jackson's real Super Bowl XXXVII MVP (2002 season).
- **`{{sortname|First|Last}}` with no target.** On Wikipedia this links the article "First Last". We fell back to name matching instead, which failed whenever there were namesakes.
  - Following the link restores real winners, for example: Andre Johnson HOF 2024, Steve Young MVP and Super Bowl MVP 1994, Cam Newton MVP 2015, Adrian Peterson MVP 2012, David Pollack Lombardi 2004, Jerry Rice HOF 2010, Reggie White HOF 2006.

| | before | after |
|---|---|---|
| Rooms with Heisman 2021 | 9 | 1 (bryce-young) |
| Heisman years with more than one room | 2021 (9), 2000 (2) | none |
| Heisman rows | 83 | 73 |
| Pro Football HOF rows dated 2024 | 23 | 7 (the real class: Freeney, Gradishar, Hester, Andre Johnson, McMichael, Peppers, Willis) |
| AFL MVP 1960 | abner-haynes, daryle-lamonica, lance-alworth | abner-haynes |
| NFL MVP 1972 | larry-brown, larry-brown-1978 | larry-brown |
| Award-list player-years (58 pages) | 48 lost, each checked as wrong: Heisman 2021 ×15, HOF wrong years ×24, AFL MVP 1960 ×4, All-AFL ×2, NFL MVP 1972 ×1, Pro Bowl 1978 ×1 (moved to the right Charlie Johnson), Lombardi ×1 (Glover's other Wikidata id) | 48 gained, each checked as a real winner or year |

### 2. College conference Player of the Year awards labelled "NFL Offensive/Defensive Player of the Year"

**Cause.** In `wiki_awards.py`, the infobox rules `offensive player of the year` and `defensive player of the year` (and the rookie, comeback and MVP rules) match anywhere in a line.
- The only guard was a regex of college words.
- That regex missed most conference abbreviations, for example "MW Offensive Player of the Year" (Ashton Jeanty, Andy Dalton, Alex Smith), MVFC, OVC, PFL, GSC, MIAA, SLC, NEC and PCAA.
- It also missed other leagues: UFL, USFL, the Arena AFL, af2, IFL, the Italian and German leagues, and the Regional Football League.

**Fix.**
- A line counts as an NFL-named award only when the words before the award phrase are a pro-football voter: nothing, NFL, AP, PFWA, UPI, NEA, The Sporting News, and the like (`NFL_VOTERS`). Anything else keeps its own name.
- The AAFC MVP is still filed as NFL MVP, as the build did on purpose before.
- `build_nfl.py` also handles an NFL-named award dated only before the player's first season. That's a college award with the same name, so it keeps its own label.
  - Michael Penix Jr.'s "AP Comeback Player of the Year (2022)" is college football's.

| | before | after |
|---|---|---|
| NFL OPOY + DPOY rows | 252 | 103 |
| NFL OPOY/DPOY rows dated before the room's first season | 131 | 0 |
| NFL OPOY/DPOY rows given their real label | — | 150 (76 DPOY, 74 OPOY): the 131 pre-career college rows, plus UFL/USFL/Arena/other leagues' awards won during or after NFL careers |
| Other NFL-named rows given their real label | — | 6 DROY, 2 OROY, 10 "Rookie of the Year", 4 NFL MVP, 1 Comeback |

### 3. AFL MVP 1960 on Alworth and Lamonica; DROY 2013 on Lorenzo Jerome; Players Choice 1999–2000 on pedro-martinez-1993

| Case | Name matching or id? | Cause | Fix |
|---|---|---|---|
| Alworth and Lamonica, AFL MVP 1960 | **Link (id).** Each was a real link to his own article. | Bug 1's prose fault: the AFL MVP page's last table row ran into prose that links both. | `rows_of` reads tables only. |
| Lorenzo Jerome, NFL DROY 2013 | **His own infobox (id).** No matching involved. | His infobox says "NEC Defensive Rookie of the Year (2013)", the Northeast Conference award at Saint Francis, and bug 2's rule read it as the NFL award. | The voter check (bug 2). |
| pedro-martinez-1993, Players Choice | **Id.** Lahman's `AwardsPlayers` files the rows under the wrong playerID. | Lahman puts 13 of Pedro Martinez's award rows (Players Choice Outstanding Pitcher 1997–2000, Players Choice Player of the Year 1999, Pitcher of the Month and Player of the Week rows) under `martipe03`, the left-handed reliever who played 1993–97, instead of `martipe02`. | `LAHMAN_AWARD_ID_FIX` in `build_mlb.py` moves them to the Hall of Famer's room. |

The same scan (award year outside the career, with a same-named player active that year) found two more Lahman errors, also fixed:
- Chris Carpenter's 2009 Comeback Player of the Year was on chris-carpenter-2011.
- Bobby Avila's 1954 Sporting News Player of the Year was on Bobby Ayala.

| | before | after |
|---|---|---|
| NFL DROY 2013 | kiko-alonso, lorenzo-jerome, sheldon-richardson | kiko-alonso (PFWA), sheldon-richardson (AP) |
| Players Choice rows on pedro-martinez-1993 | 2 award rows (5 award-years) | 0; now on pedro-martinez |
| MLB rooms changed | — | 6 (pedro-martinez, pedro-martinez-1993, chris-carpenter, chris-carpenter-2011, bobby-avila, bobby-ayala) |

### 4. Rich Glover's 1972 Lombardi listed twice

**Cause.** Wikidata has two entries for him (`G/GloverRi20` and `G/GlovRi20`), and each carries the 1972 Lombardi Award. `build_nfl.py` added Wikidata awards without checking whether the room already had that award.

**Fix.** A Wikidata award the room already has now adds its years to that row instead of making a second row.

| | before | after |
|---|---|---|
| Rich Glover Lombardi rows | 2 | 1 |
| Rooms in any wing with one award-year listed twice | 1 (Glover) | 0 |

### 5. Basketball: college and FIBA youth awards counted as pro awards

**Cause.** Nothing in the data recorded an award's level. "ACC Rookie of the Year", "NIT champion", "SEC Tournament MVP" and "FIBA Under-19 World Cup MVP" all look like pro awards by name, which is how the audit counted 488 of them "before the first pro season".
- The rows themselves are real honours with the right years.
- None was filed under an NBA, WNBA or ABA name. Rows at that level dated before the pro career: 0 before, and 0 after.

**Fix.**
- New `tools/award_level.py` classifies an award as school, youth, college, the wing's own pro league, or other. Other covers other pro leagues, senior national teams, halls of fame and retired numbers.
- `build_hoops.py` writes the level as a 4th element on each college, youth or school entry of the award table: 1,419 award names, used by 9,709 rows.
- The page reads only the first three elements, so nothing on the site changes.
- `check_awards.py` uses the same function.
- The Adriatic "ABA League" and the G League / D-League are kept out of the NBA pro level.

| | before | after |
|---|---|---|
| Basketball rows marked college/youth/school | 0 | 9,709 |
| NBA/WNBA/ABA-level rows before the pro career | 0 | 0 |
| Unmarked "MVP/ROY/champion"-type rows before the pro career | 1,360 by the audit's wider filter (488 by its narrower one) | 103, all legitimate: senior FIBA/World Championship medals and MVPs (national team), and other pro leagues before the NBA (BSN, LBL, NZNBL, Liga Femenina, Brazilian, Angolan …) |

No basketball room's award names or years changed.

### Left alone: coach and executive titles on player rooms

`check_awards.py` lists 342 rows on 205 rooms: Super Bowl, NFL, AFL and AAFC titles dated after the playing career, which are coaching or front-office titles. Not changed, as asked, until rooms have coach roles. The full list is at the end.

## tools/check_awards.py

Run it from the repo root as `python3 tools/check_awards.py`, or with `--list` for every row. It reads the rooms the way the page shows them: the wing rows, then the featured athletes in `index.html`, then `curated.json` set/add.

It **fails** on:
1. **A single-winner award with more winners in a year than it has.**
   - MLB MVP, Cy Young and Rookie of the Year allow two (one per league).
   - The Wooden and Naismith awards allow two (men's and women's).
   - The Butkus Award allows three from 2008 (college, pro and high school).
   - `ALLOW` lists the real splits, each with its reason: 1981 Vezina, NFL MVP 2003, 1997 and 1955, AAFC MVP 1948, Super Bowl XII, DROY 1980, NBA ROY 1971/1995/2000, MLB ROY 1976/1979, World Series MVP 1981/2001, NLCS MVP 1990/2016/2017, Cy Young 1969, NL MVP 1979, and the Rocket Richard ties.
2. **The same person, award and year twice.**
3. **A pro award (the wing's own league, by `award_level.py`) dated before the room's first season.**
   - The AFL counts as the pro AFL only in 1960–69. The 1926/1936/1940 AFLs and the Arena league share the initials.

It **notes** but doesn't fail on:
- coach and executive titles after the career (342);
- a team title one season before the era (69): practice-squad or injured-reserve years, which get a ring but aren't counted in the era.

**Before and after:**

| | committed data | this branch |
|---|---|---|
| pro award before the first pro season | 192 | 20 |
| same person, award, year twice | 1 | 0 |
| single-winner award, too many winners | 220 | 126 |
| exit | 1 | 1 (still fails, see below) |

**What it still flags** (none of these are bugs 1–5; the full lists are at the end):
- **20 "pro before career"**, in four groups:
  - 13 Super Bowl rings two or more seasons before the era, for example Anthony Levine 2010 and Kliff Kingsbury 2003. These are practice-squad or IR seasons, so the era (roster seasons only) starts late.
  - Pro Bowl 1938 for Bill Moore and Gordon Gore. That was the January 1939 game, and the era starts in 1939.
  - George Tully's 1926 AFL All-Pro, and Pike Johnson's 1917 pre-NFL All-Pro.
  - 3 Negro Leagues All-Star rows one year before the Lahman career.
- **126 "too many winners"**:
  - **Different selectors under one name (about 33):** NFL MVP, OPOY, DPOY, DROY and Comeback (AP, PFWA, UPI, NEA, The Sporting News) all appear in infoboxes as one name.
    - For example, NFL DPOY 1981 (Klecko, Dean and Taylor) and DROY 2013 (Alonso PFWA, Richardson AP).
    - Fixing these needs a selector field.
  - **Nominees listed as winners:** Walter Payton Man of the Year (17 years), where team nominees appear on infoboxes.
  - **Hobey Baker finalists listed as winners** (33 years). This is NHL data, from a different build.
  - **Rimington Trophy (13 years) on long-retired centers**, probably a "Rimington" honour of another kind, not checked.
  - **NHL season-year mismatches**, for example Calder 1999 (Drury 1998–99, Gomez 1999–2000) and Hart 1999 (Jagr, Pronger). Sources label a season by its first or its last year.
  - **Pre-1982 Vezinas**, which went to a team's goalies, including the 1981 split.
  - A few single cases not yet checked.

## Every room whose awards changed

| Wing | Room | Removed | Added |
|---|---|---|---|
| nfl | aaron-moog | NFL Defensive Player of the Year 1984 | PCAA Co-Defensive Player of the Year 1984 |
| nfl | aaron-patrick | NFL Defensive Player of the Year 2019 | OVC Defensive Player of the Year 2019 |
| nfl | adam-trautman | NFL Offensive Player of the Year 2019 | PFL Offensive Player of the Year 2019 |
| nfl | adam-vinatieri | Pro Football Hall of Fame 2024, 2026 ×2 | Pro Football Hall of Fame 2026 |
| nfl | alex-smith | NFL Offensive Player of the Year 2004 | MW Offensive Player of the Year 2004 |
| nfl | andrew-luck | Heisman Trophy 2021 | — |
| nfl | andy-dalton | NFL Offensive Player of the Year 2009–2010 ×2 | MW Offensive Player of the Year 2009–2010 ×2 |
| nfl | angel-rubio | NFL Defensive Player of the Year 1997 | OVC Defensive Player of the Year 1997 |
| nfl | anthony-maddox | NFL Defensive Player of the Year 2003 | GSC Defensive Player of the Year 2003 |
| nfl | ashton-jeanty | NFL Offensive Player of the Year 2023–2024 ×2 | MW Offensive Player of the Year 2023–2024 ×2 |
| nfl | austen-lane | NFL Defensive Player of the Year 2009 | OVC Defensive Player of the Year 2009 |
| nfl | barry-wagner | NFL Offensive Player of the Year 1997 | AFL Offensive Player of the Year 1997 |
| nfl | beau-bell | NFL Defensive Player of the Year 2007, 2017 ×2 | AFL Defensive Player of the Year 2017; MW Defensive Player of the Year 2007 |
| nfl | bill-bergey | NFL Defensive Rookie of the Year 1969 | AFL Defensive Rookie of the Year 1969 |
| nfl | billy-shaw | Pro Football Hall of Fame 1993, 1999, 2024 ×3 | Pro Football Hall of Fame 1999 |
| nfl | bobby-bell | Pro Football Hall of Fame | Pro Football Hall of Fame 1983 |
| nfl | bradlee-van-pelt | NFL Offensive Player of the Year 2002–2003 ×2 | MW Offensive Player of the Year 2002–2003 ×2 |
| nfl | brandon-williams-2013-2 | NFL Defensive Player of the Year 2012 | MIAA Defensive Player of the Year 2012 |
| nfl | breeland-speaks | NFL Defensive Player of the Year | UFL Defensive Player of the Year |
| nfl | brent-jones | NFL Offensive Player of the Year 1985 | WFC Offensive Player of the Year 1985 |
| nfl | brett-rypien | NFL Offensive Player of the Year 2018 | MW Offensive Player of the Year 2018 |
| nfl | brian-johnston-2008 | NFL Defensive Player of the Year 2006–2007 ×2 | Big South Defensive Player of the Year 2006–2007 ×2 |
| nfl | brian-westbrook | NFL Offensive Player of the Year 2000–2001 ×2 | A-10 Offensive Player of the Year 2000–2001 ×2 |
| nfl | brock-mogensen | NFL Defensive Player of the Year 2023 | MVFC Defensive Player of the Year 2023 |
| nfl | bryce-perkins | NFL Offensive Player of the Year 2025 | UFL Offensive Player of the Year 2025 |
| nfl | bud-grant | Pro Football Hall of Fame 1993–1994 ×2 | Pro Football Hall of Fame 1994 |
| nfl | cade-mcnown | NFL Offensive Player of the Year 1998 | Pac 10 Co-Offensive Player of the Year 1998 |
| nfl | caleb-johnson | NFL Defensive Player of the Year 2020 | Southland co-Defensive Player of the Year 2020 |
| nfl | cam-gill | NFL Defensive Player of the Year 2018–2019, 2026 ×3 | UFL Defensive Player of the Year 2026; NEC Defensive Player of the Year 2018–2019 ×2 |
| nfl | cam-miller | NFL Offensive Player of the Year 2024 | MVFC Offensive Player of the Year 2024 |
| nfl | cam-newton-2011 | — | Maxwell Award 2010; Bert Bell Award 2015; Davey O'Brien Award 2010 |
| nfl | cam-ward | NFL Offensive Player of the Year 2021 | SLC Offensive Player of the Year 2021 |
| nfl | cameron-thomas | NFL Defensive Player of the Year 2021 | MW Defensive Player of the Year 2021 |
| nfl | cecil-shorts | NFL Offensive Player of the Year 2009 | D3Football.com Offensive Player of the Year 2009 |
| nfl | chad-hall | NFL Offensive Player of the Year 2007 | MW Offensive Player of the Year 2007 |
| nfl | chad-lavalais | NFL Defensive Player of the Year 2003 | National Defensive Player of the Year 2003 |
| nfl | charles-tillman | NFL Defensive Rookie of the Year 2003 | FD Defensive Rookie of the Year 2003 |
| nfl | charlie-johnson-2006 | Pro Bowl 1978 | — |
| nfl | chris-garrett | NFL Defensive Player of the Year 2019 | NSIC Defensive Player of the Year 2019 |
| nfl | chris-greisen | NFL Offensive Player of the Year 2007, 2010 ×2 | AFL Offensive Player of the Year 2007, 2010 ×2 |
| nfl | chris-jackson-2000 | NFL Offensive Player of the Year 2003, 2008 ×2 | AFL Offensive Player of the Year 2003, 2008 ×2 |
| nfl | chris-johnson-2026 | NFL Defensive Player of the Year 2025 | MW co-Defensive Player of the Year 2025 |
| nfl | chris-odom | NFL Defensive Player of the Year | USFL Defensive Player of the Year |
| nfl | chris-rowland | NFL Offensive Player of the Year 2019 | OVC Offensive Player of the Year 2019 |
| nfl | chris-streveler | NFL Offensive Player of the Year 2017 | MVFC Offensive Player of the Year 2017 |
| nfl | christian-mccaffrey | Heisman Trophy 2021 | — |
| nfl | chuck-muncie | Heisman Trophy 2021 | — |
| nfl | clayton-holmes | NFL Defensive Player of the Year 1991 | SAC Defensive Player of the Year 1991 |
| nfl | cliff-harris | Pro Football Hall of Fame | Pro Football Hall of Fame 2020 |
| nfl | cody-schrader | NFL Offensive Player of the Year 2021 | GLVC Co-Offensive Player of the Year 2021 |
| nfl | cole-kelley | — | SLC Offensive Player of the Year 2020 |
| nfl | colt-mccoy | Heisman Trophy 2021 | — |
| nfl | curtis-weaver | NFL Defensive Player of the Year 2019 | MW Defensive Player of the Year 2019 |
| nfl | damon-sheehy-guiseppi | — | Italian Football League Offensive Player of the Year 2024 |
| nfl | damontae-kazee | NFL Defensive Player of the Year 2015–2016 ×2 | MW Defensive Player of the Year 2015–2016 ×2 |
| nfl | dan-morgan-2001 | — | Butkus Award 2000 |
| nfl | danny-woodhead | NFL Offensive Player of the Year 2005–2007 ×3 | RMAC Offensive Player of the Year 2005–2007 ×3 |
| nfl | daryle-lamonica | AFL MVP 1960, 1967, 1969 ×3 | AFL MVP 1967, 1969 ×2 |
| nfl | david-kircus | NFL Offensive Player of the Year 2002 | GLIAC Co-Offensive Player of the Year 2002 |
| nfl | davion-davis | NFL Offensive Player of the Year 2017 | SLC Offensive Player of the Year 2017 |
| nfl | de-angelo-henderson-sr | NFL Offensive Player of the Year 2015 | Big South Offensive Player of the Year 2015 |
| nfl | dedric-ward | NFL Offensive Player of the Year 1995–1996 ×2 | Gateway Offensive Player Of The Year 1995–1996 ×2 |
| nfl | deon-lacey | NFL Defensive Player of the Year 2011 | GSC Defensive Player of the Year 2011 |
| nfl | derek-carr | NFL Offensive Player of the Year 2012–2013 ×2 | MW Offensive Player of the Year 2012–2013 ×2 |
| nfl | derrek-tuszka | NFL Defensive Player of the Year 2019 | MVFC Defensive Player of the Year 2019 |
| nfl | derrick-ross | NFL Offensive Rookie of the Year | IFL Offensive Rookie of the Year |
| nfl | deshone-myles | NFL Defensive Player of the Year 1996 | 1996 Big West Defensive Player of the Year 1996 |
| nfl | devin-lloyd | NFL Defensive Player of the Year 2021 | Pat Tillman Defensive Player of the Year 2021 |
| nfl | dick-anderson-1968 | NFL Defensive Rookie of the Year 1968 | AFL co-Defensive Rookie of the Year 1968 |
| nfl | dickie-post | NFL Offensive Rookie of the Year 1967 | AFL Offensive Rookie of the Year 1967 |
| nfl | doak-walker | Pro Football Hall of Fame 1986, 1993 ×2 | Pro Football Hall of Fame 1986 |
| nfl | dominic-rhodes | NFL Offensive Player of the Year 2011 | UFL's Offensive Player of the Year 2011 |
| nfl | don-maynard | Pro Football Hall of Fame 1987, 2024 ×2 | Pro Football Hall of Fame 1987 |
| nfl | donald-payne | NFL Defensive Player of the Year 2014–2016 ×3 | PFL Defensive Player of the Year 2014–2016 ×3 |
| nfl | donnel-pumphrey | NFL Offensive Player of the Year 2015–2016 ×2 | MW Offensive Player of the Year 2015–2016 ×2 |
| nfl | donovan-morgan | Rookie of the Year | Af2 Rookie of the Year |
| nfl | dustin-vaughan | NFL Offensive Player of the Year 2012–2013 ×2 | LSC Offensive Player of the Year 2012–2013 ×2 |
| nfl | dylan-donahue | NFL Defensive Player of the Year 2016 | GSC Defensive Player of the year 2016 |
| nfl | easton-stick | NFL Offensive Player of the Year 2018 | MVFC Offensive Player of the Year 2018 |
| nfl | ellis-johnson-1995 | NFL Defensive Player of the Year 1994 | CNN Defensive Player of the Year 1994 |
| nfl | eric-bakhtiari | NFL Defensive Player of the Year 2006–2007 ×2 | PFL Defensive Player of the Year 2006–2007 ×2 |
| nfl | eric-dungey | NFL Offensive Player of the Year 2018 | ECAC Offensive Player of the Year 2018 |
| nfl | eric-weddle | NFL Defensive Player of the Year 2005–2006 ×2 | MW Defensive Player of the Year 2005–2006 ×2 |
| nfl | ethan-brooks | NFL Defensive Player of the Year 1995 | NESCAC defensive player of the year 1995 |
| nfl | everett-mciver | NFL Defensive Player of the Year 1991–1992 ×2 | CIAA Defensive player of the year 1991–1992 ×2 |
| nfl | fred-dean | Pro Football Hall of Fame | Pro Football Hall of Fame 2008 |
| nfl | fritz-pollard | Pro Football Hall of Fame 2005, 2024 ×2 | Pro Football Hall of Fame 2005 |
| nfl | garrett-grayson | NFL Offensive Player of the Year 2014 | MW Offensive Player of the Year 2014 |
| nfl | gene-mingo | First-team All-AFL 1962 | — |
| nfl | george-atkinson | NFL Defensive Rookie of the Year 1968 | AFL co-Defensive Rookie of the Year 1968 |
| nfl | gunner-olszewski | NFL Defensive Player of the Year 2018 | NSIC Defensive Player of the Year 2018 |
| nfl | hakeem-butler | NFL Offensive Player of the Year 2024, 2026 ×2 | UFL Offensive Player of the Year 2024, 2026 ×2 |
| nfl | isaiah-davis | NFL Offensive Player of the Year 2023 | MVFC Co-Offensive Player of the Year 2023 |
| nfl | isaiah-trufant | NFL Defensive Player of the Year 2010 | UFL Defensive Player of the Year 2010 |
| nfl | j-t-hassell | NFL Defensive Player of the Year 2018 | GSC Defensive Player of the Year 2018 |
| nfl | ja-seem-reed | NFL Offensive Player of the Year 2024 | PFL Offensive Player of the Year 2024 |
| nfl | jabril-cox | NFL Defensive Player of the Year 2018 | MVFC Defensive Player of the Year 2018 |
| nfl | jackson-woodard | NFL Defensive Player of the Year 2024 | MW Defensive Player of the Year 2024 |
| nfl | jacoby-jones | NFL Offensive Player of the Year 2006 | SIAC Offensive Player of the Year 2006 |
| nfl | jake-kumerow | NFL Offensive Player of the Year 2014 | D3Football.com Offensive Player of the Year 2014 |
| nfl | jaleel-mclaughlin | NFL Offensive Player of the Year 2019, 2022 ×2 | MVFC Offensive Player of the Year 2022; MEC Offensive Player of the Year 2019 |
| nfl | jalyx-hunt | NFL Defensive Player of the Year 2023 | SLC Defensive Player of the Year 2023 |
| nfl | jamal-robertson | NFL Offensive Player of the Year 2000 | OAC co-Offensive Player of the Year 2000 |
| nfl | jason-stewart | NFL Defensive Player of the Year 2014 | AFL Defensive Player of the Year 2014 |
| nfl | jaylen-warren | NFL Offensive Player of the Year 2018 | NJCAA National Offensive Player of the Year 2018 |
| nfl | jerome-pathon | Rookie of the Year 1993 | AUS Football Rookie of the Year 1993; CIAU Football Rookie of the Year 1993 |
| nfl | jerrell-freeman | NFL Defensive Player of the Year 2007 | D3Football.com Defensive Player of the Year 2007 |
| nfl | jerry-azumah | NFL Offensive Player of the Year 1998 | Atlantic 10 Offensive Player of the Year 1998 |
| nfl | jerry-butler | — | Sporting News AFC Rookie of the Year 1979 |
| nfl | jerry-hughes | NFL Defensive Player of the Year 2008–2009 ×2 | MW Defensive Player of the Year 2008–2009 ×2 |
| nfl | jerry-rice | Pro Football Hall of Fame | Pro Football Hall of Fame 2010 |
| nfl | jessie-tuggle | NFL Defensive Player of the Year 1986 | GSC Defensive Player of the Year 1986 |
| nfl | jim-jensen-1981 | NFL Offensive Player of the Year 1980 | Yankee Offensive Player of the Year 1980 |
| nfl | jim-kelly-1986 | Rookie of the Year 1984; Pro Football Hall of Fame | USFL Rookie of the Year 1984; Pro Football Hall of Fame 2002 |
| nfl | jimmy-garoppolo | NFL Offensive Player of the Year 2013 | OVC Offensive Player of the Year 2013 |
| nfl | joe-fishback | NFL Defensive Player of the Year 1989 | SAC Defensive Player of the Year 1989 |
| nfl | joe-guyon | Heisman Trophy | — |
| nfl | joe-powell | NFL Defensive Rookie of the Year | PIFL Defensive Rookie of the Year |
| nfl | john-beck | NFL Offensive Player of the Year 2006 | MW Offensive Player of the Year 2006 |
| nfl | john-cominsky | NFL Defensive Player of the Year 2018 | MEC Defensive Player of the Year 2018 |
| nfl | john-elway | Heisman Trophy 2021 | — |
| nfl | john-jurkovic | NFL Defensive Player of the Year 1988–1989 ×2 | GCAC Defensive Player of the Year 1988–1989 ×2 |
| nfl | john-michels-1996 | Rookie of the Year 1996 | Green Bay Packers Rookie of the Year 1996 |
| nfl | johnnie-harris | NFL Defensive Player of the Year 1998 | AFL Defensive Player of the Year 1998 |
| nfl | jonathan-brown | NFL Defensive Player of the Year 2007 | 2007 CFL East Outstanding Defensive Player of the Year 2007 |
| nfl | jordan-ta-amu | NFL Offensive Player of the Year 2023 | XFL Offensive Player of the Year 2023 |
| nfl | josh-johnson | NFL Offensive Player of the Year 2005–2006 ×2 | PFL Offensive Player of the Year 2005–2006 ×2 |
| nfl | joshua-onujiogu | NFL Defensive Player of the Year 2019, 2021 ×2 | MASCAC Defensive Player of the Year 2019, 2021 ×2 |
| nfl | kaleb-proctor | NFL Defensive Player of the Year 2025 | Southland Defensive Player of the Year 2025 |
| nfl | kareem-moore | NFL Defensive Player of the Year 2007 | SLC Defensive Player of the Year 2007 |
| nfl | kavika-pittman | NFL Defensive Player of the Year 1995 | Louisiana Defensive Player of the Year 1995 |
| nfl | keith-mccants | NFL Defensive Player of the Year 1989 | CBS National Defensive Player of the Year 1989 |
| nfl | kellen-moore | NFL Offensive Player of the Year 2011 | MW Offensive Player of the Year 2011 |
| nfl | ken-hutcherson | NFL Defensive Player of the Year 1972 | GSC Defensive Player of the Year 1972 |
| nfl | ken-stabler | Pro Football Hall of Fame 2016, 2024 ×2 | Pro Football Hall of Fame 2016 |
| nfl | kendal-smith | NFL Offensive Player of the Year 1988 | PCAA Offensive Player of the Year 1988 |
| nfl | kevin-greene | Pro Football Hall of Fame | Pro Football Hall of Fame 2016 |
| nfl | kevin-mcdougal | NFL Offensive Player of the Year 1999 | MW Offensive Player of the Year 1999 |
| nfl | kevin-sweeney | NFL Offensive Player of the Year 1985–1986 ×2 | PCAA Offensive Player of the Year 1985–1986 ×2 |
| nfl | kevin-thomas-2002 | NFL Defensive Player of the Year 2001 | MW Defensive Player of the Year 2001 |
| nfl | kirk-morrison | NFL Defensive Player of the Year 2003–2004 ×2 | MW Defensive Player of the Year 2003–2004 ×2 |
| nfl | kliff-kingsbury | NFL Offensive Player of the Year 2002 | AP National Offensive Player of the Year 2002 |
| nfl | kurt-warner | NFL Offensive Player of the Year 1993; Pro Football Hall of Fame 1993, 2017, 2024 ×3 | GFC Offensive Player of the Year 1993; Pro Football Hall of Fame 2017 |
| nfl | lance-alworth | AFL MVP 1960, 1963 ×2 | AFL MVP 1963 |
| nfl | larry-brown-1978 | NFL MVP 1972 | — |
| nfl | larry-csonka | Pro Football Hall of Fame 1987, 2024 ×2 | Pro Football Hall of Fame 1987 |
| nfl | larry-garron | First-team All-AFL 1961 | — |
| nfl | laurent-robinson | NFL Offensive Player of the Year 2005 | GFC Offensive Player of the Year 2005 |
| nfl | leighton-vander-esch | NFL Defensive Player of the Year 2017 | MW Defensive Player of the Year 2017 |
| nfl | leroy-kelly | Pro Football Hall of Fame 1994, 2024 ×2 | Pro Football Hall of Fame 1994 |
| nfl | leshon-johnson | NFL Offensive Player of the Year 1993 | Big West Offensive Player of the Year 1993 |
| nfl | lorenzo-jerome | NFL Defensive Rookie of the Year 2013 | NEC Defensive Rookie of the Year 2013 |
| nfl | lynn-scott | NFL Defensive Player of the Year 2000 | CSFL Defensive Player of the Year 2000 |
| nfl | marcus-mason | NFL Offensive Player of the Year 2006 | GFC Offensive Player of the Year 2006 |
| nfl | marcus-nash | NFL Offensive Player of the Year 2004 | AFL Offensive Player of the Year 2004 |
| nfl | marcus-quinn | NFL Defensive Player of the Year 1984 | USFL Defensive Player of the Year 1984 |
| nfl | mark-thompson | NFL Offensive Player of the Year 2023 | USFL Offensive Player of the Year 2023 |
| nfl | marques-tuiasosopo | Heisman Trophy 2000 | — |
| nfl | matt-longacre | NFL Defensive Player of the Year 2014 | MIAA Defensive Player of the Year 2014 |
| nfl | michael-penix-jr | NFL Comeback Player of the Year 2022 | AP Comeback Player of the Year 2022 |
| nfl | mike-brown-2012 | NFL Offensive Player of the Year 2009–2010 ×2 | Big South Offensive Player of the Year 2009–2010 ×2 |
| nfl | mike-michalske | Pro Football Hall of Fame 1964, 2024 ×2 | Pro Football Hall of Fame 1964 |
| nfl | mohamed-kamara | NFL Defensive Player of the Year 2023 | MW Defensive Player of the Year 2023 |
| nfl | moritz-boehringer | Rookie of the Year 2015 | German Football League Rookie of the Year 2015 |
| nfl | nate-davis | NFL Offensive Player of the Year 2021 | IFL Offensive Player of the Year 2021 |
| nfl | nate-jackson | NFL Offensive Player of the Year 2001 | Division III West-Region Offensive Player of the Year 2001 |
| nfl | nathan-shepherd | NFL Defensive Player of the Year 2017 | MIAA Defensive Player of the Year 2017 |
| nfl | orlando-thomas | NFL Defensive Player of the Year 1993–1994 ×2 | Big West Defensive Player of the Year 1993–1994 ×2 |
| nfl | p-j-hall | NFL Defensive Player of the Year 2016 | Southland Defensive Player of the Year 2016 |
| nfl | pat-devlin | NFL Offensive Player of the Year 2010 | ECAC All-East Offensive Player of the Year 2010 |
| nfl | pat-haden | Heisman Trophy 2021 | — |
| nfl | patrick-crayton | NFL Offensive Player of the Year 2003 | CSFL Offensive Player of the Year 2003 |
| nfl | paul-palmer | Rookie of the Year 1983 | ECAC Rookie of the Year 1983 |
| nfl | paul-robinson | Rookie of the Year 1968 | American Football League Rookie of the Year 1968 |
| nfl | paul-warfield | Pro Football Hall of Fame 1983, 2024 ×2 | Pro Football Hall of Fame 1983 |
| nfl | phillip-thomas | NFL Defensive Player of the Year 2012 | MW Defensive Player of the Year 2012 |
| nfl | pita-taumoepenu | NFL Defensive Player of the Year 2023, 2025 ×2 | UFL Defensive Player of the Year 2025; XFL Defensive Player of the Year 2023 |
| nfl | randall-cunningham | NFL Offensive Player of the Year 1983–1984, 1990 ×3 | NFL Offensive Player of the Year 1990; PCAA Offensive Player of the Year 1983–1984 ×2 |
| nfl | rashaad-penny | NFL Offensive Player of the Year 2017 | MW Offensive Player of the Year 2017 |
| nfl | rashad-jennings | NFL Offensive Player of the Year 2007–2008 ×2 | Big South Offensive Player of the Year 2007–2008 ×2 |
| nfl | ray-buivid | Heisman Trophy 1936 | — |
| nfl | ray-flaherty | Pro Football Hall of Fame 1976, 2024 ×2 | Pro Football Hall of Fame 1976 |
| nfl | ray-guy | Pro Football Hall of Fame 2014, 2024 ×2 | Pro Football Hall of Fame 2014 |
| nfl | red-grange | Pro Football Hall of Fame 1963, 2024 ×2 | Pro Football Hall of Fame 1963 |
| nfl | reggie-white | Pro Football Hall of Fame | Pro Football Hall of Fame 2006 |
| nfl | rich-glover | Lombardi Award 1972 | — |
| nfl | richard-jordan | NFL Defensive Player of the Year 1995–1996 ×2 | MIAA Defensive Player of the Year 1995–1996 ×2 |
| nfl | ricky-williams-1999 | — | Maxwell Award 1998; Doak Walker Award 1997 |
| nfl | robert-griffin-iii | — | Davey O'Brien Award 2011 |
| nfl | rod-windsor | NFL Offensive Player of the Year; Rookie of the Year | Af2 Offensive Player of the Year; Af2 Rookie of the Year |
| nfl | ryan-griffin | NFL MVP 2024 | Italian Football League MVP 2024 |
| nfl | sam-roberts | NFL Defensive Player of the Year 2021 | MIAA Defensive Player of the Year 2021 |
| nfl | santana-dotson | Rookie of the Year 1992 | Sporting News Rookie of the Year 1992 |
| nfl | shane-zylstra | NFL Offensive Player of the Year 2017 | NSIC Offensive Player of the Year 2017 |
| nfl | shaneil-jenkins | NFL Defensive Player of the Year 2015 | MEC Defensive player of the year 2015 |
| nfl | shaquil-barrett | NFL Defensive Player of the Year 2013 | MW Defensive Player of the Year 2013 |
| nfl | sherman-williams | NFL MVP 1999 | Regional Football League MVP 1999 |
| nfl | sid-luckman | Pro Football Hall of Fame 1965, 2024 ×2 | Pro Football Hall of Fame 1965 |
| nfl | spark-clark | NFL Offensive Player of the Year 1986 | OVC Offensive Player of the Year 1986 |
| nfl | steve-deberg | NFL Offensive Player of the Year 1976 | PCAA Offensive Player of the Year 1976 |
| nfl | steve-van-buren | Pro Football Hall of Fame 1965, 1993 ×2 | Pro Football Hall of Fame 1965 |
| nfl | steve-young-1985 | Pro Football Hall of Fame; Bert Bell Award 1992 | Pro Football Hall of Fame 2005; Bert Bell Award 1992, 1994 ×2 |
| nfl | stuart-schweigert | NFL Defensive Player of the Year | UFL Defensive Player of the Year |
| nfl | stylez-white | NFL Defensive Player of the Year 2007 | AFL Defensive Player of the Year 2007 |
| nfl | talanoa-hufanga | NFL Defensive Player of the Year 2020 | Pat Tillman Defensive Player of the Year 2020 |
| nfl | tank-carder | NFL Defensive Player of the Year 2010–2011 ×2 | MW Defensive Player of the Year 2010–2011 ×2 |
| nfl | tarik-cohen | NFL Offensive Player of the Year 2015 | SBN/Williams Offensive Player of the Year 2015 |
| nfl | taz-anderson | Rookie of the Year 1961 | Cardinals Rookie of the Year 1961 |
| nfl | terrell-owens | Pro Football Hall of Fame 1993, 2018, 2024 ×3 | Pro Football Hall of Fame 2018 |
| nfl | timmy-newsome | NFL Offensive Player of the Year 1977–1979 ×3 | CIAA Offensive Player of the Year 1977–1979 ×3 |
| nfl | titus-leo | NFL Defensive Player of the Year 2020–2021 ×2 | NEC Defensive Player of the Year 2020–2021 ×2 |
| nfl | toby-gerhart | Heisman Trophy 2021 | — |
| nfl | tony-boselli | Pro Football Hall of Fame 2022, 2024 ×2 | Pro Football Hall of Fame 2022 |
| nfl | trenton-cannon | NFL Offensive Player of the Year 2017 | CIAA Offensive Player of the Year 2017 |
| nfl | trey-lance | NFL Offensive Player of the Year 2019 | MVFC Offensive Player of the Year 2019 |
| nfl | troy-smith-2007 | — | Davey O'Brien Award 2006 |
| nfl | viliami-fehoko-jr | NFL Defensive Player of the Year 2022 | MW Defensive Player of the Year 2022 |
| nfl | vince-young | Heisman Trophy 2021 | — |
| nfl | wally-yonamine | NFL MVP 1957 | Central League MVP 1957 |
| nfl | walter-johnson-1987 | NFL Defensive Player of the Year 1986 | SLC Co-Defensive Player of the year 1986 |
| nfl | warren-moon | Pro Football Hall of Fame 1993, 2006 ×2 | Pro Football Hall of Fame 2006 |
| nfl | willie-tullis | NFL Offensive Player of the Year 1980 | Gulf South Offensive Player of the Year 1980 |
| nfl | zach-thomas-1996 | Pro Football Hall of Fame | Pro Football Hall of Fame 2023 |
| nfl | zach-vigil | NFL Defensive Player of the Year 2014 | MW Defensive Player of the Year 2014 |
| mlb | bobby-avila | — | Sporting News Player of the Year 1954 |
| mlb | bobby-ayala | Sporting News Player of the Year 1954 | — |
| mlb | chris-carpenter | — | Comeback Player of the Year 2009 |
| mlb | chris-carpenter-2011 | Comeback Player of the Year 2009 | — |
| mlb | pedro-martinez | — | Players Choice Outstanding Pitcher 1997–2000 ×4; Players Choice Player of the Year 1999 |
| mlb | pedro-martinez-1993 | Players Choice Outstanding Pitcher 1997–2000 ×4; Players Choice Player of the Year 1999 | — |
224 NFL rooms and 6 MLB rooms changed. 171 NFL room shards also had a story removed or changed along with the award, for
example "named the NFL's Offensive Player of the Year". No basketball, hockey or Olympics room changed.

## How the data was rebuilt

Plain rebuilds from today's `data-raw` are **not reproducible**, so the wings were not replaced wholesale.
- **NFL:** a fresh build gives 33,200 rooms against the committed 33,192. Nine committed ids disappear or are renamed (a-j-haulcy, corey-mayfield-2023, d-j-wonnum, foley-fatukasi, kenny-dyson, mike-jackson, ontaria-wilson, riley-wilson, ron-stone-2024) and 17 new ones appear. About 1,000 other fields drift (teams, college, src …). Committing that would break stable ids.
- **Baseball:** a fresh build loses 5,813 map pins, because `geonamescache` and `us_cities.csv` are missing on this Mac.
- **Basketball:** small drift in four rooms.

What I did instead:
1. Built every affected wing twice from the same `data-raw`: once with the old code (B0) and once with the fixed code (B1).
2. Copied only the B0→B1 differences into the committed files: award rows, plus room stories that changed because of them.
   - Where a committed row had already drifted from B0, the same change was applied as a delta: remove what B1 dropped, add what it gained if not already there.
   - That applied to 4 rooms (cole-kelley, damon-sheehy-guiseppi, derrick-johnson, vince-young) and to 4 rooms' stories.
3. The award tables were only appended to, so every existing index is unchanged.
4. Checked that the JSON is written exactly as the builds write it.

Then `tools/exclude_russia.py` (0 removed in every wing) and `tools/check_puzzles.py` (passes) were run. `tools/check_awards.py` was run before and after.

The rebuild drift is a separate problem worth fixing before the next full rebuild: id churn in NFL and missing geography inputs for MLB.

## Files changed

- `tools/award_lists.py`:
  - table-only rows;
  - `lines_and_rows` for the pre-1960 prose team pages;
  - sortname links followed;
  - pro-award namesake rule;
  - `LINK_FIX`.
- `tools/wiki_awards.py`:
  - the anchored Heisman rule;
  - the `NFL_VOTERS` check;
  - `raw` label kept.
- `tools/build_nfl.py`:
  - pre-career NFL-named award keeps its own label;
  - Wikidata award merged into an existing row.
- `tools/build_mlb.py`: `LAHMAN_AWARD_ID_FIX`.
- `tools/build_hoops.py`: level tag on the award table.
- New:
  - `tools/award_level.py`;
  - `tools/check_awards.py`.
- Data:
  - `data/nfl.json`;
  - `data/mlb.json`;
  - `data/hoops.json` (the tags);
  - 127 NFL room shards.

## Appendix 1: coach and executive titles on player rooms (left alone)

- aaron-moorehead (played to 2007): Super Bowl Champion 2024
- andy-heck (played to 2000): Super Bowl Champion 2019, Super Bowl Champion 2022, Super Bowl Champion 2023
- antwaan-randle-el (played to 2010): Super Bowl Champion 2020
- bill-austin (played to 1957): NFL Championship 1961, NFL Championship 1962
- bill-cowher (played to 1984): Super Bowl Champion 2005
- bill-kollar (played to 1981): Super Bowl Champion 2015
- bill-mcpeak (played to 1957): Super Bowl Champion 1973
- bill-walsh (played to 1954): Super Bowl Champion 1969, AFL Championship 1962, AFL Championship 1966
- bob-mischak (played to 1965): Super Bowl Champion 1976, Super Bowl Champion 1980, Super Bowl Champion 1983
- bob-shaw (played to 1950): NFL Championship 1958
- bob-zeman (played to 1966): Super Bowl Champion 1976, Super Bowl Champion 1989
- bobby-boyd (played to 1968): Super Bowl Champion 1970
- bobby-mitchell (played to 1968): Super Bowl Champion 1982, Super Bowl Champion 1987, Super Bowl Champion 1991
- brent-celek (played to 2017): Super Bowl Champion 2024
- brian-dawkins (played to 2011): Super Bowl Champion 2017
- bridget-pettis (played to 2006): WNBA Champion 2009
- bucko-kilroy (played to 1955): NFL Championship 1960, Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004
- bud-grant (played to 1952): NFL Championship 1969
- buddy-parker (played to 1943): NFL Championship 1952, NFL Championship 1953
- carl-hairston (played to 1990): Super Bowl Champion 1999
- carl-taseff (played to 1962): Super Bowl Champion 1972, Super Bowl Champion 1973
- chad-morton (played to 2006): Super Bowl Champion 2010
- charley-taylor (played to 1977): Super Bowl Champion 1982, Super Bowl Champion 1987, Super Bowl Champion 1991
- charlie-sumner (played to 1962): Super Bowl Champion 1980, Super Bowl Champion 1983
- chris-boniol (played to 1999): Super Bowl Champion 2020
- chris-hewitt (played to 1999): Super Bowl Champion 2012
- chuck-noll (played to 1959): NFL Championship 1968, Super Bowl Champion 1974, Super Bowl Champion 1975, Super Bowl Champion 1978, Super Bowl Champion 1979, AFL Championship 1963
- cody-grimm (played to 2012): Super Bowl Champion 2020
- connor-barwin (played to 2018): Super Bowl Champion 2024
- courtney-paris (played to 2020): WNBA Commissioner's Cup Champion 2026
- crystal-robinson (played to 2007): WNBA Champion 2018
- curly-lambeau (played to 1929): NFL Championship 1931, NFL Championship 1936, NFL Championship 1939, NFL Championship 1944
- dan-henning (played to 1966): Super Bowl Champion 1982, Super Bowl Champion 1987
- dan-morgan-2001 (played to 2007): Super Bowl Champion 2013
- dan-reeves (played to 1972): Super Bowl Champion 1977
- danny-fulton (played to 1982): Super Bowl Champion 1984
- darren-perry (played to 2000): Super Bowl Champion 2005, Super Bowl Champion 2010
- darren-sproles (played to 2020): Super Bowl Champion 2024
- david-merritt (played to 1995): Super Bowl Champion 2007, Super Bowl Champion 2011, Super Bowl Champion 2019, Super Bowl Champion 2022, Super Bowl Champion 2023
- dick-haley (played to 1964): Super Bowl Champion 1974, Super Bowl Champion 1975, Super Bowl Champion 1978, Super Bowl Champion 1979
- dick-hoak (played to 1970): Super Bowl Champion 1974, Super Bowl Champion 1975, Super Bowl Champion 1978, Super Bowl Champion 1979, Super Bowl Champion 2005
- dick-lebeau (played to 1972): Super Bowl Champion 2005, Super Bowl Champion 2008
- dick-stanfel (played to 1958): Super Bowl Champion 1985
- dick-szymanski (played to 1968): Super Bowl Champion 1970
- don-breaux (played to 1965): Super Bowl Champion 1982, Super Bowl Champion 1987, Super Bowl Champion 1991
- don-colo (played to 1958): NFL Championship 1964
- don-klosterman (played to 1952): Super Bowl Champion 1970
- don-mccafferty (played to 1946): Super Bowl Champion 1970, NFL Championship 1959, NFL Championship 1968
- don-shinnick (played to 1969): Super Bowl Champion 1976
- don-shula (played to 1957): Super Bowl Champion 1972, Super Bowl Champion 1973, NFL Championship 1968
- doug-nussmeier (played to 1998): Super Bowl Champion 2024
- doug-pederson (played to 2004): Super Bowl Champion 2017
- dub-jones (played to 1955): NFL Championship 1964
- duce-staley (played to 2006): Super Bowl Champion 2017
- dwaine-board (played to 1988): Super Bowl Champion 1994
- dwayne-joseph (played to 1996): Super Bowl Champion 2017
- earl-leggett (played to 1968): Super Bowl Champion 1980, Super Bowl Champion 1983
- earnest-byner (played to 1997): Super Bowl Champion 2000
- ed-hughes (played to 1958): Super Bowl Champion 1985
- edgar-bennett (played to 1999): Super Bowl Champion 2010
- emmitt-thomas (played to 1978): Super Bowl Champion 1987, Super Bowl Champion 1991
- eric-bieniemy (played to 1999): Super Bowl Champion 2019, Super Bowl Champion 2022
- eric-henderson (played to 2008): Super Bowl Champion 2021
- eric-yarber (played to 1987): Super Bowl Champion 2021
- ermal-allen (played to 1947): Super Bowl Champion 1971, Super Bowl Champion 1977
- ernie-stautner (played to 1963): Super Bowl Champion 1971, Super Bowl Champion 1977
- eugene-chung (played to 1997): Super Bowl Champion 2017
- frank-bush (played to 1986): Super Bowl Champion 1997, Super Bowl Champion 1998
- frank-reich (played to 1998): Super Bowl Champion 2006, Super Bowl Champion 2017
- fred-pagac (played to 1976): Super Bowl Champion 2015
- frisman-jackson (played to 2005): Super Bowl Champion 2025
- gary-kubiak (played to 1991): Super Bowl Champion 1994, Super Bowl Champion 1997, Super Bowl Champion 1998, Super Bowl Champion 2015
- gene-huey (played to 1969): Super Bowl Champion 2006
- george-halas (played to 1929): NFL Championship 1932, NFL Championship 1933, NFL Championship 1940, NFL Championship 1941, NFL Championship 1943, NFL Championship 1946, NFL Championship 1963
- george-wilson (played to 1946): NFL Championship 1952, NFL Championship 1953, NFL Championship 1957
- greg-lewis-2003 (played to 2010): Super Bowl Champion 2019, Super Bowl Champion 2022
- harold-carmichael (played to 1984): Super Bowl Champion 2017
- harry-sydney (played to 1992): Super Bowl Champion 1996
- howard-mudd (played to 1970): Super Bowl Champion 2006
- hugh-taylor (played to 1954): AFL Championship 1963
- jack-del-rio (played to 1995): Super Bowl Champion 2000
- jacques-mcclendon (played to 2016): Super Bowl Champion 2021
- james-campen (played to 1993): Super Bowl Champion 2010
- james-harris (played to 1981): Super Bowl Champion 2000
- jeff-davidson (played to 1994): Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004
- jeff-winans (played to 1978): Super Bowl Champion 1980
- jerry-fontenot (played to 2004): Super Bowl Champion 2010
- jerry-rhome (played to 1971): Super Bowl Champion 1987
- jerry-tubbs (played to 1966): Super Bowl Champion 1971, Super Bowl Champion 1977
- jerry-williams (played to 1954): NFL Championship 1960
- jim-dooley (played to 1961): Super Bowl Champion 1985, NFL Championship 1963
- jimmy-conzelman (played to 1929): NFL Championship 1947
- jimmy-robinson (played to 1980): Super Bowl Champion 2010
- joe-spencer (played to 1951): AFL Championship 1961, Super Bowl Champion 1968
- john-elway (played to 1998): Super Bowl Champion 2015
- john-hufnagel (played to 1975): Super Bowl Champion 2003
- john-sandusky (played to 1956): NFL Championship 1959, NFL Championship 1968, Super Bowl Champion 1970
- john-starks (played to 2002): NBA Champion 2026, NBA Cup champion 2025
- john-teerlinck (played to 1975): Super Bowl Champion 1997, Super Bowl Champion 1998, Super Bowl Champion 2006
- john-wooten (played to 1968): Super Bowl Champion 1977, Super Bowl Champion 2000
- johnny-holland (played to 1993): Super Bowl Champion 1996
- johnny-roland (played to 1973): Super Bowl Champion 1985
- jordon-dizon (played to 2009): Super Bowl Champion 2015, Super Bowl Champion 2024
- josh-bynes (played to 2022): Super Bowl Champion 2025
- justin-peelle (played to 2011): Super Bowl Champion 2017
- keith-butler (played to 1987): Super Bowl Champion 2005, Super Bowl Champion 2008
- keith-tandy (played to 2018): Super Bowl Champion 2020
- kellen-moore (played to 2017): Super Bowl Champion 2024
- ken-anderson (played to 1986): Super Bowl Champion 2008
- ken-norton (played to 2000): Super Bowl Champion 2013
- ken-whisenhunt (played to 1992): Super Bowl Champion 2005
- kendyll-pope (played to 2004): Super Bowl Champion 2006
- kevin-greene (played to 1999): Super Bowl Champion 2010
- kevin-o-connell (played to 2011): Super Bowl Champion 2021
- kevin-ross (played to 1997): Super Bowl Champion 2020
- kris-richard (played to 2005): Super Bowl Champion 2013
- kristen-mann (played to 2010): WNBA Commissioner's Cup Champion 2026
- lance-schulters (played to 2007): Super Bowl Champion 2021
- larry-brooks (played to 1982): Super Bowl Champion 1996
- larry-foote (played to 2014): Super Bowl Champion 2020
- larry-izzo (played to 2009): Super Bowl Champion 2011
- lavern-torgeson (played to 1957): Super Bowl Champion 1982, Super Bowl Champion 1987, Super Bowl Champion 1991
- leslie-frazier (played to 1985): Super Bowl Champion 2006, Super Bowl Champion 2025
- lionel-taylor (played to 1968): Super Bowl Champion 1974, Super Bowl Champion 1975
- lionel-vital (played to 1987): Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004
- lonnie-young (played to 1996): Super Bowl Champion 2012
- lonyae-miller (played to 2010): Super Bowl Champion 2012
- lou-rymkus (played to 1951): AFL Championship 1960, AFL Championship 1961, Super Bowl Champion 1970
- lou-saban (played to 1949): AFL Championship 1964, AFL Championship 1965
- mac-speedie (played to 1952): AFL Championship 1960
- marcus-dixon (played to 2012): Super Bowl Champion 2021
- mark-murphy (played to 1984): Super Bowl Champion 2010
- markus-paul (played to 1993): Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004, Super Bowl Champion 2007, Super Bowl Champion 2011
- marquand-manuel (played to 2009): Super Bowl Champion 2013
- martin-nance (played to 2006): Super Bowl Champion 2008
- marvin-allen (played to 1991): Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004
- matt-cavanaugh (played to 1991): Super Bowl Champion 2000
- matt-russell (played to 1999): Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004, Super Bowl Champion 2015, Super Bowl Champion 2024
- michael-young (played to 2003): Super Bowl Champion 2021
- mike-caldwell (played to 2003): Super Bowl Champion 2020
- mike-ditka (played to 1972): Super Bowl Champion 1977, Super Bowl Champion 1985
- mike-kafka (played to 2014): Super Bowl Champion 2019
- mike-scarry (played to 1947): Super Bowl Champion 1972, Super Bowl Champion 1973
- monte-clark (played to 1969): Super Bowl Champion 1972, Super Bowl Champion 1973
- neiko-thorpe (played to 2020): Super Bowl Champion 2025
- nick-kasa (played to 2013): Super Bowl Champion 2015
- nolan-cromwell (played to 1987): Super Bowl Champion 1996
- ollie-spencer (played to 1963): Super Bowl Champion 1976
- pat-hodgson (played to 1966): Super Bowl Champion 1986
- patrick-ewing (played to 2002): NBA Champion 2026, NBA Cup champion 2025
- pepper-johnson (played to 1998): Super Bowl Champion 2001, Super Bowl Champion 2003, Super Bowl Champion 2004
- percy-howard (played to 1975): Super Bowl Champion 1977
- pete-brewster (played to 1960): Super Bowl Champion 1969
- pete-metzelaars (played to 1997): Super Bowl Champion 2006
- phillip-daniels (played to 2010): Super Bowl Champion 2017
- ray-farmer (played to 1998): Super Bowl Champion 2021
- ray-flaherty (played to 1935): NFL Championship 1937, NFL Championship 1942
- ray-horton (played to 1992): Super Bowl Champion 2005, Super Bowl Champion 2008
- ray-renfro (played to 1963): Super Bowl Champion 1971
- raymond-ventrone (played to 2014): Super Bowl Champion 2016
- red-hickey (played to 1948): Super Bowl Champion 1971, Super Bowl Champion 1977
- reggie-mckenzie-1985 (played to 1992): Super Bowl Champion 1996, Super Bowl Champion 2010
- reggie-stephens-2010 (played to 2010): Super Bowl Champion 2012
- richie-petitbon (played to 1972): Super Bowl Champion 1982, Super Bowl Champion 1987, Super Bowl Champion 1991
- rick-dennison (played to 1990): Super Bowl Champion 1997, Super Bowl Champion 1998, Super Bowl Champion 2015, Super Bowl Champion 2025
- ricky-porter (played to 1987): Super Bowl Champion 1997, Super Bowl Champion 1998
- ricky-thomas (played to 1987): Super Bowl Champion 2006
- rod-wilson (played to 2010): Super Bowl Champion 2019, Super Bowl Champion 2022, Super Bowl Champion 2023
- russ-grimm (played to 1991): Super Bowl Champion 2005
- russ-thomas (played to 1949): NFL Championship 1952, NFL Championship 1953
- sam-madison (played to 2008): Super Bowl Champion 2019
- sammy-morris (played to 2011): Super Bowl Champion 2016
- sean-payton (played to 1987): Super Bowl Champion 2009
- shelton-quarles (played to 2006): Super Bowl Champion 2020
- sherman-lewis (played to 1967): Super Bowl Champion 1984, Super Bowl Champion 1988, Super Bowl Champion 1989, Super Bowl Champion 1996
- sherman-smith (played to 1983): Super Bowl Champion 2013
- sid-luckman (played to 1950): NFL Championship 1963
- steve-owen (played to 1933): NFL Championship 1938
- ted-thompson (played to 1984): Super Bowl Champion 1996, Super Bowl Champion 2010
- terry-robiskie (played to 1981): Super Bowl Champion 1983
- thomas-brown-2009 (played to 2009): Super Bowl Champion 2021
- tim-hauck (played to 2002): Super Bowl Champion 2017
- tim-terry (played to 2002): Super Bowl Champion 2010, Super Bowl Champion 2019, Super Bowl Champion 2022, Super Bowl Champion 2023
- todd-bowles (played to 1993): Super Bowl Champion 1996, Super Bowl Champion 2020
- todd-howard (played to 1988): Super Bowl Champion 1999
- todd-mcnair (played to 1996): Super Bowl Champion 2020
- todd-pinkston (played to 2004): Super Bowl Champion 2023
- todd-washington (played to 2005): Super Bowl Champion 2012
- tom-bettis (played to 1963): Super Bowl Champion 1969
- tom-clements (played to 1980): Super Bowl Champion 2010
- tom-dahms (played to 1957): Super Bowl Champion 1976
- tom-fears (played to 1956): NFL Championship 1962, NFL Championship 1965
- tom-flores (played to 1969): Super Bowl Champion 1976, Super Bowl Champion 1980, Super Bowl Champion 1983
- tom-holmoe (played to 1989): Super Bowl Champion 1994
- tom-keane (played to 1955): Super Bowl Champion 1972, Super Bowl Champion 1973
- tom-landry (played to 1955): Super Bowl Champion 1971, Super Bowl Champion 1977
- tommy-hart (played to 1980): Super Bowl Champion 1984, Super Bowl Champion 1988, Super Bowl Champion 1989
- tony-dungy (played to 1979): Super Bowl Champion 2006
- vince-newsome (played to 1992): Super Bowl Champion 2012
- walt-yowarsky (played to 1958): Super Bowl Champion 1992, Super Bowl Champion 1993, Super Bowl Champion 1995
- wilbert-montgomery (played to 1985): Super Bowl Champion 1999, Super Bowl Champion 2012
- willie-brown (played to 1978): Super Bowl Champion 1980, Super Bowl Champion 1983
- willie-davis-1991 (played to 1998): Super Bowl Champion 2019, Super Bowl Champion 2022, Super Bowl Champion 2023
- winston-moss (played to 1997): Super Bowl Champion 2010
- zac-robinson (played to 2010): Super Bowl Champion 2021

## Appendix 2: check_awards.py, single-winner awards with too many winners

- nfl AFL MVP 1963: 2 winners (lance-alworth, tobin-rote)
- nfl Jim Thorpe Award 1987: 2 winners (bennie-blades, rickey-dixon)
- nfl Jim Thorpe Award 1996: 2 winners (chris-canty, lawrence-wright)
- nfl NFL Comeback Player of the Year 1963: 2 winners (ed-brown, jim-martin)
- nfl NFL Comeback Player of the Year 1986: 2 winners (joe-montana, tommy-kramer)
- nfl NFL Comeback Player of the Year 2005: 2 winners (steve-smith-2001, tedy-bruschi)
- nfl NFL Defensive Player of the Year 1975: 2 winners (curley-culp, mel-blount)
- nfl NFL Defensive Player of the Year 1976: 2 winners (jack-lambert, jerry-sherk)
- nfl NFL Defensive Player of the Year 1980: 2 winners (lester-hayes, nolan-cromwell)
- nfl NFL Defensive Player of the Year 1981: 3 winners (fred-dean, joe-klecko, lawrence-taylor)
- nfl NFL Defensive Player of the Year 1982: 2 winners (lawrence-taylor, mark-gastineau)
- nfl NFL Defensive Player of the Year 1985: 3 winners (andre-tippett, howie-long, mike-singletary)
- nfl NFL Defensive Player of the Year 1991: 2 winners (pat-swilling, reggie-white)
- nfl NFL Defensive Player of the Year 1995: 2 winners (bryce-paup, reggie-white)
- nfl NFL Defensive Player of the Year 1996: 2 winners (bruce-smith-1985, kevin-greene)
- nfl NFL Defensive Rookie of the Year 1986: 2 winners (john-offerdahl, leslie-o-neal)
- nfl NFL Defensive Rookie of the Year 2004: 2 winners (dunta-robinson, jonathan-vilma)
- nfl NFL Defensive Rookie of the Year 2008: 2 winners (curtis-lofton, jerod-mayo)
- nfl NFL Defensive Rookie of the Year 2013: 2 winners (kiko-alonso, sheldon-richardson)
- nfl NFL MVP 1954: 2 winners (joe-perry, lou-groza)
- nfl NFL MVP 1955: 3 winners (gene-brito, harlon-hill, otto-graham)
- nfl NFL MVP 1959: 2 winners (charlie-conerly, johnny-unitas)
- nfl NFL MVP 1964: 2 winners (johnny-unitas, lenny-moore)
- nfl NFL MVP 1987: 2 winners (jerry-rice, john-elway)
- nfl NFL MVP 1990: 2 winners (joe-montana, randall-cunningham)
- nfl NFL MVP 1998: 2 winners (chris-howard, terrell-davis)
- nfl NFL MVP 2003: 3 winners (jamal-lewis, peyton-manning, steve-mcnair)
- nfl NFL Offensive Player of the Year 1972: 2 winners (larry-brown, o-j-simpson)
- nfl NFL Offensive Player of the Year 1974: 2 winners (jim-hart, ken-stabler)
- nfl NFL Offensive Player of the Year 1975: 2 winners (fran-tarkenton, o-j-simpson)
- nfl NFL Offensive Player of the Year 1976: 2 winners (bert-jones, chuck-foreman)
- nfl NFL Offensive Player of the Year 1977: 2 winners (craig-morton, walter-payton)
- nfl NFL Offensive Player of the Year 1983: 2 winners (eric-dickerson, joe-theismann)
- nfl NFL Offensive Player of the Year 1984: 2 winners (dan-marino, eric-dickerson)
- nfl NFL Offensive Player of the Year 1990: 2 winners (randall-cunningham, warren-moon)
- nfl NFL Offensive Player of the Year 1994: 2 winners (barry-sanders, steve-young-1985)
- nfl NFL Offensive Rookie of the Year 1982: 2 winners (jim-mcmahon, marcus-allen)
- nfl Rimington Trophy 2004: 2 winners (ben-wilkerson, david-baas)
- nfl Rimington Trophy 2007: 2 winners (alex-kroll, johnathan-luigs)
- nfl Rimington Trophy 2008: 2 winners (a-q-shipley, bill-curry)
- nfl Rimington Trophy 2009: 2 winners (jim-ritcher, maurkice-pouncey)
- nfl Rimington Trophy 2011: 2 winners (david-molk, mick-tingelhoff)
- nfl Rimington Trophy 2012: 2 winners (barrett-jones, jay-hilgenberg)
- nfl Rimington Trophy 2013: 2 winners (bryan-stork, dermontti-dawson)
- nfl Rimington Trophy 2015: 2 winners (jeff-saturday, ryan-kelly)
- nfl Rimington Trophy 2016: 2 winners (carl-mauck, pat-elflein)
- nfl Rimington Trophy 2021: 2 winners (aaron-graham, tyler-linderbaum)
- nfl Rimington Trophy 2023: 2 winners (jackson-powers-johnson, kevin-mawae)
- nfl Rimington Trophy 2024: 2 winners (seth-mclaughlin, shaun-o-hara)
- nfl Rimington Trophy 2025: 2 winners (kevin-glover, logan-jones)
- nfl Super Bowl MVP 1971: 2 winners (chuck-howley, roger-staubach)
- nfl Walter Payton Man of the Year 1971: 2 winners (john-hadl, ray-may)
- nfl Walter Payton Man of the Year 1975: 2 winners (jim-hart, ken-anderson)
- nfl Walter Payton Man of the Year 1985: 2 winners (dwight-stephenson, reggie-williams)
- nfl Walter Payton Man of the Year 1986: 2 winners (george-martin, reggie-williams)
- nfl Walter Payton Man of the Year 1988: 2 winners (deron-cherry, steve-largent)
- nfl Walter Payton Man of the Year 1993: 4 winners (derrick-thomas-1989, mark-kelso, nick-lowery, phil-simms)
- nfl Walter Payton Man of the Year 1995: 2 winners (boomer-esiason, derrick-thomas-1989)
- nfl Walter Payton Man of the Year 1996: 2 winners (bill-brooks, darrell-green)
- nfl Walter Payton Man of the Year 1997: 2 winners (hardy-nickerson, troy-aikman)
- nfl Walter Payton Man of the Year 1999: 2 winners (cris-carter, doug-pelfrey)
- nfl Walter Payton Man of the Year 2000: 3 winners (derrick-brooks, jim-flanigan-1994, michael-mccrary)
- nfl Walter Payton Man of the Year 2006: 2 winners (drew-brees, ladainian-tomlinson)
- nfl Walter Payton Man of the Year 2009: 2 winners (brian-waters, nnamdi-asomugha)
- nfl Walter Payton Man of the Year 2010: 2 winners (madieu-williams, tony-richardson)
- nfl Walter Payton Man of the Year 2012: 3 winners (bryan-scott, charlie-batch, jason-witten)
- nfl Walter Payton Man of the Year 2015: 2 winners (anquan-boldin, chad-greenway)
- nfl Walter Payton Man of the Year 2016: 2 winners (eli-manning, larry-fitzgerald)
- mlb Babe Ruth Award 2001: 2 winners (curt-schilling, randy-johnson-1988)
- mlb Babe Ruth Award 2017: 2 winners (jose-altuve, justin-verlander)
- mlb Babe Ruth Award 2019: 2 winners (juan-soto, stephen-strasburg)
- mlb Roberto Clemente Award 2014: 2 winners (jimmy-rollins, paul-konerko)
- nhl Calder Trophy (Rookie of the Year) 1999: 2 winners (chris-drury, scott-gomez)
- nhl Hart Trophy (NHL MVP) 1999: 2 winners (chris-pronger, jaromir-jagr)
- nhl Hobey Baker Award 1982: 2 winners (george-mcphee, ron-scott)
- nhl Hobey Baker Award 1983: 2 winners (mark-fusco, randy-velischek)
- nhl Hobey Baker Award 1984: 2 winners (cleon-daskalakis, tom-kurvers)
- nhl Hobey Baker Award 1986: 2 winners (dan-dorion, mike-donnelly)
- nhl Hobey Baker Award 1990: 2 winners (greg-brown-1990, kip-miller)
- nhl Hobey Baker Award 1991: 2 winners (brad-werenka, david-emma)
- nhl Hobey Baker Award 1993: 2 winners (greg-johnson-1994, paul-kariya)
- nhl Hobey Baker Award 1994: 2 winners (chris-marinucci, craig-conroy)
- nhl Hobey Baker Award 1996: 2 winners (brian-bonin, jay-pandolfo)
- nhl Hobey Baker Award 1997: 2 winners (brendan-morrison, chris-drury)
- nhl Hobey Baker Award 1999: 3 winners (jason-krog, mike-mottau, mike-york-1999)
- nhl Hobey Baker Award 2001: 2 winners (brian-gionta, ryan-miller-2002)
- nhl Hobey Baker Award 2002: 3 winners (darren-haydar, jordan-leopold, mark-hartigan)
- nhl Hobey Baker Award 2003: 3 winners (chris-kunitz, david-leneveu, peter-sejna)
- nhl Hobey Baker Award 2004: 3 winners (junior-lessard, yann-danis, zach-parise)
- nhl Hobey Baker Award 2006: 2 winners (brian-elliott, matt-carle)
- nhl Hobey Baker Award 2008: 3 winners (kevin-porter-2008, nathan-gerbe, ryan-jones-2008)
- nhl Hobey Baker Award 2009: 3 winners (brad-thiessen, colin-wilson, matt-gilroy)
- nhl Hobey Baker Award 2010: 3 winners (blake-geoffrion, bobby-butler-2010, gustav-nyquist)
- nhl Hobey Baker Award 2011: 3 winners (andy-miele, cam-atkinson, matt-frattin)
- nhl Hobey Baker Award 2013: 2 winners (drew-leblanc, johnny-gaudreau)
- nhl Hobey Baker Award 2014: 2 winners (johnny-gaudreau, nic-dowd)
- nhl Hobey Baker Award 2015: 3 winners (jack-eichel, jimmy-vesey, zane-mcintyre)
- nhl Hobey Baker Award 2016: 3 winners (jimmy-vesey, kyle-connor, thatcher-demko)
- nhl Hobey Baker Award 2017: 3 winners (mike-vecchione, will-butcher, zach-aston-reese)
- nhl Hobey Baker Award 2018: 3 winners (adam-gaudette, henrik-borgstrom, ryan-donato)
- nhl Hobey Baker Award 2019: 3 winners (adam-fox, cale-makar, jimmy-schuldt)
- nhl Hobey Baker Award 2020: 2 winners (jeremy-swayman, scott-perunovich)
- nhl Hobey Baker Award 2021: 2 winners (cole-caufield, shane-pinto)
- nhl Hobey Baker Award 2022: 2 winners (ben-meyers, bobby-brink)
- nhl Hobey Baker Award 2023: 3 winners (adam-fantilli, logan-cooley, matthew-knies)
- nhl Hobey Baker Award 2024: 3 winners (cutter-gauthier, jackson-blake, macklin-celebrini)
- nhl Hobey Baker Award 2025: 2 winners (ryan-leonard, zeev-buium)
- nhl King Clancy Trophy 2016: 2 winners (daniel-sedin, henrik-sedin)
- nhl King Clancy Trophy 2018: 2 winners (daniel-sedin, henrik-sedin)
- nhl King Clancy Trophy 2021: 2 winners (pekka-rinne, shea-weber)
- nhl King Clancy Trophy 2026: 2 winners (marcus-foligno, nick-foligno)
- nhl Lady Byng Trophy 1999: 2 winners (pavol-demitra, wayne-gretzky)
- nhl Masterton Trophy 1987: 2 winners (doug-jarvis, garry-unger)
- nhl Masterton Trophy 2025: 2 winners (johnny-gaudreau, sean-monahan)
- nhl Norris Trophy 1999: 2 winners (al-macinnis, chris-pronger)
- nhl Vezina Trophy 1965: 2 winners (johnny-bower, terry-sawchuk)
- nhl Vezina Trophy 1966: 2 winners (charlie-hodge, gump-worsley)
- nhl Vezina Trophy 1967: 2 winners (denis-dejordy, glenn-hall)
- nhl Vezina Trophy 1968: 2 winners (gump-worsley, rogatien-vachon)
- nhl Vezina Trophy 1971: 2 winners (eddie-giacomin, gilles-villemure)
- nhl Vezina Trophy 1972: 2 winners (gary-smith-1965, tony-esposito)
- nhl Vezina Trophy 1974: 2 winners (bernie-parent, tony-esposito)
- nhl Vezina Trophy 1977: 2 winners (ken-dryden, michel-larocque)
- nhl Vezina Trophy 1978: 2 winners (ken-dryden, michel-larocque)
- nhl Vezina Trophy 1979: 2 winners (ken-dryden, michel-larocque)
- nhl Vezina Trophy 1980: 2 winners (bob-sauve, don-edwards)

## Appendix 3: check_awards.py, pro awards before the first pro season

- nfl anthony-levine: Super Bowl Champion 2010 (era from 2012)
- nfl bill-moore: Pro Bowl 1938 (era from 1939)
- nfl brent-sexton: Super Bowl Champion 1975 (era from 1977)
- nfl cameron-jefferson: Super Bowl Champion 2015 (era from 2017)
- nfl chuck-bradley: Super Bowl Champion 1973 (era from 1975)
- nfl dax-swanson: Super Bowl Champion 2014 (era from 2016)
- nfl dillon-day: Super Bowl Champion 2015 (era from 2017)
- nfl garrett-gilbert: Super Bowl Champion 2014 (era from 2016)
- nfl george-tully: Second-team All-Pro 1926 (era from 1927)
- nfl gordon-gore: Pro Bowl 1938 (era from 1939)
- nfl jared-smith: Super Bowl Champion 2013 (era from 2016)
- nfl jay-ross: Super Bowl Champion 2010 (era from 2012)
- nfl jesse-williams: Super Bowl Champion 2013 (era from 2016)
- nfl kliff-kingsbury: Super Bowl Champion 2003 (era from 2005)
- nfl pike-johnson: First-team All-Pro 1917 (era from 1920)
- nfl tommy-streeter: Super Bowl Champion 2012 (era from 2014)
- nfl tyler-gaffney: Super Bowl Champion 2014 (era from 2016)
- mlb auburn-nelson: Negro Leagues All-Star 1937 (era from 1938)
- mlb blanch-moody: Negro Leagues All-Star 1939 (era from 1940)
- mlb tommy-sampson: Negro Leagues All-Star 1937 (era from 1940)
