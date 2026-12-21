#!/usr/bin/env python3
"""Build stint: a person on a team-season, with a role. Players only for now. Run after tools/build_entities.py.

Baseball   Lahman's Appearances table: every player, team and season, exact.
Football   nflverse's season rosters, 1920 on: every player, team and season. Rows that only say a player was cut, on the
           practice squad or retired that year are left out.
Basketball the team years in each player's own article, for the NBA, ABA, BAA, WNBA and G League.
Hockey     the few Wikidata team records that carry dates.

Writes data/model/
  season.json        {id: league, year, label}        year is the year the season ends
  team_season.json   {id: team, season, name, conference, division, record, final_ranking, made_playoffs, seed}
  stint/<wing>.json  {"cols", "people", "team_seasons", "roles", "sources", "checked", "rows"}; rows hold positions in those lists
A season that a source does not pin down is left out and counted under "stint" in review.json. Nothing is guessed.
"""
import collections, csv, glob, gzip, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_entities import LINK, fields, title
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "data-raw"), os.path.join(ROOT, "data", "model")
def rj(*p): return json.load(open(os.path.join(*p), encoding="utf-8"))
def wj(d, *p):
    os.makedirs(os.path.dirname(os.path.join(OUT, *p)), exist_ok=True)
    with open(os.path.join(OUT, *p), "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True); f.write("\n")
TEAM, NAMES, PL, EXT, REVIEW, LEAGUE = (rj(OUT, f + ".json") for f in ("team", "names", "person_link", "external_id", "review", "league"))
ART, ROOMLAH = rj(RAW, "entities", "article_team.json"), rj(RAW, "entities", "lahman_room.json")
BAD = {x["id"] for x in REVIEW.get("article", [])} | {i for x in REVIEW["person"] if x["verdict"] == "wrong link" for i in x["ids"] if x["belongs_to"] and i != x["belongs_to"]}
NOW = 2026                                            # the season year when the articles were downloaded, October 2026
DOWNLOADED = "2026-10-26"
LAHMAN = "https://sabr.org/lahman-database/"; NFLVERSE = "https://github.com/nflverse/nflverse-data/releases/tag/rosters"

# the featured rooms, written in index.html. They carry no outside ids, so each is tied to a source by name and first season, when only one person fits
FEATURED = [a for a in json.loads(next(l for l in open(os.path.join(ROOT, "index.html"), encoding="utf-8") if l.startswith("const A = "))[10:].rstrip().rstrip(";")) if re.match(r"\d{4}", a.get("era") or "")]
plain_name = lambda n: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", n.lower()))

season, team_season, left_out = {}, {}, collections.Counter()
CALLED = collections.defaultdict(collections.Counter)   # team-season -> how the sources name it
STINT = collections.defaultdict(dict)                 # wing -> (person, team-season, role) -> source
SPLIT = {"nba", "aba", "basketball-association-of-america", "nba-g-league", "nhl", "wha", "pwhl"}                 # seasons that run over New Year
# first and last year, where the team's dated history reaches its own current name
DATED = {i: (min(n[1] for n in t["names"]), max(9999 if n[2] is None else n[2] for n in t["names"])) for i, t in TEAM.items() if re.sub(r"\s*\(.*", "", t["name"]) in {n[0] for n in t["names"]} and t["league"] != "nba-g-league"}
OUTSIDE = collections.Counter()
def add(wing, pid, team, league, year, src, name=None, role="player"):
    if (wing != "nfl" or team == "football-brooklyn-dodgers-nfl") and team in DATED and not DATED[team][0] + (league in SPLIT) <= year <= DATED[team][1]: left_out[f"{wing}: season outside the years the team existed"] += 1; OUTSIDE[(team, year)] += 1; return
    s = f"{league}-{year}"
    if s not in season: season[s] = {"league": league, "year": year, "label": f"{year - 1}-{year % 100:02d}" if league in SPLIT else str(year)}
    t = f"{team}-{year}"
    r = team_season.setdefault(t, {"team": team, "season": s, "name": None, "conference": None, "division": None, "record": None, "final_ranking": None, "made_playoffs": None, "seed": None})
    if r["season"] != s: left_out[f"{wing}: team-season already filed under another league"] += 1; return
    if name: CALLED[t][name] += 1
    STINT[wing].setdefault((pid, t, role), src)
ARTICLE = {}                                          # featured room -> the article it was matched to
def wiki(pid): return "https://en.wikipedia.org/wiki/" + (ARTICLE.get(pid) or EXT["person"][pid]["wikipedia"]).replace(" ", "_")
KNOWN = {w: set(rj(ROOT, "data", w + ".json")["teams"]) for w in ("nfl", "hoops", "nhl")}
def said(w, m):
    """The team's name as the article wrote it, if it is one the site knows."""
    n = re.sub(r"^[→\s*]+|'{2,}", "", m.group(2) or m.group(1)).strip(); return n if n in KNOWN[w] and " / " not in n else None
def room_teams(w, pid, ns):
    out = set()
    for n in ns:
        v = NAMES["team"][w].get(n) or PL.get(pid, {}).get("team", {}).get(n)
        out |= set(v if isinstance(v, list) else [v] if v else [])
    return out

# ---------------------------------------------------------------- baseball
FR = {x["lahman"]: i for i, x in EXT["team"].items() if "lahman" in x}
MLBT = {(r["teamID"], r["yearID"]): r for r in csv.DictReader(open(os.path.join(RAW, "lahman", "Teams.csv"), encoding="utf-8-sig"))}
LG = {"AL": "mlb", "NL": "mlb", "NA": "national-association", "AA": "american-association", "UA": "union-association", "PL": "players-league", "FL": "federal-league", "NNL": "negro-national-league-1920-1931",
      "NN2": "negro-national-league-1933-1948", "NAL": "negro-american-league", "ECL": "eastern-colored-league", "ANL": "american-negro-league", "EWL": "east-west-league", "NSL": "negro-southern-league", "IND": "independent-negro-league-clubs"}
room_of = {v: k for k, v in ROOMLAH.items()}
first = {}
APPEAR = list(csv.DictReader(open(os.path.join(RAW, "lahman", "Appearances.csv"), encoding="utf-8-sig")))
for r in APPEAR: first[r["playerID"]] = min(int(r["yearID"]), first.get(r["playerID"], 9999))
by_name = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(RAW, "lahman", "People.csv"), encoding="utf-8-sig")): by_name[plain_name(r["nameFirst"] + r["nameLast"])].append(r["playerID"])
for a in FEATURED:
    fit = [p for p in by_name[plain_name(a["name"])] if first.get(p) == int(a["era"][:4]) and p not in room_of] if a["sport"] == "Baseball" else []
    if len(fit) == 1: room_of[fit[0]] = a["id"]
