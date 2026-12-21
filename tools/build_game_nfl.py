#!/usr/bin/env python3
"""Build one NFL franchise file for the bar game: data/game/nfl/<code>.json. Run from the repo root after build_entities.py and
build_stints.py:  python3 tools/build_game_nfl.py pit

Builds every franchise in FRANCHISES (all 32) with no arguments, and data/game/nfl/index.json listing them.
Reads only built files and data-raw: data/nfl.json, data/model/{stint/nfl,team,person_college,external_id}.json,
data-raw/players.csv (draft), data-raw/wiki_infobox.jsonl.gz (draft, where players.csv has none). Writes nothing else.

A player is in the file when he has a stint with the franchise in FROM (2010) or later. Per player:
  id, name, position
  team: seasons, active_weeks (2010 on; null before), numbers worn for the franchise
  colleges: [[college id or null, name], ...], with how they are ordered
  team: also roster_only_seasons, the seasons from 2010 with 1 active week or fewer
  other_teams: [[franchise id, current name, first season, last season, active_weeks, roster_only], ...] in career order;
          active_weeks counts 2010 on as the franchise's own does (null when he had no season with that team from 2010);
          roster_only is true at 1 week or fewer; every team stays listed
  awards: [{award, level, years, team_years}]; level is taken from when it was won where an award has more than one level
          (the Butkus Award); team_years are the award's seasons he spent with the franchise (null where the award is not
          for a season: a hall of fame, an all-time team, a retired number)
  awards on a Super Bowl title also carry title_status by season: active, injured reserve, practice squad, released, or
         not on roster file
  draft: year, round, pick, or undrafted; the source is the file's draft_source unless the draft carries its own
  known: the parts of a "how well known" score not stored elsewhere in the record: seasons with the team, Pro Bowls, first-
         and second-team All-Pros (position and draft are in their own fields)
  same_name: other rooms with the same name, in this file and in the league

With --pre2010 it builds data/game/nfl/<code>-pre2010.json instead: every player whose last season with the franchise was 2009
or earlier (no player is in both of a team's files), in the same per-player layout, and adds them to index.json under
"pre2010" without touching the 32 files or index.json's "franchises" list. See PRE_NOTES for what differs.
"""
import collections, csv, datetime, glob, gzip, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from award_level import level
import wiki_awards
SCHEMA = 3
FROM = 2010
FRANCHISES = {"ari": "nfl-arizona-cardinals", "atl": "nfl-atlanta-falcons", "bal": "nfl-baltimore-ravens", "buf": "nfl-buffalo-bills",
              "car": "nfl-carolina-panthers", "chi": "nfl-chicago-bears", "cin": "nfl-cincinnati-bengals", "cle": "nfl-cleveland-browns",
              "dal": "nfl-dallas-cowboys", "den": "nfl-denver-broncos", "det": "nfl-detroit-lions", "gb": "nfl-green-bay-packers",
              "hou": "nfl-houston-texans", "ind": "nfl-indianapolis-colts", "jax": "nfl-jacksonville-jaguars", "kc": "nfl-kansas-city-chiefs",
              "lv": "nfl-las-vegas-raiders", "lac": "nfl-los-angeles-chargers", "lar": "nfl-los-angeles-rams", "mia": "nfl-miami-dolphins",
              "min": "nfl-minnesota-vikings", "ne": "nfl-new-england-patriots", "no": "nfl-new-orleans-saints", "nyg": "nfl-new-york-giants",
              "nyj": "nfl-new-york-jets", "phi": "nfl-philadelphia-eagles", "pit": "nfl-pittsburgh-steelers", "sf": "nfl-san-francisco-49ers",
              "sea": "nfl-seattle-seahawks", "tb": "nfl-tampa-bay-buccaneers", "ten": "nfl-tennessee-titans", "was": "nfl-washington-commanders"}
# nflverse's weekly rosters give real week-by-week roster membership from 2010: Ben Roethlisberger, suspended for the Steelers'
# first four games of 2010, has no rows for weeks 1-4. Before 2016 the files also list a team's bye weeks (2016 on, they don't),
# so a 2010-2015 count can be one or two weeks high (the regular-season bye, a first-round playoff bye).
OTHER_WEEKS_FROM = 2010
ROSTER_ONLY = 1           # a team-season (or a stint with another team) with this many active weeks or fewer: on the roster file only
DRAFT_SOURCE = "https://github.com/nflverse/nflverse-data/releases/tag/players"
# Super Bowl champions by season (nflverse team codes, as tools/nfl_rosters.py has them) -> franchise ids
SB_CODE = {1966:"GB",1967:"GB",1968:"NYJ",1969:"KC",1970:"BAL",1971:"DAL",1972:"MIA",1973:"MIA",1974:"PIT",1975:"PIT",1976:"OAK",1977:"DAL",
 1978:"PIT",1979:"PIT",1980:"OAK",1981:"SF",1982:"WAS",1983:"RAI",1984:"SF",1985:"CHI",1986:"NYG",1987:"WAS",1988:"SF",1989:"SF",1990:"NYG",
 1991:"WAS",1992:"DAL",1993:"DAL",1994:"SF",1995:"DAL",1996:"GB",1997:"DEN",1998:"DEN",1999:"STL",2000:"BAL",2001:"NE",2002:"TB",2003:"NE",
 2004:"NE",2005:"PIT",2006:"IND",2007:"NYG",2008:"PIT",2009:"NO",2010:"GB",2011:"NYG",2012:"BLT",2013:"SEA",2014:"NE",2015:"DEN",2016:"NE",
 2017:"PHI",2018:"NE",2019:"KC",2020:"TB",2021:"LA",2022:"KC",2023:"KC",2024:"PHI",2025:"SEA"}
