# Stable builds (branch stable-build, off fix-awards)

Dec 21, 2026. This branch changes only code and two new tables, `data/model/person.json` and `data/model/inputs.json`. No rebuilt wing data is committed. The full rebuilds ran as a dry run in `~/code/tc-rebuild` with the network blocked. Nothing touched main, the model repo, launchd, CBBD, the Odds API, or any downloads. check_puzzles passes, and exclude_russia changes nothing.

## 1. The two unordered loops: builds are now repeatable

- `build_mlb.py` `franchise_of` now walks a player's team-seasons in season order. Before, it walked a set, so a name two franchises used (Cincinnati Reds, Washington Senators, Indianapolis ABCs …) could go to either.
- `build_nhl.py` adds Olympic medals in (year, color) order instead of set order.

**Result:** I ran the full build of all five wings twice, without setting PYTHONHASHSEED (so each run used a different random hash seed). The two outputs were **byte-identical**: 0 files differ under `data/`, including every room shard and `person.json`. That held on three separate pairs of runs, the last on the final code. Before this fix, the same test changed 4–8 baseball rooms and 30–69 hockey rows.

## 2. "NA" is missing
nflverse writes a missing value as the text `NA`. `nfl_rosters.read_csv` now turns NA into empty for every roster and players.csv field, and `build_nfl` reads players.csv through it.

In the dry run, 32 rooms that would have shown college "NA" get their real college from the Wikipedia fallback (a-j-cruz: Brown, ajou-ajou: Clemson, akil-blount: Florida A&M). None shows "NA".

## 3. Impossible roster rows
`nfl_rosters.py` drops a row in either of these cases, and prints each one it drops (`rejected roster row: …`):
- the row is more than 25 seasons after the person's first season, **and** more than 5 seasons after his last row still kept;
- the row is for a season after his recorded death (death year from the Wikipedia infobox, 5,655 players).

The 5-season gap condition is my addition. Without it, George Blanda's real 1975 season (26 seasons after 1949) would have been dropped.

One more change: unidentified rows (no gsis id, no birth date) that belong to no nearby player now attach to the only player of that name, provided he started more than 25 seasons earlier. That is how the 2025 Bob Stein, Dick Capp and Ernie Koy rows get recognised as theirs.

11 rows are rejected:

| season | team | name | why |
|---|---|---|---|
| 2025 | KC | Bob Stein (RES) | 56 seasons after his first (1969) |
| 2025 | NYG | Ernie Koy (RES) | 60 seasons after 1965 |
| 2025 | NE | Dick Capp (RES) | 58 seasons after 1967 |
| 2010 | CHI | John Babinecz | 38 seasons after 1972 |
| 2010–2015 | NE | Dick Conn (6 rows) | 36–41 seasons after 1974 |
| 2023 | PHI | Bernard Williams (CUT) | 29 seasons after 1994 |

No row was rejected for coming after a death.

**Game files on game-data (report only):**
- Bob Stein, Dick Capp and Ernie Koy are **not** in any 2010 file as 2025 players. Their stints have no 2025 season, and the 2025 rows never became rooms in the committed data.
- But the same check found two bogus rooms that are **live and in game-data's 2010 files**: `dick-conn-2010` (in `ne.json`, seasons 2010–2015) and `john-babinecz-2010` (in `chi.json`, 2010). Both are made only from these rejected rows, so a rebuild on this branch no longer makes them. `bernard-williams` also loses his 2023 PHI season (era 1994–2023 becomes 1994–1995).

## 4. The person register: `data/model/person.json`
- **Code:** `tools/person_register.py` (Register, `assign`, `claim_all`). `tools/seed_person.py` seeds it once and refuses to overwrite.
- **Seed:** 98,458 entries, one per room committed today on fix-awards (8956671): NFL 33,192, MLB 23,727, basketball 7,842, hockey 8,702, Olympics 24,842, featured rooms, plus 30 merged-away ids from `aliases.json`, kept reserved as `alias_of`.
- **Each entry:** wing, outside ids, every name seen, date added, and links.
  - Outside ids: nflverse gsis (or the nflverse roster key for players with no gsis), PFR, Lahman, Baseball-Reference, Retrosheet, Basketball-Reference (NBA and WNBA), Hockey-Reference, Olympedia, Wikidata, Wikipedia title.
  - Names seen: the room's name, nflverse's display name, and roster spellings.