for r in APPEAR:
    if r["lgID"] in ("EAS", "WES"): continue          # all-star squads, not clubs
    pid = room_of.get(r["playerID"]); t = MLBT.get((r["teamID"], r["yearID"]))
    if not pid: left_out["mlb: player has no room (removed under the Russia rule, or featured)"] += 1; continue
    if not t: left_out["mlb: team missing from Lahman's Teams table"] += 1; continue
    if t["lgID"] not in LG: left_out[f"mlb: league code {t['lgID']} not identified"] += 1; continue
    add("mlb", pid, FR[t["franchID"]], LG[t["lgID"]], int(r["yearID"]), LAHMAN, "Los Angeles Angels" if t["franchID"] == "ANA" and int(r["yearID"]) >= 2016 else t["name"])

# ---------------------------------------------------------------- reading years
TMPL = re.compile(r"\{\{\s*(nbay|abay|WNBA Year|wnbay|NFL Year|nfly)\s*\|\s*(\d{4})\s*(?:\|\s*([^{}|]*))?\s*\}\}", re.I)
SEASON_LINK = re.compile(r"\[\[(\d{4})(?:[–-](\d\d(?:\d\d)?))? [^\[\]|]*season(?:\|[^\[\]]*)?\]\]", re.I)
DASH = r"\s*(?:[–—−‒-]|&ndash;|&mdash;)\s*"
def spans(s, split):
    """Years as written -> [(first season, last season, how the end was written)]. Seasons are named by the year they end.
    <1999> is a season named outright by a template or link; a bare 1999 is just a year."""
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->|<br ?/?>", " ", s, flags=re.S)
    def tm(m):
        k, y, x = m[1].lower(), int(m[2]), (m[3] or "").strip()
        if k in ("nbay", "abay"): return f"<{y + 1}{'s' if x == 'start' else ''}>"
        if k in ("nfl year", "nfly") and re.fullmatch(r"\d{4}|present", x): return f"<{y}>–" + (f"<{x}>" if x != "present" else "present")
        return f"<{y}>"
    s = SEASON_LINK.sub(lambda m: f"<{int(m[1]) + 1 if m[2] else m[1]}>", TMPL.sub(tm, s))
    out = []
    for a, b in re.findall(r"(<\d{4}s?>|\d{4})(?:" + DASH + r"(<\d{4}s?>|\d{4}|\d\d(?!\d)|present))?", s):
        named = a[0] == "<"; y = int(re.sub(r"\D", "", a)); z = b
        if not b:
            if named or not split: out.append((y, y, "one"))
            else: out.append((None, None, "a bare single year, which could be either of two seasons"))
            continue
        if b == "present": end, how = NOW + (1 if split else 0), "present"
        else:
            end = int(re.sub(r"\D", "", b)); how = "start" if "s" in b else "end"
            if len(str(end)) < 3 and b[0] != "<": end += y // 100 * 100
        start = y if named or not split else y + 1
        out.append((start, end, how) if start <= end <= NOW + 1 and end - start < 30 else (None, None, "years that do not make a range"))
    return out