CODE_FID = {"GB": "nfl-green-bay-packers", "NYJ": "nfl-new-york-jets", "KC": "nfl-kansas-city-chiefs", "DAL": "nfl-dallas-cowboys",
            "MIA": "nfl-miami-dolphins", "PIT": "nfl-pittsburgh-steelers", "OAK": "nfl-las-vegas-raiders", "RAI": "nfl-las-vegas-raiders",
            "SF": "nfl-san-francisco-49ers", "WAS": "nfl-washington-commanders", "CHI": "nfl-chicago-bears", "NYG": "nfl-new-york-giants",
            "DEN": "nfl-denver-broncos", "STL": "nfl-los-angeles-rams", "LA": "nfl-los-angeles-rams", "NE": "nfl-new-england-patriots",
            "TB": "nfl-tampa-bay-buccaneers", "IND": "nfl-indianapolis-colts", "NO": "nfl-new-orleans-saints", "BLT": "nfl-baltimore-ravens",
            "SEA": "nfl-seattle-seahawks", "PHI": "nfl-philadelphia-eagles"}
RAW_CODES = {"BLT": {"BAL", "BLT"}, "LA": {"LA", "LAR"}}   # the raw files' codes where they differ from SB_CODE's
def sb_fid(y): c = SB_CODE[y]; return "nfl-indianapolis-colts" if c == "BAL" and y < 1984 else ("nfl-baltimore-ravens" if c == "BAL" else CODE_FID[c])
RESERVE = {"RES", "PUP", "RSN", "NWT", "EXE", "SUS", "RSR"}   # on a reserve list: counted as "injured reserve" (see notes.title_status)
_RAW_SB = None
def raw_sb_status():
    """-> {(gsis id, season): set of statuses} on each Super Bowl champion's season and weekly roster files. The stints leave out
    players who were only on the practice squad, so their titles are looked up here."""
    global _RAW_SB
    if _RAW_SB is None:
        _RAW_SB = collections.defaultdict(set)
        for y, c in SB_CODE.items():
            codes = RAW_CODES.get(c, {c}) if not (c == "BAL" and y < 1984) else {"BAL"}
            for f in (os.path.join(ROOT, "data-raw", "sr", f"{y}.csv"), os.path.join(ROOT, "data-raw", "weekly", f"roster_weekly_{y}.csv")):
                if not os.path.exists(f): continue
                for x in read_csv(f):
                    if x["team"] in codes and x["gsis_id"]: _RAW_SB[(x["gsis_id"], y)].add(x["status"])
    return _RAW_SB
TITLE_STATUS = collections.Counter()
# ---- pre-2010 files ----
PRE_TO = FROM - 1
# The wartime merged teams: their rosters are a club of their own in the stints. Each parent franchise's pre-2010 file holds them.
MERGED = {"football-steagles": ("Phil-Pitt Steagles", 1943, ("nfl-philadelphia-eagles", "nfl-pittsburgh-steelers")),
          "football-card-pitt": ("Card-Pitt", 1944, ("nfl-arizona-cardinals", "nfl-pittsburgh-steelers"))}
def own_teams(fid): return {fid} | {m for m, (_, _, par) in MERGED.items() if fid in par}
# League titles before the Super Bowl era, and the AFL's and AAFC's: the champion is the franchise most of the title's holders
# were with that season (checked against the record for every season: 1920 Akron Pros ... 1969 Minnesota Vikings).
OLD_TITLES = ("NFL Championship", "AFL Championship", "AAFC Championship")
AFTER = "after playing career"
PRE_STATS = collections.Counter()
_RAW = {}
def raw_index():
    """-> ({gsis id: last season on any roster file}, {(gsis id, season): {(team code, status)}}) from data-raw/sr."""
    if not _RAW:
        last, by = {}, collections.defaultdict(set)
        for f in sorted(glob.glob(os.path.join(ROOT, "data-raw", "sr", "*.csv"))):
            for x in read_csv(f):
                g = x["gsis_id"]
                if not g: continue
                y = int(x["season"]); last[g] = max(last.get(g, 0), y); by[(g, y)].add((x["team"], x["status"]))
        _RAW["last"], _RAW["by"] = last, by
    return _RAW["last"], _RAW["by"]
# An award given at more than one level under one name: the level is the one the player was at when he won it. The Butkus
# Award has gone to a college, a pro and a high-school linebacker each year since 2008 (T.J. Watt's 2020 one is the NFL's).
BY_WHEN = {"Butkus Award": ("college", "pro")}
NOT_SEASON = re.compile(r"Hall of Fame|Hall of Honor|All-Time|Anniversary|retired|Ring of Honor|Legends", re.I)
CREDIT = ("Rosters, jersey numbers, roster status and weeks: nflverse (nflverse-data), CC BY 4.0, https://github.com/nflverse/nflverse-data. "
          "Awards, colleges and team names: Wikipedia (CC BY-SA 4.0) and Wikidata (CC0).")

def read_csv(path):
    """A raw nflverse file, with "NA" (its missing value) read as missing, as tools/nfl_rosters.py reads them."""
    return [{k: ("" if v == "NA" else v) for k, v in r.items()} for r in csv.DictReader(open(path, encoding="utf-8"))]
