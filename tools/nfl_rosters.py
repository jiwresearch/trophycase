"""Read the nflverse rosters and group their rows into people. Used by build_nfl.py (rooms) and build_stints.py (who played where).

Inputs: data-raw/sr/<year>.csv (season rosters, 1920 on) and data-raw/players.csv, both from github.com/nflverse/nflverse-data/releases.
"""
import csv, glob, os, re, sys, unicodedata
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "data-raw")
CUR_SEASON = max(int(os.path.basename(f)[:4]) for f in glob.glob(os.path.join(RAW, "sr", "*.csv")))

# ---------------- team names by (code, season) ----------------
def team_name(c, y):
    if c in ("ARZ",): c = "ARI"
    if c == "BLT": c = "BAL"
    if c == "CLV": c = "CLE"
    if c == "HST": c = "HOU"
    if c == "SL": return "St. Louis Rams"
    fixed = {
        "ATL": "Atlanta Falcons", "CAR": "Carolina Panthers", "DEN": "Denver Broncos", "GB": "Green Bay Packers",
        "IND": "Indianapolis Colts", "JAX": "Jacksonville Jaguars", "NE": "New England Patriots", "NO": "New Orleans Saints",
        "NYJ": "New York Jets", "PHI": "Philadelphia Eagles", "SEA": "Seattle Seahawks", "SF": "San Francisco 49ers",
        "TB": "Tampa Bay Buccaneers", "SD": "San Diego Chargers", "LAC": "Los Angeles Chargers", "LV": "Las Vegas Raiders",
        "RAI": "Los Angeles Raiders", "PHO": "Phoenix Cardinals", "NYT": "New York Titans", "TEX": "Dallas Texans",
        "COW": "Dallas Cowboys", "CHB": "Chicago Bears", "CHC": "Chicago Cardinals", "CHS": "Chicago Staleys",
        "DEC": "Decatur Staleys", "CHT": "Chicago Tigers", "AKR": "Akron Pros" , "CAN": "Canton Bulldogs",
        "COL": "Columbus Panhandles", "DAY": "Dayton Triangles", "HAM": "Hammond Pros", "MUN": "Muncie Flyers",
        "RI": "Rock Island Independents", "ROC": "Rochester Jeffersons", "TON": "Tonawanda Kardex",
        "LOU": "Louisville Colonels", "ECG": "Evansville Crimson Giants", "OOR": "Oorang Indians", "RAC": "Racine Legion",
        "TOL": "Toledo Maroons", "MIL": "Milwaukee Badgers", "DUL": "Duluth Eskimos", "KEN": "Kenosha Maroons",
        "FYJ": "Frankford Yellow Jackets", "POT": "Pottsville Maroons", "PRO": "Providence Steam Roller",
        "HAR": "Hartford Blues", "NEW": "Newark Tornadoes", "ORG": "Orange Tornadoes", "SI": "Staten Island Stapletons",
        "POR": "Portsmouth Spartans", "P-P": "Phil-Pitt Steagles", "C-P": "Card-Pitt", "DON": "Los Angeles Dons",
        "CHH": "Chicago Hornets", "NYB": "New York Bulldogs", "RAM": "Los Angeles Rams", "TEN": "Tennessee Titans" if y >= 1999 else "Tennessee Oilers",
        "ARI": "Arizona Cardinals", "NYG": "New York Giants", "DAL": "Dallas Cowboys" if y >= 1960 else "Dallas Texans",
        "CHI": "Chicago Bears", "NY": "New York Giants" if y >= 1925 else "New York Brickley Giants",
    }
    if c in fixed:
        if c == "AKR" and y == 1926: return "Akron Indians"
        if c == "COL" and y >= 1923: return "Columbus Tigers"
        if c == "DUL" and y <= 1925: return "Duluth Kelleys"
        if c == "RAC" and y == 1926: return "Racine Tornadoes"
        return fixed[c]
    if c == "BUF":
        if y >= 1946: return "Buffalo Bills"
        if y == 1926: return "Buffalo Rangers"
        return "Buffalo Bisons" if y in (1924, 1925, 1927, 1929) else "Buffalo All-Americans"
    if c == "CLE":
        if y >= 1946: return "Cleveland Browns"
        if y >= 1937: return "Cleveland Rams"
        if y in (1924, 1925, 1927): return "Cleveland Bulldogs"
        if y in (1920, 1921) and y == 1920: return "Cleveland Tigers"
        return "Cleveland Indians"
    if c == "DET":
        if y >= 1934: return "Detroit Lions"
        if y == 1928: return "Detroit Wolverines"
        if y in (1925, 1926): return "Detroit Panthers"
        return "Detroit Heralds" if y == 1920 else "Detroit Tigers"
    if c == "KC": return "Kansas City Chiefs" if y >= 1963 else ("Kansas City Cowboys" if y >= 1925 else "Kansas City Blues")
    if c == "LA":
        if y == 1926: return "Los Angeles Buccaneers"
        if y >= 2016 and y <= 2016: return "Los Angeles Rams"
        return "Los Angeles Rams"
    if c == "STL":
        if y >= 1995: return "St. Louis Rams"
        if y >= 1960: return "St. Louis Cardinals"
        return "St. Louis Gunners" if y == 1934 else "St. Louis All-Stars"
    if c == "BAL": return "Baltimore Ravens" if y >= 1996 else "Baltimore Colts"
    if c == "HOU": return "Houston Texans" if y >= 2002 else "Houston Oilers"
    if c == "MIA": return "Miami Dolphins" if y >= 1966 else "Miami Seahawks"
    if c == "MIN": return "Minnesota Vikings" if y >= 1961 else ("Minneapolis Red Jackets" if y >= 1929 else "Minneapolis Marines")
    if c == "CIN": return "Cincinnati Bengals" if y >= 1968 else ("Cincinnati Reds" if y >= 1933 else "Cincinnati Celts")
    if c == "WAS":
        if y >= 2022: return "Washington Commanders"
        if y >= 2020: return "Washington Football Team"
        if y >= 1937: return "Washington Redskins"
        return "Washington Senators"
    if c == "BOS":
        if y >= 1960: return "Boston Patriots"
        if y >= 1944: return "Boston Yanks"
        if y >= 1933: return "Boston Redskins"
        return "Boston Braves" if y == 1932 else "Boston Bulldogs"
    if c == "NYY": return "New York Yanks" if y >= 1950 else "New York Yankees"
    if c == "CHR": return "Los Angeles Chargers" if y == 1960 else "Chicago Rockets"
    if c == "OAK": return "Oakland Raiders"
    if c == "PIT": return "Pittsburgh Steelers" if y >= 1940 else "Pittsburgh Pirates"
    if c == "BRK": return "Brooklyn Lions" if y == 1926 else ("Brooklyn Tigers" if y == 1944 else "Brooklyn Dodgers")
    return c