# ---------------------------------------------------------------- football
D = rj(ROOT, "data", "nfl.json")
AFL60 = {NAMES["team"]["nfl"][n] for n in ("Boston Patriots", "New York Jets", "Houston Oilers", "Denver Broncos", "Oakland Raiders", "San Diego Chargers", "Kansas City Chiefs", "Miami Dolphins", "Cincinnati Bengals")} | {"nfl-buffalo-bills"}
AAFC = {"nfl-cleveland-browns", "nfl-san-francisco-49ers"} | {"football-" + x for x in ("los-angeles-dons", "chicago-rockets", "miami-seahawks", "buffalo-bills-aafc", "brooklyn-dodgers-aafc", "new-york-yankees-aafc", "baltimore-colts-1947-1950")}
assert AFL60 | AAFC <= set(TEAM)
def nfl_league(t, y): return "american-football-league-1960-1969" if t in AFL60 and 1960 <= y <= 1969 else "all-america-football-conference" if t in AAFC and 1946 <= y <= 1949 else "nfl"
def era(s):
    m = re.match(r"(\d{4})(?:–(\d{4}|present))?$", s or ""); return (int(m[1]), NOW if m[2] == "present" else int(m[2] or m[1])) if m else None
import nfl_rosters as NR
# Names two clubs have used, told apart by the year. A season before the first year listed, or a club with no id, is left out.
BY_YEAR = {"Baltimore Colts": [(1947, "football-baltimore-colts-1947-1950"), (1953, "nfl-indianapolis-colts")], "Boston Braves": [(1932, "nfl-washington-commanders")], "Boston Bulldogs": [(1929, "football-pottsville-maroons")],
           "Brooklyn Dodgers": [(1930, "football-brooklyn-dodgers-nfl"), (1946, "football-brooklyn-dodgers-aafc")], "Buffalo Bills": [(1946, "football-buffalo-bills-aafc"), (1960, "nfl-buffalo-bills")],
           "Buffalo Bisons": [(1924, "nfl-buffalo-team-nfl")], "Chicago Staleys": [(1921, "nfl-chicago-bears")], "Cleveland Indians": [(1921, "football-cleveland-tigers-nfl"), (1923, "football-cleveland-bulldogs"), (1931, None)],
           "Dallas Texans": [(1952, "football-dallas-texans-nfl"), (1960, "nfl-kansas-city-chiefs")], "Dayton Triangles": [(1920, "football-dayton-triangles")], "New York Titans": [(1960, "nfl-new-york-jets")],
           "New York Yankees": [(1927, "football-new-york-yankees-nfl"), (1946, "football-new-york-yankees-aafc")], "Phil-Pitt Steagles": [(1943, "football-steagles")]}
for v in BY_YEAR.values(): assert all(t is None or t in TEAM for _, t in v), v
def nfl_team(name, y):
    if name in BY_YEAR: return next((t for a, t in reversed(BY_YEAR[name]) if y >= a), None)
    return NAMES["team"]["nfl"].get(name)
# nflverse's roster status codes. A stint keeps every code the rosters give that team-season, so a player who was on the
# practice squad or cut for part of it can be told from one who was on the roster throughout.
NFL_STATUS = {"ACT": "active roster", "RES": "reserve list (injured reserve and the like)", "INA": "inactive", "DEV": "practice squad",
              "CUT": "released", "RET": "retired", "UFA": "unrestricted free agent", "RFA": "restricted free agent", "PUP": "physically unable to perform",
              "SUS": "suspended", "EXE": "exempt", "NWT": "not with team", "TRD": "traded", "TRC": "nflverse code TRC (a trade status; not documented further)",
              "TRT": "nflverse code TRT (a trade status; not documented further)", "TRL": "nflverse code TRL (not documented)", "RSN": "reserve, non-football",
              "RSR": "reserve, retired", "E14": "nflverse code E14 (not documented)"}