def rj(*p): return json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))
def years(s):
    out = []
    for part in (s or "").split(","):
        m = re.fullmatch(r"\s*(\d{4})\s*(?:[–-]\s*(\d{4}))?\s*", part)
        if m: out += list(range(int(m[1]), int(m[2] or m[1]) + 1))
    return out
def norm(n):
    """A name as people would say it: no suffix, no punctuation, lower case."""
    return " ".join(re.sub(r"[^a-z ]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", n.lower().replace("-", " "))).split())

LEVEL_FIXED = collections.Counter()

def title_status(p, y, st, g):
    fid = sb_fid(y)
    mine = [x for x in st if x[0] == fid and x[1] == y]
    raw = raw_sb_status().get((g, y), set()) if g else set()
    stat = set().union(*[set(x[2]) for x in mine]) if mine else set()
    wk = [x[4] for x in mine if x[4] is not None]
    if mine and ((wk and sum(wk) > 0) or (not wk and stat & {"ACT", "INA"})): s = "active"
    elif (stat | raw) & RESERVE: s = "injured reserve"
    elif "DEV" in stat | raw: s = "practice squad"
    elif mine and stat & {"ACT", "INA"}: s = "active"            # on the active roster with no game week counted (a bye-week stint)
    elif stat | raw: s = "released"     # on the files only as cut, traded, retired or a free agent: never active, reserve or practice squad
    else: s = "not on roster file"
    TITLE_STATUS[s] += 1
    return s

# A player's own career lines, from his Wikipedia article's infobox: the teams he played for (pastteams/teams) and the jobs he
# held as a coach or executive (pastcoaching/pastexec), each with its seasons. A title the roster files would call "after
# playing career" is checked against them (see title_status_pre).
UNSETTLED = "unsettled"
CAREER_SOURCE = "data-raw/wiki_infobox.jsonl.gz"
_CAREER = {}
PLAY_KEYS, WORK_KEYS = ("pastteams", "teams"), ("pastcoaching", "pastexec", "pastcoach", "coachteams", "pastadmin")
def career_years(s):
    s = re.sub(r"\{\{\s*(?:NFL|AFL|AAFC|nfly)[^|}]*\|(\d{4})\|(\d{4})\s*\}\}", r"\1–\2", s, flags=re.I)
    s = re.sub(r"\{\{\s*(?:NFL|AFL|AAFC|nfly)[^|}]*\|(\d{4})[^}]*\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\[\[[^|\]]*\|(\d{4})\]\]", r"\1", s)
    return [(int(a), int(a) if not b else (9999 if b == "present" else int(b))) for a, b in re.findall(r"(\d{4})\s*(?:[–−-]\s*(\d{4}|present))?", s)]
def career():
    """-> ({article title: {"play": [(franchise id or None, first, last, starred)], "work": [(first, last)]}}, {pfr id: article title})."""
    if not _CAREER:
        team_of = json.load(open(os.path.join(ROOT, "data-raw", "entities", "article_team.json"), encoding="utf-8"))["nfl"]
        by_title, by_pfr = {}, {}
        for line in gzip.open(os.path.join(ROOT, CAREER_SOURCE), "rt", encoding="utf-8"):
            r = json.loads(line); ib = r.get("infobox") or ""
            sec, cur = {}, None
            for ln in ib.splitlines():
                m = re.match(r"\s*\|\s*([a-z_]+)\s*=(.*)", ln)
                if m: cur = m[1]; sec[cur] = m[2]
                elif cur: sec[cur] += "\n" + ln
            c = {"play": [], "work": []}
            for k in PLAY_KEYS + WORK_KEYS:
                for item in re.split(r"\n\s*\*|<br\s*/?>\s*\*|^\s*\*", sec.get(k, "")):
                    if not item.strip(): continue
                    lk = re.search(r"\[\[([^|\]]+)", item); starred = bool(re.search(r"\)\s*\*", item))
                    for a, b in career_years(item):
                        if k in PLAY_KEYS: c["play"].append((team_of.get(lk[1].strip()) if lk else None, a, b, starred))
                        else: c["work"].append((a, b))
            by_title[r["title"]] = c
            if r.get("pfr"): by_pfr.setdefault(r["pfr"].split("/")[-1], r["title"])
        _CAREER["t"], _CAREER["p"] = by_title, by_pfr
        _CAREER["checked"] = datetime.date.fromtimestamp(os.path.getmtime(os.path.join(ROOT, CAREER_SOURCE))).isoformat()
    return _CAREER["t"], _CAREER["p"]
def career_test(article, cf, y):
    """"player": a line with the champion franchise (not a practice-squad or offseason line, starred on Wikipedia) covers the
    season and no coaching or executive line does; "coach": a coaching or executive line covers it; "both"; None: no line does."""
    c = career()[0].get(article) if article else None
    if not c: return None
    play = bool(cf) and any(t == cf and a <= y <= b and not st for t, a, b, st in c["play"]); work = any(a <= y <= b for a, b in c["work"])
    return "both" if play and work else "player" if play else "coach" if work else None
CAREER_STATS = collections.Counter()

def title_status_pre(y, mine_y, raw, last):
    """The pre-2010 files' title_status: as title_status() (one season's stints with the champion, and what the champion's roster
    files say), and a title from a season after his last one on any roster is a coach's or executive's: "after playing career"."""
    stat = set().union(*[set(x[2]) for x in mine_y]) if mine_y else set()
    wk = [x[4] for x in mine_y if x[4] is not None]
    if mine_y and ((wk and sum(wk) > 0) or (not wk and stat & {"ACT", "INA"})): s = "active"
    elif (stat | raw) & RESERVE: s = "injured reserve"
    elif "DEV" in stat | raw: s = "practice squad"
    elif mine_y and stat & {"ACT", "INA"}: s = "active"
    elif stat | raw: s = "released"
    elif last is not None and y > last: s = AFTER
    else: s = "not on roster file"
    return s