# ---------------- champions ----------------
NFL_CH = {1920:"AKR",1921:"CHS",1922:"CAN",1923:"CAN",1924:"CLE",1925:"CHC",1926:"FYJ",1927:"NYG",1928:"PRO",1929:"GB",1930:"GB",1931:"GB",
 1932:"CHB",1933:"CHB",1934:"NYG",1935:"DET",1936:"GB",1937:"WAS",1938:"NYG",1939:"GB",1940:"CHB",1941:"CHB",1942:"WAS",1943:"CHB",1944:"GB",
 1945:"CLE",1946:"CHB",1947:"CHC",1948:"PHI",1949:"PHI",1950:"CLE",1951:"LA",1952:"DET",1953:"DET",1954:"CLE",1955:"CLE",1956:"NYG",1957:"DET",
 1958:"BAL",1959:"BAL",1960:"PHI",1961:"GB",1962:"GB",1963:"CHI",1964:"CLE",1965:"GB",1966:"GB",1967:"GB",1968:"BAL",1969:"MIN"}
AFL_CH = {1960:"HOU",1961:"HOU",1962:"TEX",1963:"SD",1964:"BUF",1965:"BUF",1966:"KC",1967:"OAK",1968:"NYJ",1969:"KC"}
AAFC_CH = {1946:"CLE",1947:"CLE",1948:"CLE",1949:"CLE"}
SB = {1966:"GB",1967:"GB",1968:"NYJ",1969:"KC",1970:"BAL",1971:"DAL",1972:"MIA",1973:"MIA",1974:"PIT",1975:"PIT",1976:"OAK",1977:"DAL",
 1978:"PIT",1979:"PIT",1980:"OAK",1981:"SF",1982:"WAS",1983:"RAI",1984:"SF",1985:"CHI",1986:"NYG",1987:"WAS",1988:"SF",1989:"SF",1990:"NYG",
 1991:"WAS",1992:"DAL",1993:"DAL",1994:"SF",1995:"DAL",1996:"GB",1997:"DEN",1998:"DEN",1999:"STL",2000:"BAL",2001:"NE",2002:"TB",2003:"NE",
 2004:"NE",2005:"PIT",2006:"IND",2007:"NYG",2008:"PIT",2009:"NO",2010:"GB",2011:"NYG",2012:"BLT",2013:"SEA",2014:"NE",2015:"DEN",2016:"NE",
 2017:"PHI",2018:"NE",2019:"KC",2020:"TB",2021:"LA",2022:"KC",2023:"KC",2024:"PHI",2025:"SEA"}