- **How the NFL ids were found:** 33,239 NFL rooms were matched to an nflverse person. 61 of those took a second pass by name, seasons, teams and Wikidata birth date, for rooms whose roster entry changed after they were built. 22 have no nflverse id; most are featured rooms.
- **Lookup rules:**
  - A lookup tries outside ids, strongest first. The Wikipedia title never decides a lookup.
  - A known person keeps his room id, and a new spelling is added to his names.
  - A new person gets a new id that avoids every registered id. It stays "pending" until the end of the build: if the room never reaches the site (a Russia-born athlete, a merged room), the id is released; otherwise it becomes permanent.
  - Ids are never removed or reused. Every build ends with `claim_all` (run from exclude_russia), which registers any id on the site the register doesn't have, so the other wings' new ids are permanent too.
- **Links:** 136 rooms (68 people) in two wings are linked: same Wikidata id, or for NFL–baseball, the same name and birth date. Examples: bo-jackson ↔ bo-jackson-1986, deion-sanders ↔ deion-sanders-1989, ace-parker ↔ ace-parker-1937. No ids changed.
- **Duplicates found, not fixed:** three PFR ids sit on two NFL rooms each: anthony-lucas / anthony-lucas-2026, richie-brown / ryan-brown, tony-washington / tony-washington-2016. Either a duplicate room or a wrong PFR link. They need a look.
- **Matched by elimination:** `steve-griffin-1987` has no outside id of its own. After `steve-griffin` was matched by its Wikidata birth date, it was seeded with the only other 1987 Steve Griffin left on the rosters.

**NFL and baseball builds use it** (`build_nfl.py`, `build_mlb.py`): `person_register.assign` replaces the slug rules there. Results in the dry run:
- NFL: 33,190 ids reused, 5 new.
- Baseball: 23,727 ids reused, 0 new. 5 pending Russia-born athletes were released.
- The 9 NFL players nflverse renamed keep their ids, and only their name changes. For example, `a-j-haulcy` is now named "AJ Haulcy", `foley-fatukasi` "Folorunso Fatukasi", `mike-jackson` "Michael Jackson".
- So baseball's `mike-jackson-1970` no longer moves either.

**What the other wings need (not changed today):**

| wing | where the id is made | outside ids to pass to `assign` |
|---|---|---|
| basketball | `build_hoops.py` ~456 | Wikidata QID and Basketball-Reference id (NBA/WNBA). The record's Wikipedia title is the build's own key, so the QID must be carried into `pre` |
| hockey | `build_nhl.py` ~341 | Wikidata QID and Hockey-Reference id |
| Olympics | `build_olympics.py` ~201 | Olympedia id (the strongest; every athlete has one) and Wikidata QID |

In each wing, the change is: replace the `base`/`rid` slug block with `assign(REG, wing, ids, name, base, y0, ids | taken)`, then `REG.save()` before the fix scripts. The register already holds these ids for every committed room (from `external_id.json`), so turning it on changes no id.

One risk: a Wikidata item that is later merged or redirected gives a new QID. The reference-site ids should therefore come first, as `LOOKUP` already orders them.

## 5. The hockey ↔ Olympics cycle
Before, `build_nhl.py` read `data/olympics.json` to avoid Olympic ids, while the Olympics build, which runs after it, read `nhl.json`. Hockey now takes the ids it must avoid from the person register (every registered id of another wing) instead of from the Olympics output. The build order nfl → mlb → hoops → nhl → olympics now reads only earlier wings' output, plus the register.