_TN = {}
def raw_codes(fid, y, TEAM, NAMES):
    """The roster files' team codes for a franchise in a season (nflverse's codes change: BLT/BAL, LA/RAM/STL/SL ...)."""
    if not _TN:
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()): import nfl_rosters
        _TN["f"] = nfl_rosters.team_name
        _TN["codes"] = collections.defaultdict(set)
        for f in glob.glob(os.path.join(ROOT, "data-raw", "sr", "*.csv")):
            yy = int(os.path.basename(f)[:4])
            if yy >= FROM: continue
            for x in read_csv(f): _TN["codes"][yy].add(x["team"])
    out = set()
    for c in _TN["codes"][y]:
        n = _TN["f"](c, y)
        if NAMES.get(n) == fid or any(nm == n and a <= y <= (z if z is not None else 9999) for nm, a, z in TEAM[fid].get("names") or []): out.add(c)
    return out

def build(code, pre=False):
    fid = FRANCHISES[code]
    own = own_teams(fid) if pre else {fid}
    D = rj("data", "nfl.json"); S = rj("data", "model", "stint", "nfl.json"); TEAM = rj("data", "model", "team.json")
    PC = rj("data", "model", "person_college.json"); EXT = rj("data", "model", "external_id.json")["person"]
    row = {r[0]: r for r in D["rows"]}
    # featured rooms live in index.html; same shape here. They carry no position: nflverse's players table gives it.
    A = next(json.loads(l[10:].rstrip().rstrip(";")) for l in open(os.path.join(ROOT, "index.html"), encoding="utf-8") if l.startswith("const A = "))
    aw_idx = {tuple(a[:3]): i for i, a in enumerate(D["awards"])}
    for a in A:
        if a["sport"] != "Football" or a["id"] in row: continue
        awl = []
        for w in a.get("awards", []):
            t = (w["n"], w.get("k", ""), w.get("c", ""))
            if t not in aw_idx: aw_idx[t] = len(D["awards"]); D["awards"].append(list(t))
            awl.append([aw_idx[t], w.get("y", ""), w.get("x", 0)])
        row[a["id"]] = [a["id"], a["name"], None, None, None, None, None, None, None, [], a["era"], a.get("jersey"), awl]
    cur = {t: next((n for n, a, z in reversed(v.get("names") or []) if z is None), v["name"]) for t, v in TEAM.items()}
    team_of = {ts: re.match(r"(.+)-(\d{4})$", ts).groups() for ts in S["team_seasons"]}
    by_person = collections.defaultdict(list)          # person -> [(team, year, statuses, jerseys, active_weeks)]
    for r in S["rows"]:
        t, y = team_of[S["team_seasons"][r[1]]]; by_person[S["people"][r[0]]].append((t, int(y), r[4], r[5], r[6]))
    ids = sorted(p for p, st in by_person.items() if any(t == fid and y >= FROM for t, y, *_ in st))
    if pre:
        ids_2010 = ids
        ids = sorted(p for p, st in by_person.items() if any(t in own for t, *_ in st) and not any(t == fid and y >= FROM for t, y, *_ in st))
        missing = [p for p in ids if p not in row]
        if missing: PRE_STATS["stint people with no room (left out)"] += len(missing); ids = [p for p in ids if p in row]

    # draft: nflverse's players table by Pro Football Reference id, else the player's own infobox
    pcsv = {r["pfr_id"]: r for r in read_csv(os.path.join(ROOT, "data-raw", "players.csv")) if r["pfr_id"]}
    pfr = {p: EXT.get(p, {}).get("pro_football_reference") for p in ids}
    # a room with no Pro Football Reference id (the featured rooms): the one players-table row with its name and first season
    by_name = collections.defaultdict(list)
    for r in pcsv.values():
        if r["rookie_season"].isdigit(): by_name[(norm(r["display_name"]), int(r["rookie_season"]))].append(r)
    for p in ids:
        if not pfr[p]:
            c = by_name.get((norm(row[p][1]), min(y for _, y, *_ in by_person[p])), [])
            if len(c) == 1: pfr[p] = c[0]["pfr_id"]
    for p in ids:
        if row[p][2] is None and (pfr[p] or "") in pcsv: row[p][2] = pcsv[pfr[p]]["position"]
    draft = {}
    for p in ids:
        r = pcsv.get(pfr[p] or "")
        if r and r["draft_round"] not in ("", "NA"):
            draft[p] = {"year": int(r["draft_year"]), "round": int(r["draft_round"]), "pick": int(r["draft_pick"]) if r["draft_pick"].isdigit() else None}
        elif r and r["rookie_season"].isdigit() and int(r["rookie_season"]) >= 1936:      # the draft began in 1936
            draft[p] = {"undrafted": True}
    need = {pfr[p]: p for p in ids if p not in draft and pfr[p]}
    wp = os.path.join(ROOT, "data-raw", "wiki_infobox.jsonl.gz")
    if need and os.path.exists(wp):
        import wiki_awards
        for line in gzip.open(wp, "rt", encoding="utf-8"):
            r = json.loads(line)
            if r.get("pfr") in need and r.get("infobox"):
                d = wiki_awards.parse(r["infobox"]).get("draft")
                if d and d[1]: draft[need[r["pfr"]]] = {"year": d[0], "round": d[1], "pick": d[2], "source": "https://en.wikipedia.org/wiki/" + (EXT.get(need[r["pfr"]], {}).get("wikipedia") or "").replace(" ", "_")}

    league_names = collections.defaultdict(list)
    for r in row.values(): league_names[norm(r[1])].append(r[0])
    file_names = collections.defaultdict(list)
    for p in ids: file_names[norm(row[p][1])].append(p)
    if pre:
        team_file_names = collections.defaultdict(list)
        for p in ids_2010:
            if p in row: team_file_names[norm(row[p][1])].append(p)
        NAMES_T = rj("data", "model", "names.json")["team"]["nfl"]
        last_raw, raw_by = raw_index()
        champ = collections.defaultdict(collections.Counter)      # (title, season) -> franchise -> holders with a stint there
        for k, r_ in row.items():
            for a in r_[12]:
                n_ = D["awards"][a[0]][0]
                if n_ in OLD_TITLES:
                    for y in years(a[1]):
                        for t, yy, *_ in by_person.get(k, ()):
                            if yy == y: champ[(n_, y)][t] += 1
        champ = {k: c.most_common(1)[0][0] for k, c in champ.items()}

    gsis = {pfr[p]: None for p in ids if pfr[p]}
    for r_ in pcsv.values():
        if r_["pfr_id"] in gsis: gsis[r_["pfr_id"]] = r_["gsis_id"] or None
    players = []
    for p in ids:
        r = row[p]; st = sorted(by_person[p], key=lambda x: (x[1], x[0]))
        mine = [x for x in st if x[0] in own]
        seasons = sorted({x[1] for x in mine})
        aw_known = [x[4] for x in mine if x[1] >= FROM]
        if pre:
            nums = sorted({j for x in mine for j in x[3] if j is not None and (j > 0 or x[1] >= 2023)})
            team = {"seasons": seasons, "active_weeks": None, "active_weeks_by_season": None, "numbers": nums or None,
                    "status_by_season": {str(x[1]): x[2] for x in mine}, "roster_only_seasons": None,
                    "merged_seasons": {str(x[1]): MERGED[x[0]][0] for x in mine if x[0] in MERGED} or None}
        else: team = {"seasons": seasons, "active_weeks": sum(a or 0 for a in aw_known) if aw_known else None,
                "active_weeks_by_season": {str(x[1]): x[4] for x in mine if x[1] >= FROM},
                "numbers": sorted({j for x in mine for j in x[3]}),
                "status_by_season": {str(x[1]): x[2] for x in mine},
                "roster_only_seasons": [x[1] for x in mine if x[1] >= FROM and x[4] is not None and x[4] <= ROSTER_ONLY]}
        other = collections.OrderedDict()
        for t, y, _s, _j, wk in st:
            if t in own: continue
            o = other.setdefault(t, [t, cur.get(t, t), y, y, None, None]); o[3] = max(o[3], y)
            if y >= OTHER_WEEKS_FROM: o[4] = (o[4] or 0) + (wk or 0)
        for o in other.values(): o[5] = o[4] is not None and o[4] <= ROSTER_ONLY
        awards = []
        first = min(y for _, y, *_ in st)
        for a in r[12]:
            name, kind, shelf = D["awards"][a[0]][:3]; ys = years(a[1]); lv = level(name, "nfl") or "other"
            if name == "AFL Championship": name = wiki_awards.afl_league("", ys)      # a title of an earlier AFL is its own award
            parts = [(lv, ys)]
            if name in BY_WHEN and ys:
                lo, hi = BY_WHEN[name]
                parts = [(l, y_) for l, y_ in ((lo, [y for y in ys if y < first]), (hi, [y for y in ys if y >= first])) if y_]
                if any(l != lv for l, _ in parts): LEVEL_FIXED[name] += sum(len(y_) for l, y_ in parts if l != lv)
            for lv, ys in parts:
                if NOT_SEASON.search(name) or not ys: sy = None
                elif lv in ("pro", "other"): sy = [y for y in ys if y in seasons]     # "other": no level known (PFWA All-Rookie Team)
                else: sy = []
                w = {"award": name, "level": lv, "years": ys, "team_years": sy}
                if pre and (name == "Super Bowl Champion" or name in OLD_TITLES):
                    g = gsis.get(pfr[p] or ""); last = max(y_ for _, y_, *_ in st); ts = {}
                    for y in ys:
                        cf = sb_fid(y) if name == "Super Bowl Champion" else champ.get((name, y))
                        if name == "Super Bowl Champion": codes = RAW_CODES.get(SB_CODE[y], {SB_CODE[y]}) if not (SB_CODE[y] == "BAL" and y < 1984) else {"BAL"}
                        else: codes = raw_codes(cf, y, TEAM, NAMES_T) if cf else set()
                        raw = {s_ for c_, s_ in raw_by.get((g, y), ()) if c_ in codes} if g else set()
                        ts[str(y)] = title_status_pre(y, [x for x in st if x[0] == cf and x[1] == y], raw, last)
                        if ts[str(y)] == AFTER:
                            art = EXT.get(p, {}).get("wikipedia") or career()[1].get(pfr[p] or "")
                            ct = career_test(art, cf, y)
                            # his own career line has him playing for the champion that season: a roster-file gap, not a coach's title
                            if ct == "player": ts[str(y)] = "not on roster file"
                            # one season after his last on the roster files, and no line says what he was doing: can't be settled
                            elif ct is None and y == last + 1: ts[str(y)] = UNSETTLED
                            CAREER_STATS[(ct or "no line", "next season" if y == last + 1 else "later", ts[str(y)])] += 1
                        PRE_STATS[(name, ts[str(y)])] += 1
                    w["title_status"] = ts
                elif name == "Super Bowl Champion": w["title_status"] = {str(y): title_status(p, y, st, gsis.get(pfr[p] or "")) for y in ys}
                awards.append(w)
        def count(n): return sum(len(w["years"]) or 1 for w in awards if w["award"] == n)
        dr = draft.get(p)
        # the parts of a "how well known" score that aren't stored elsewhere in the record (position and draft are)
        known = {"seasons_with_team": len(seasons), "pro_bowls": count("Pro Bowl"), "first_team_all_pro": count("First-team All-Pro"),
                 "second_team_all_pro": count("Second-team All-Pro")}
        pc = PC.get(p)
        same_file = [x for x in file_names[norm(r[1])] if x != p]; same_league = [x for x in league_names[norm(r[1])] if x != p]
        if pre:
            same_team = team_file_names.get(norm(r[1]), [])
            sn = {"in_file": same_file, "in_team_2010_file": same_team, "in_league": same_league} if same_league or same_file or same_team else None
        players.append({"id": p, "name": r[1], "position": r[2], "team": team,
                        "colleges": pc["colleges"] if pc else (None if pre else []), "colleges_order": pc.get("order", "none") if pc else None, "no_college": bool(pc and pc.get("none")),
                        "other_teams": list(other.values()), "awards": awards, "draft": dr, "known": known,
                        "same_name": (sn if pre else {"in_file": same_file, "in_league": same_league} if same_league or same_file else None),
                        "ids": EXT.get(p) or ({"pro_football_reference": pfr[p]} if pfr[p] else (None if pre else {}))})
    if pre: return pre_doc(code, fid, cur, S, TEAM, players)
    return {"schema": SCHEMA, "built": datetime.date.today().isoformat(), "franchise": fid, "name": cur[fid], "from": FROM,
            "credit": CREDIT, "draft_source": DRAFT_SOURCE,
            "sources": {"rosters": "https://github.com/nflverse/nflverse-data/releases/tag/rosters", "weekly_rosters": "https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters",
                        "players": "https://github.com/nflverse/nflverse-data/releases/tag/players", "wikipedia": "https://en.wikipedia.org/", "wikidata": "https://www.wikidata.org/"},
            "checked": {"stints": S["checked"], "teams": TEAM[fid]["checked"]},
            "notes": {"active_weeks": S["active_weeks"], "numbers": f"jersey numbers are in the rosters from {S['jerseys_from']} on",
                      "team_years": "the award's seasons he spent with the franchise (any part of the season); null for awards that are not for a season",
                      "other_teams": "[franchise id, current name, first season, last season, active_weeks, roster_only]; active_weeks "
                                     f"counts seasons from {OTHER_WEEKS_FROM} on, as the franchise's own count does, and is null when he had no "
                                     f"season with that team from {OTHER_WEEKS_FROM}; roster_only is true when active_weeks is {ROSTER_ONLY} or "
                                     "fewer (null when unknown); every team is kept",
                      "weeks_before_2016": "nflverse's 2010-2015 weekly files also list a team's bye weeks, so a count for those seasons can "
                                           "be one or two weeks high (the regular-season bye, a first-round playoff bye); from 2016 byes are not listed",
                      "roster_only_seasons": f"seasons from {FROM} with the franchise in which he had {ROSTER_ONLY} active week or fewer",
                      "title_status": "for each Super Bowl title, where the player was on the champion's roster files that season: "
                                      "active (active for a game; before 2010, on the active roster), injured reserve (any reserve list: "
                                      "injured reserve, PUP, non-football injury, suspended and the like), practice squad, released (on the files "
                                      "that season only as cut, traded, retired or a free agent), or not on roster file (the title comes "
                                      "from his own Wikipedia page or another source, not the rosters). Nothing about who gets a title has "
                                      "changed: this only says where each one stands",
                      "draft": f"from nflverse's players table ({DRAFT_SOURCE}, top-level draft_source) unless the draft has its own "
                               "source link (the player's Wikipedia page)",
                      "years": "every award and title is dated by its season: a Super Bowl or a college national title won in a January "
                               "game carries the year the season began (Super Bowl XLIII: 2008; the 2015 College Football Playoff "
                               "championship: 2014). The title game's own MVP awards keep the year of the game",
                      "level": "school, youth, college, pro (the NFL, the AFL, the AAFC) or other; an award given at more than one level "
                               "takes the level of when he won it (Butkus Award: college before his first NFL season, pro from it)",
                      "status_codes": S["status_codes"]},
            "players": players}