CANON = {"ARZ":"ARI","BLT":"BAL","CLV":"CLE","HST":"HOU","SL":"STL","NY":"NYG"}
def canon(c): return CANON.get(c, c)

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", s)
    return re.sub(r"[^a-z]", "", s)

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

# ---------------- read rosters ----------------
def na(r):
    """nflverse writes a missing value as the text NA: read it as missing."""
    return {k: ("" if v == "NA" else v) for k, v in r.items()}
def read_csv(path): return [na(r) for r in csv.DictReader(open(path, encoding="utf-8"))]
rows = []
for f in sorted(glob.glob(os.path.join(RAW, "sr", "*.csv"))):
    y = int(os.path.basename(f)[:4])
    for r in read_csv(f):
        r["season"] = y
        rows.append(r)
print(f"{len(rows)} roster rows, seasons 1920-{CUR_SEASON}")

players_csv = {r["gsis_id"]: r for r in read_csv(os.path.join(RAW, "players.csv")) if r["gsis_id"]}

# key: gsis_id when present; else name+dob mapped onto a gsis key when one exists for the same person
namedob_to_gsis = {}
for r in rows:
    if r["gsis_id"] and r["birth_date"]:
        namedob_to_gsis.setdefault((norm(r["full_name"]), r["birth_date"]), r["gsis_id"])
def key_of(r):
    if r["gsis_id"]: return "g:" + r["gsis_id"]
    nd = (norm(r["full_name"]), r["birth_date"])
    if r["birth_date"] and nd in namedob_to_gsis: return "g:" + namedob_to_gsis[nd]
    if r["birth_date"]: return "n:" + nd[0] + ":" + nd[1]
    return nodob_key[(nd[0], r["season"], r["team"])]

# rows with no birth date: chain seasons of the same name (gaps of up to 3 years) into one person,
# attaching to a dated player of the same name whose career touches that run
dated_runs = defaultdict(list)
for r in rows:
    if r["birth_date"] or r["gsis_id"]:
        nd = (norm(r["full_name"]), r["birth_date"])
        k = "g:" + r["gsis_id"] if r["gsis_id"] else ("g:" + namedob_to_gsis[nd] if nd in namedob_to_gsis else "n:" + nd[0] + ":" + nd[1])
        dated_runs[nd[0]].append((r["season"], k))
nodob_key = {}
by_name = defaultdict(list)
for r in rows:
    if not r["birth_date"] and not r["gsis_id"]:
        by_name[norm(r["full_name"])].append((r["season"], r["team"]))