## 6. `data/model/inputs.json`
`tools/write_inputs.py --trace FILE` builds it from a list of the files a full build opened. I recorded that list with a read-tracing `sitecustomize` during the dry run. Without `--trace`, it checks the same list again.

It holds:
- **133 raw files, 105,148,743 bytes.** Each has its source (nflverse rosters/players, Lahman, Wikipedia, Wikidata), the script that fetches it, the date fetched (file modification time), size and sha256. Breakdown: 107 nflverse season rosters, 1 players.csv, 8 Lahman CSVs, 14 Wikipedia and 3 Wikidata files.
- **13 repo files** the builds read: wing files, room shards, `room_fixes.json`, `person.json`, `index.html`.
- **Missing inputs:** `data-raw/geo/us_cities.csv`, `data-raw/lahman/Schools.csv`, `data-raw/lahman/Pitching.csv`, and the `geonamescache` package. Each entry says what the build loses without it.

## 7. Dry run: full rebuild of every wing with fixes 1–5, compared with the committed files

**Ids changed: 2, both deliberate.** `dick-conn-2010` and `john-babinecz-2010` are no longer made, because their only rows were the rejected impossible rows. They stay in the register and are never reused. No other committed id changes in any wing, including the 9 NFL renames and baseball's `mike-jackson-1970`; without the register, these would have changed.

**Rooms added: 5, all NFL 2026 signings that are only in the Dec 17 rosters:** aidan-keanaaina, jackson-acker, joshua-pitsenberger, kc-eziomume, spencer-triplett. Baseball, basketball, hockey and Olympics add none. The 3 bogus 2025 rooms (bob-stein-2025 and the others) are no longer made.

**Fields changed, by cause (rooms that exist in both):**

| wing | cause | field changes | examples |
|---|---|---|---|
| NFL | **raw files newer** (Dec 17 nflverse download) | 2,072 (988 NFL rooms change in all, every cause): src 578, teams 257, jersey 230, era 201, grp 199, room text 175, born/region/lat/lon 88 each, awards 59, college 18, name 1 | aiden-fisher Texans → Chiefs; aaron-rodgers "2005–present" → "2005–2026"; a-j-cruz gets a PFR link and birthplace; abram-smith gains the XFL rushing title |
| NFL | today's fixes | 56: college 32 (NA), name 9 and text 10 (the renamed players keep their ids), src 2, jersey 2, era 1 | a-j-cruz college "Brown"; a-j-haulcy → "AJ Haulcy"; bernard-williams 1994–1995 |
| NFL | code committed after the last full build, never applied in full (see REBUILD.md) | 28 | ty-law Super Bowls 2001, 2003–2004; al-brosky All-American 1951; cole-kelley Walter Payton Award |
| MLB | **missing inputs** | 11,626 (lat and lon in 5,813 rooms) | a-j-alexy, a-j-ellis: no pin without us_cities.csv / geonamescache |
| MLB | today's fix 1 (franchise order) | 3 room stories | john-reilly, marshall-riddle, robert-dean |
| basketball | code committed after the last build (8e1efd5) | 10 in 9 rooms | kenny-kadji "Phantoms Braunschweig"; tony-lavelli All-American 1946, 1948 |
| hockey | — | 0 | identical to the committed file |
| Olympics | — | 0 | identical |

Committing a rebuild from this branch would publish all of the above. To keep the committed baseball pins, the four missing inputs have to be added first.

## Not done, or worth knowing
- The register is used by NFL and baseball only, as asked. Basketball, hockey and Olympics still make ids with the slug rules, but `claim_all` makes their new ids permanent, and the table in section 4 lists what each needs.
- `person.json` is 17.4 MB. It is fetched by nothing on the site, but it sits in the public repo. It holds only outside ids and names, no betting data.
- The register doesn't yet change `check_model.py`. That check still compares against the git ref; it could compare against the register instead.
- The 3 shared PFR ids and the two bogus live rooms (`dick-conn-2010`, `john-babinecz-2010`) are reported, not fixed.
- Lahman death years would also allow the "after death" rule in baseball. It wasn't needed today.