def names_by_year(fid, TEAM):
    """[[name, first season, last season or null], ...] as the franchise's team record has them, with the wartime merged teams."""
    ns = [list(x) for x in TEAM[fid].get("names") or []]
    for m, (n, y, par) in MERGED.items():
        if fid in par and not any(x[0] == n and x[1] <= y <= (x[2] if x[2] is not None else 9999) for x in ns): ns.append([n, y, y])
    return sorted(ns, key=lambda x: x[1])

# Franchise rules: how the roster files' teams are counted. "all" goes in every pre-2010 file; the rest in that franchise's.
RULES = {
    "all": "A player is in the franchise's file when the roster files put him on one of its seasons. Seasons are the franchise's "
           "own as the NFL counts them, under whatever name it had then (names_by_year). Clubs that folded or moved out of the NFL's "
           "line (the 1920s clubs, the AAFC's Dons, Yankees, Rockets/Hornets, Bisons/Bills and 1947-1950 Baltimore Colts, the 1952 "
           "Dallas Texans, the 1949-1951 Bulldogs/Yanks) belong to no file; a player who was with one has it in other_teams",
    "nfl-philadelphia-eagles": "The 1943 Phil-Pitt Steagles (the Eagles and Steelers merged for one season) are in this file and in the Steelers' "
                               "pre-2010 file: team.merged_seasons marks the season",
    "nfl-pittsburgh-steelers": "The 1943 Phil-Pitt Steagles (with the Eagles) and the 1944 Card-Pitt (with the Chicago Cardinals) are in this file "
                               "and in the other parent's pre-2010 file: team.merged_seasons marks the season",
    "nfl-arizona-cardinals": "The 1944 Card-Pitt (the Chicago Cardinals and the Steelers merged for one season) is in this file and in the Steelers' "
                             "pre-2010 file: team.merged_seasons marks the season. The roster files call the 1920 and 1921 club the Chicago Cardinals; "
                             "its team record names it the Racine (Street) Cardinals until 1921 (names_by_year)",
    "nfl-cleveland-browns": "The Browns' seasons 1946-1995 (the AAFC's 1946-1949 included) are this franchise's, as the NFL counts them: the 1996 "
                            "move to Baltimore started a new club, the Ravens, which has no season before 1996. There was no Browns team 1996-1998",
    "nfl-baltimore-ravens": "The Ravens begin in 1996. The Cleveland Browns' 1946-1995 seasons stay with the Browns, as the NFL counts them, and "
                            "the 1953-1983 Baltimore Colts are the Indianapolis Colts' (so no one is in this pre-2010 file before 1996)",
    "nfl-indianapolis-colts": "The 1953-1983 Baltimore Colts are this franchise's. The 1947-1950 Baltimore Colts (AAFC, then one NFL season) were "
                              "another club and are in no file",
    "nfl-kansas-city-chiefs": "The 1960-1962 Dallas Texans (AFL) are this franchise's. The 1952 NFL Dallas Texans were another club and are in no file",
    "nfl-buffalo-bills": "From 1960 (AFL). The 1946-1949 AAFC Buffalo Bisons/Bills and the 1920s Buffalo All-Americans/Bisons/Rangers were other "
                         "clubs and are in no file",
    "nfl-san-francisco-49ers": "The AAFC seasons 1946-1949 are this franchise's",
    "nfl-detroit-lions": "The 1930-1933 Portsmouth Spartans are this franchise's. The roster files' Detroit clubs of 1920-1928 (Heralds, Tigers, "
                         "Panthers, Wolverines) have no team id, so their rosters are in no file",
    "nfl-los-angeles-rams": "The 1937-1945 Cleveland Rams are this franchise's (no 1943 season). The roster files use LA, RAM, STL and SL for it",
    "nfl-new-york-jets": "The roster files call the 1960-1962 club the New York Titans; its team record, Titans of New York (names_by_year)",
    "nfl-tennessee-titans": "The 1960-1996 Houston Oilers and 1997-1998 Tennessee Oilers are this franchise's",
    "nfl-chicago-bears": "The 1920 Decatur Staleys and 1921 Chicago Staleys are this franchise's",
    "nfl-washington-commanders": "The 1932 Boston Braves and 1933-1936 Boston Redskins are this franchise's",
    "nfl-new-york-giants": "From 1925. The 1921 New York (Brickley) Giants were another club and are in no file",
    "nfl-green-bay-packers": "The roster files start the Packers in 1921, their first league season",
}
LIMITS = ("What these files can't say. Jersey numbers are unreliable before 1996: the roster files have almost none before then, "
          "and a number is given only where the roster file has a real one (a 0 before 2023 is a placeholder and is left out; numbers "
          "is null when none is known). There are no active weeks before 2010 (active_weeks, active_weeks_by_season and "
          "roster_only_seasons are null). Players cut in the middle of a season are often missing: the season rosters list who was "
          "on the team at one point, mostly the end of the season. Positions and colleges are thinner the older the player")