NOT_PLAYING = {"CUT", "DEV", "RET", "UFA", "RFA"}        # let go, practice squad, retired, unsigned: on a list that year, not on the team
ON = collections.defaultdict(lambda: collections.defaultdict(set))
JER = collections.defaultdict(lambda: collections.defaultdict(set))
def jersey(x):
    """The number on a roster row, or None. nflverse writes a missing number as 0 or leaves it blank (almost every row before
    1996); 0 has been a real NFL number only since 2023."""
    j = (x.get("jersey_number") or "").strip()
    if not j.isdigit(): return None
    return int(j) if int(j) > 0 or x["season"] >= 2023 else None
for x in NR.rows:
    ON[NR.key_of(x)][(NR.team_name(x["team"], x["season"]), x["season"])].add(x["status"])
    if jersey(x) is not None: JER[NR.key_of(x)][(NR.team_name(x["team"], x["season"]), x["season"])].add(jersey(x))
NFL_EXTRA = collections.defaultdict(lambda: {"status": set(), "jerseys": set(), "active_weeks": None})   # (person, team-season, role) -> what the rosters say
# nflverse's weekly rosters, 2010 on (data-raw/weekly/roster_weekly_<year>.csv): a row per player, team and week. A week counts
# toward active_weeks when he was on the active (53-man) roster for a regular-season or playoff game: status ACT, or INA (on the
# roster but declared inactive for that game). It is not games played.
WEEKLY = "https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters"
GAME_WEEKS = {"REG", "WC", "DIV", "CON", "SB"}
WK = collections.defaultdict(lambda: collections.defaultdict(lambda: {"weeks": set(), "act": set(), "status": set(), "jerseys": set()}))
WK_SKIPPED = collections.Counter()
for f in sorted(glob.glob(os.path.join(RAW, "weekly", "roster_weekly_*.csv"))):
    for x in NR.read_csv(f):                    # "NA" read as missing
        x["season"] = int(x["season"])
        if not x["gsis_id"] and not x["birth_date"]: WK_SKIPPED["no gsis id or birth date"] += 1; continue
        try: k = NR.key_of(x)
        except KeyError: WK_SKIPPED["not in the season rosters"] += 1; continue
        e = WK[k][(NR.team_name(x["team"], x["season"]), x["season"])]
        e["status"].add(x["status"])
        if jersey(x) is not None: e["jerseys"].add(jersey(x))
        if x["game_type"] in GAME_WEEKS and x["status"] in ("ACT", "INA"): e["weeks"].add((x["game_type"], x["week"]))
        if x["game_type"] in GAME_WEEKS and x["status"] == "ACT": e["act"].add((x["game_type"], x["week"]))
ADDED = []                                                                        # stints the weekly rosters add: (person, team-season, active weeks, season statuses)
FOOTBALL = [(r[0], r[1], r[10], {D["teams"][i] for i in r[9]}) for r in D["rows"]]
FOOTBALL += [(a["id"], a["name"], a["era"], set(a["teams"])) for a in FEATURED if a["sport"] == "Football"]
for pid, (k, how) in NR.match_rooms(FOOTBALL).items():
    if not k: left_out["nfl: room with " + how] += 1; continue
    for (name, y) in sorted(set(ON[k]) | {ny for ny, v in WK[k].items() if v["weeks"]}):
        st = ON[k].get((name, y), set()); wk = WK[k].get((name, y)) if (name, y) in WK[k] else None
        src = NFLVERSE
        if st <= NOT_PLAYING:
            # the season rosters say cut, practice squad or retired (or don't list him): a stint only if a weekly roster had
            # him on the active roster for a game
            if not (wk and wk["weeks"]): left_out["nfl: cut, practice squad or retired that season"] += 1; continue
            src = WEEKLY
        t = nfl_team(name, y)
        if not t: left_out[f"nfl: no id yet for the {name}"] += 1; continue
        add("nfl", pid, t, nfl_league(t, y), y, src, name)
        e = NFL_EXTRA[(pid, f"{t}-{y}", "player")]; e["status"] |= {c for c in st if c}; e["jerseys"] |= JER[k][(name, y)]
        if wk:
            e["status"] |= {c for c in wk["status"] if c}; e["jerseys"] |= wk["jerseys"]
        if y >= 2010: e["active_weeks"] = (e["active_weeks"] or 0) + len(wk["weeks"]) if wk else (e["active_weeks"] or 0)
        if src == WEEKLY: ADDED.append((pid, f"{t}-{y}", len(wk["weeks"]), len(wk["act"]), sorted(st) or ["not in the season rosters"]))