for nm, lst in by_name.items():
    lst.sort()
    run, runs = [lst[0]], []
    for it in lst[1:]:
        if it[0] - run[-1][0] <= 3: run.append(it)
        else: runs.append(run); run = [it]
    runs.append(run)
    for run in runs:
        lo, hi = run[0][0], run[-1][0]
        near = [k for y, k in dated_runs.get(nm, []) if lo - 3 <= y <= hi + 3]
        k = Counter(near).most_common(1)[0][0] if near else f"t:{nm}:{lo}"
        if not near:
            # no dated player of this name near the run: when the only one there is started more than 25 seasons before it, the
            # rows are his, listed in error, and are dropped below (the 2025 Bob Stein, Dick Capp and Ernie Koy rows)
            old = {k_ for y_, k_ in dated_runs.get(nm, [])}
            if len(old) == 1 and min(y_ for y_, _ in dated_runs[nm]) < lo - 25: k = old.pop()
        for y, t in run: nodob_key[(nm, y, t)] = k

# "NA" (nflverse's missing value) is read as missing by read_csv() above, in every field
by_esb = {r["esb_id"]: r for r in players_csv.values() if r.get("esb_id")}
# ---------------- impossible rows ----------------
# A row more than MAX_SPAN seasons after the person's first season, or for a season after his recorded death, is a source
# error (nflverse's 2025 rosters list Bob Stein, Dick Capp and Ernie Koy, players of the 1960s and 70s, as reserves). They are
# left out and logged.
MAX_SPAN = 25
def _death_years():
    out = {}
    p = os.path.join(RAW, "wiki_infobox.jsonl.gz")
    if not os.path.exists(p): return out
    import gzip, json
    for line in gzip.open(p, "rt", encoding="utf-8"):
        x = json.loads(line)
        m = re.search(r"\|\s*death_date\s*=\s*(?:\{\{[^|}]*\|\s*(?:df=\w+\|\s*|mf=\w+\|\s*)?)?[^0-9|}]*?(\d{4})", x.get("infobox") or "")
        if m and x.get("pfr"): out[x["pfr"].split("/")[-1]] = int(m[1])
    return out
DEATH = _death_years()
_first, _pfr = {}, {}
for r in rows:
    k = key_of(r); _first[k] = min(_first.get(k, 9999), r["season"])
    pf = r["pfr_id"] or (players_csv.get(r["gsis_id"]) or {}).get("pfr_id", "")
    if pf: _pfr[k] = pf
# a long career is not an error: the span rule applies only to a row more than GAP seasons after the person's previous one
# (George Blanda played 1949-1975)
GAP = 5
_seen_before = {}
REJECTED = []
_kept = []
_last = {}                  # person -> his last season kept so far (rows are taken in season order)
for r in sorted(rows, key=lambda r: r["season"]):
    k = key_of(r); d = DEATH.get(_pfr.get(k, "")); pv = _last.get(k)
    if pv == r["season"]: pv = max((s for s in _seen_before.get(k, ()) if s < r["season"]), default=None)
    why = (f"{r['season'] - _first[k]} seasons after his first ({_first[k]}), {r['season'] - pv if pv else '-'} after his previous"
           if r["season"] - _first[k] > MAX_SPAN and (pv is None or r["season"] - pv > GAP) else
           f"after his death ({d})" if d and r["season"] > d else None)
    if why: REJECTED.append((r["season"], r["team"], r["status"], r["full_name"], r["gsis_id"], k, why))
    else:
        _kept.append(r)
        if _last.get(k) != r["season"]: _seen_before.setdefault(k, set()).add(r["season"]); _last[k] = r["season"]
rows = _kept
for x in REJECTED: print("rejected roster row:", *x[:5], "-", x[6])
print(f"{len(REJECTED)} impossible roster rows left out")