PRE_NOTES = {"file": f"every player whose last season with the franchise was {PRE_TO} or earlier; a player with a season with it from "
                     f"{FROM} is in the franchise's main file instead, never in both. Same per-player layout as the main files",
             "limits": LIMITS,
             "team": "seasons and status_by_season as in the main files; active_weeks, active_weeks_by_season and roster_only_seasons are null "
                     "(no weekly rosters before 2010); numbers is null when no real number is known; merged_seasons maps a season with a "
                     "wartime merged team to its name (null when none)",
             "title_status": "for each Super Bowl, NFL, AFL or AAFC title, where the player was on the champion's roster files that season: "
                             "active (on the active roster), injured reserve (any reserve list), practice squad, released, after playing career "
                             "(a title from a season after his last on any roster file: a coach's or executive's), not on roster file, or unsettled. "
                             "A title after his last roster season is checked against his own Wikipedia infobox career lines (sources.career_lines): "
                             "a playing line with the champion that season (not a starred practice-squad or offseason line), and no coaching or "
                             "executive line, makes it not on roster file; with no line for the season at all, a title one season after his last "
                             "is unsettled and a later one stays after playing career. "
                             "The champion of an NFL, AFL or AAFC title is the franchise most of its holders were with that season",
             "null": "a field that can't be filled is null, never left out (position, colleges, numbers, draft, ids ...)",
             "same_name": "in_file: this file; in_team_2010_file: the franchise's main file; in_league: any NFL room",
             "names_by_year": "the franchise's names by season, so a 1980 player shows as a Houston Oiler: [name, first season, last season "
                              "or null]"}