# ---------------------------------------------------------------- basketball
D = rj(ROOT, "data", "hoops.json"); row = collections.defaultdict(list)
for r in D["rows"]:
    p = EXT["person"].get(r[0], {}).get("wikipedia")
    if p and r[0] not in BAD: row[p].append(r)
by_name = collections.defaultdict(list)
for a in FEATURED:
    if a["sport"] == "Basketball": by_name[plain_name(a["name"])].append(a)
# clubs that came over from the National Basketball League: their first BAA or NBA season
FIRST = {"nba-los-angeles-lakers": 1949, "nba-sacramento-kings": 1949, "nba-detroit-pistons": 1949, "nba-indianapolis-jets": 1949, "basketball-indianapolis-jets": 1949, "nba-philadelphia-76ers": 1950, "nba-atlanta-hawks": 1950,
         "nba-anderson-packers": 1950, "nba-sheboygan-red-skins": 1950, "nba-waterloo-hawks": 1950, "nba-denver-nuggets-original": 1950}
MERGED = {"nba-denver-nuggets", "nba-indiana-pacers", "nba-san-antonio-spurs", "nba-brooklyn-nets"}       # ABA clubs that joined the NBA for 1976-77
ABA_ONLY = {i for i, t in TEAM.items() if t["league"] == "aba"}
HOOPS = {"nba": "nba", "aba": "aba", "basketball-association-of-america": "basketball-association-of-america", "wnba": "wnba", "nba-g-league": "nba-g-league"}
for line in gzip.open(os.path.join(RAW, "hoops", "infobox.jsonl.gz"), "rt", encoding="utf-8"):
    x = json.loads(line); rs = row.get(title(x["title"])) or row.get(title(x.get("page") or "")) or []
    f = fields(x.get("infobox") or ""); got = []
    for a in by_name.get(plain_name(re.sub(r" \(.*", "", title(x["title"]))), []) if not rs else []:
        ys = re.findall(r"\d{4}", " ".join(f.get(k, "") for k in ("career_start", "years1", "player_years1", "playing_years")))
        if ys and int(ys[0]) == int(a["era"][:4]) and a["id"] not in ARTICLE: ARTICLE[a["id"]] = title(x["title"]); rs = [[a["id"]]]
    if not rs: continue
    for k in sorted((k for k in f if re.fullmatch(r"(?:player_)?team\d+", k)), key=lambda k: int(re.sub(r"\D", "", k))):
        m = LINK.search(f[k]); yrs = f.get(k.replace("team", "years"), ""); t = ART["hoops"].get(title(m.group(1))) if m else None
        lg = HOOPS.get(TEAM[t]["league"]) if t else None
        if not lg: left_out["hoops: team outside the NBA, ABA, BAA, WNBA and G League, or not settled"] += 1; continue
        for a, b, how in spans(yrs, lg != "wnba"):
            if not a: left_out["hoops: " + how] += 1; continue
            got.append([t, lg, a, b, how, "abay" in yrs or " ABA " in yrs, "nbay" in yrs or "BAA" in yrs, said("hoops", m)])
    for i, (t, lg, a, b, how, aba, named, nm) in enumerate(got):
        # "1993-1996" written with the 1996-97 season's start: he was there in autumn 1996 only if the next team starts in that same season
        if how == "start" and a < b and not any(g[2] == b for g in got[i + 1:]): b -= 1; left_out["hoops: last season unclear, dropped"] += 1
        for y in range(a, b + 1):
            l = "aba" if y <= 1976 and (aba or (t in MERGED and 1968 <= y)) else "nba" if lg in ("aba", "basketball-association-of-america") and y >= 1950 and t not in ABA_ONLY else lg
            if y < FIRST.get(t, 0): left_out["hoops: in the old National Basketball League, which is not loaded"] += 1; continue
            if y < (1947 if l in ("nba", "basketball-association-of-america") else 0): left_out["hoops: before the league began"] += 1; continue
            if l == "nba" and y <= 1949:
                if not named: left_out["hoops: before 1949-50, league not stated"] += 1; continue
                l = "basketball-association-of-america"
            for r in rs: add("hoops", r[0], t, l, y, wiki(r[0]), nm)