P = {}
seen_team_season = set()
for r in rows:
    k = key_of(r)
    p = P.setdefault(k, {"names": Counter(), "dob": "", "seasons": set(), "teams": [], "team_seasons": defaultdict(set),
                          "pos": Counter(), "jersey": "", "jy": 0, "college": "", "pfr": "", "gsis": "", "status_cur": "", "codes": set()})
    p["names"][r["full_name"]] += 1
    p["dob"] = p["dob"] or r["birth_date"]
    p["seasons"].add(r["season"])
    tn = team_name(r["team"], r["season"])
    if tn not in p["teams"]: p["teams"].append(tn)
    p["team_seasons"][tn].add(r["season"])
    p["codes"].add((canon(r["team"]), r["season"]))
    if r["position"]: p["pos"][r["position"]] += 1
    if r["jersey_number"] not in ("", "0") and r["season"] >= p["jy"]: p["jersey"], p["jy"] = r["jersey_number"], r["season"]
    if r["college"]: p["college"] = r["college"]
    if r.get("esb_id"): p["esb"] = r["esb_id"]
    if r["pfr_id"]: p["pfr"] = r["pfr_id"]
    if r["gsis_id"]: p["gsis"] = r["gsis_id"]
    if r["season"] == CUR_SEASON and r["status"] in ("ACT", "RES", "DEV", "INA", "EXE", "PUP", "NWT", "SUS"): p["status_cur"] = r["status"]

for p in P.values():
    # a roster row without a gsis id still carries the Elias id, and players.csv files some players under it (Al-Jay Henderson)
    pc = players_csv.get(p["gsis"]) or by_esb.get(p.get("esb", "")) or players_csv.get(p.get("esb", ""))
    if pc:
        p["pfr"] = p["pfr"] or pc["pfr_id"]
        p["college"] = pc["college_name"] or p["college"]
        p["display"] = pc["display_name"]
        if pc.get("draft_year"): p["draft"] = (pc["draft_year"], pc["draft_round"], pc["draft_pick"], pc["draft_team"])
# still no college: nflverse's weekly rosters (2010 on, data-raw/weekly/) carry a college column too, often filled where the
# season rosters and players.csv say "NA"
_need = {p["gsis"]: p for p in P.values() if not p["college"] and p["gsis"]}
if _need:
    for f in sorted(glob.glob(os.path.join(RAW, "weekly", "roster_weekly_*.csv"))):
        for r in read_csv(f):
            p = _need.get(r["gsis_id"])
            if p is not None and r["college"]: p["college"] = r["college"]
print(f"{len(P)} distinct players")

# ---------------- which rostered person a room is about ----------------
def match_rooms(rooms):
    """[(room id, name, era, {team names})] -> {room id: (key in P, "") or (None, why not)}. Same name and first season always;
    then the same last season and teams, or failing that the only person left who shares a team."""
    by = defaultdict(list)
    for k, p in P.items():
        for n in {norm(n) for n in p["names"]} | {norm(p.get("display", ""))}: by[(n, min(p["seasons"]))].append(k)
    fit, out = {}, {}
    for i, name, era, teams in rooms:
        ys = [int(y) for y in re.findall(r"\d{4}", era or "")]; y0 = ys[0] if ys else None; y1 = CUR_SEASON if "present" in (era or "") else ys[-1] if ys else None
        near = [k for k in by[(norm(name), y0)] if teams & set(P[k]["teams"])]
        exact = [k for k in near if max(P[k]["seasons"]) == y1 and set(P[k]["teams"]) == teams]
        fit[i] = (exact or near, len(exact) == 1)
    sure = {v[0][0] for v in fit.values() if v[1]}
    for i, (ks, exact) in fit.items():
        left = ks if exact else [k for k in ks if k not in sure]
        out[i] = (left[0], "") if len(left) == 1 else (None, "more than one person on the rosters it could be" if left else "nobody on the rosters with its name, first season and a team")
    used = Counter(k for k, _ in out.values() if k)
    return {i: v if not v[0] or used[v[0]] == 1 else (None, "a roster entry another room also fits") for i, v in out.items()}