def pre_doc(code, fid, cur, S, TEAM, players):
    notes = dict(PRE_NOTES); notes["franchise_rules"] = [RULES["all"]] + ([RULES[fid]] if fid in RULES else [])
    notes["status_codes"] = S["status_codes"]
    return {"schema": SCHEMA, "built": datetime.date.today().isoformat(), "file_kind": "pre2010", "franchise": fid, "name": cur[fid],
            "to": PRE_TO, "names_by_year": names_by_year(fid, TEAM), "credit": CREDIT, "draft_source": DRAFT_SOURCE,
            "sources": {"rosters": "https://github.com/nflverse/nflverse-data/releases/tag/rosters",
                        "players": "https://github.com/nflverse/nflverse-data/releases/tag/players", "wikipedia": "https://en.wikipedia.org/", "wikidata": "https://www.wikidata.org/",
                        "career_lines": "the player's own Wikipedia article (ids.wikipedia), its infobox pastteams/teams and pastcoaching/pastexec lines"},
            "checked": {"stints": S["checked"], "teams": TEAM[fid]["checked"], "career_lines": career()[0] and _CAREER["checked"]}, "notes": notes, "players": players}

def write_pre(codes):
    outdir = os.path.join(ROOT, "data", "game", "nfl"); TEAM = rj("data", "model", "team.json")
    for c in codes:
        doc = build(c, pre=True); out = os.path.join(outdir, c + "-pre2010.json")
        open(out, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
        print(f"{out}: {len(doc['players'])} players, {os.path.getsize(out):,} bytes")
    ip = os.path.join(outdir, "index.json"); idx = json.load(open(ip, encoding="utf-8"))
    pre, nby, shadow = [], {}, {}
    for c, fid in FRANCHISES.items():
        f = os.path.join(outdir, c + "-pre2010.json")
        if not os.path.exists(f): continue
        d = json.load(open(f, encoding="utf-8")); main = json.load(open(os.path.join(outdir, c + ".json"), encoding="utf-8"))
        pre.append({"id": fid, "code": c, "name": d["name"], "file": c + "-pre2010.json", "players": len(d["players"]), "bytes": os.path.getsize(f)})
        nby[fid] = d["names_by_year"]
        m = collections.defaultdict(list)
        for p in main["players"]: m[norm(p["name"])].append(p["id"])
        sh = collections.defaultdict(lambda: {"name": None, "pre2010": [], "from2010": []})
        for p in d["players"]:
            if norm(p["name"]) in m:
                e = sh[norm(p["name"])]; e["name"] = e["name"] or p["name"]; e["pre2010"].append(p["id"]); e["from2010"] = m[norm(p["name"])]
        shadow[fid] = sorted(sh.values(), key=lambda e: e["name"])
    idx["pre2010"] = {"built": datetime.date.today().isoformat(), "to": PRE_TO, "files": pre,
                      "names_by_year": nby,
                      "names_by_year_note": "the franchise's names by season, for the main files too (they carry only the current name)",
                      "shadowed_names": shadow,
                      "shadowed_names_note": "names (as said, without Jr./III) of players in the pre-2010 file that a player in the main file also has"}
    open(ip, "w", encoding="utf-8").write(json.dumps(idx, ensure_ascii=False, separators=(",", ":")))
    print("career-line test:", {" / ".join(k): v for k, v in sorted(CAREER_STATS.items())})
    print("pre-2010:", {k if isinstance(k, str) else " / ".join(k): v for k, v in sorted(PRE_STATS.items(), key=str)})

if __name__ == "__main__" and "--pre2010" in sys.argv:
    cs = [a for a in sys.argv[1:] if a != "--pre2010"] or list(FRANCHISES)
    for c in cs:
        if c not in FRANCHISES: sys.exit(f"{c}: not a franchise code")
    write_pre(cs); sys.exit(0)

if __name__ == "__main__":
    codes = sys.argv[1:] or list(FRANCHISES)
    outdir = os.path.join(ROOT, "data", "game", "nfl"); os.makedirs(outdir, exist_ok=True)
    for c in codes:
        if c not in FRANCHISES: sys.exit(f"{c}: not a franchise code ({', '.join(FRANCHISES)})")
        doc = build(c); out = os.path.join(outdir, c + ".json")
        open(out, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
        print(f"{out}: {len(doc['players'])} players, {os.path.getsize(out):,} bytes")
    idx = []
    for c, fid in FRANCHISES.items():
        f = os.path.join(outdir, c + ".json")
        if not os.path.exists(f): continue
        d = json.load(open(f, encoding="utf-8"))
        idx.append({"id": fid, "code": c, "name": d["name"], "file": c + ".json", "players": len(d["players"]), "bytes": os.path.getsize(f)})
    open(os.path.join(outdir, "index.json"), "w", encoding="utf-8").write(json.dumps(
        {"schema": SCHEMA, "built": datetime.date.today().isoformat(), "from": FROM, "franchises": idx}, ensure_ascii=False, separators=(",", ":")))
    print("award levels taken from when they were won:", dict(LEVEL_FIXED))
    print("Super Bowl title status (counted once per file a player is in):", dict(TITLE_STATUS))