# ---------------------------------------------------------------- hockey
D = rj(ROOT, "data", "nhl.json"); row = {EXT["person"].get(r[0], {}).get("wikidata"): r for r in D["rows"]}
WHA = {"nhl-edmonton-oilers", "nhl-carolina-hurricanes", "nhl-colorado-avalanche", "nhl-arizona-coyotes"}
for b in rj(RAW, "nhl", "wd_bio.json").values():
    r = row.get(b.get("qid"))
    if not r: continue
    e = era(r[10]); ours = room_teams("nhl", r[0], [D["teams"][i] for i in r[9]])
    for n, a, z in b.get("teams") or []:
        t = NAMES["team"]["nhl"].get(n)
        if not t or TEAM[t]["league"] not in ("nhl", "wha", "pwhl"): continue
        if t not in ours: left_out["nhl: Wikidata team not in the room"] += 1; continue
        if not (a and z): left_out["nhl: team listed without dates"] += 1; continue
        a, z = int(a), int(z)
        if a >= z: left_out["nhl: a bare single year, which could be either of two seasons"] += 1; continue
        for y in range(a + 1, z + 1):
            if e and not (e[0] < y <= e[1] + (1 if r[10].endswith("present") else 0)): left_out["nhl: season outside the career in the room"] += 1; continue
            add("nhl", r[0], t, "wha" if t in WHA and y <= 1979 else TEAM[t]["league"], y, "https://www.wikidata.org/wiki/" + b["qid"])

# ---------------------------------------------------------------- write
for s in season.values(): s.update(source=LEAGUE[s["league"]]["source"], checked=LEAGUE[s["league"]]["checked"])
for t, c in CALLED.items(): team_season[t]["name"] = c.most_common(1)[0][0]
wj(dict(sorted(season.items())), "season.json"); wj(team_season, "team_season.json")
for w, st in STINT.items():
    ks = sorted(st); people = sorted({k[0] for k in ks}); ts = sorted({k[1] for k in ks}); src = sorted(set(st.values())); roles = sorted({k[2] for k in ks})
    P, T, S, R = ({v: i for i, v in enumerate(x)} for x in (people, ts, src, roles))
    if w == "nfl":    # what the season rosters say about each stint: every status, every jersey number (from 1996 on, nearly all rows have one)
        wj({"cols": ["person", "team_season", "role", "source", "status", "jerseys", "active_weeks"], "status_codes": NFL_STATUS, "jerseys_from": 1996,
            "active_weeks": "weeks on the active (53-man) roster for a regular-season or playoff game, from nflverse's weekly rosters (2010 on; null before). Not games played.",
            "people": people, "team_seasons": ts, "roles": roles, "sources": src, "checked": "2026-12-20",
            "rows": [[P[k[0]], T[k[1]], R[k[2]], S[st[k]], sorted(NFL_EXTRA[k]["status"]), sorted(NFL_EXTRA[k]["jerseys"]), NFL_EXTRA[k]["active_weeks"]] for k in ks]}, "stint", w + ".json")
        print(f"  nfl: {len(ADDED)} stints added from the weekly rosters; weekly rows skipped: {dict(WK_SKIPPED)}")
        if os.environ.get("STINTS_ADDED_OUT"): json.dump(sorted(ADDED), open(os.environ["STINTS_ADDED_OUT"], "w"))      # for a report, outside the repo
    else:
        wj({"cols": ["person", "team_season", "role", "source"], "people": people, "team_seasons": ts, "roles": roles, "sources": src, "checked": "2026-12-17" if w in ("mlb", "nfl") else DOWNLOADED, "rows": [[P[k[0]], T[k[1]], R[k[2]], S[st[k]]] for k in ks]}, "stint", w + ".json")
    tot = len(rj(ROOT, "data", w + ".json")["rows"]); print(f"  {w}: {len(ks)} stints, {len(people)} of {tot} people, {len(ts)} team-seasons")
REVIEW["stint"] = [{"why": k, "count": n} for k, n in left_out.most_common()]
wj(REVIEW, "review.json")
print(f"stints {sum(len(s) for s in STINT.values())}, seasons {len(season)}, team-seasons {len(team_season)}")
for k, n in left_out.most_common(): print("  left out:", n, k)
