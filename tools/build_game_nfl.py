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
"""
import collections, csv, datetime, gzip, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from award_level import level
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
                for x in csv.DictReader(open(f, encoding="utf-8")):
                    if x["team"] in codes and x["gsis_id"]: _RAW_SB[(x["gsis_id"], y)].add(x["status"])
    return _RAW_SB
TITLE_STATUS = collections.Counter()
# An award given at more than one level under one name: the level is the one the player was at when he won it. The Butkus
# Award has gone to a college, a pro and a high-school linebacker each year since 2008 (T.J. Watt's 2020 one is the NFL's).
BY_WHEN = {"Butkus Award": ("college", "pro")}
NOT_SEASON = re.compile(r"Hall of Fame|Hall of Honor|All-Time|Anniversary|retired|Ring of Honor|Legends", re.I)
CREDIT = ("Rosters, jersey numbers, roster status and weeks: nflverse (nflverse-data), CC BY 4.0, https://github.com/nflverse/nflverse-data. "
          "Awards, colleges and team names: Wikipedia (CC BY-SA 4.0) and Wikidata (CC0).")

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

def build(code):
    fid = FRANCHISES[code]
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

    # draft: nflverse's players table by Pro Football Reference id, else the player's own infobox
    pcsv = {r["pfr_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data-raw", "players.csv"), encoding="utf-8")) if r["pfr_id"]}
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

    gsis = {pfr[p]: None for p in ids if pfr[p]}
    for r_ in pcsv.values():
        if r_["pfr_id"] in gsis: gsis[r_["pfr_id"]] = r_["gsis_id"] or None
    players = []
    for p in ids:
        r = row[p]; st = sorted(by_person[p], key=lambda x: (x[1], x[0]))
        mine = [x for x in st if x[0] == fid]
        seasons = sorted({x[1] for x in mine})
        aw_known = [x[4] for x in mine if x[1] >= FROM]
        team = {"seasons": seasons, "active_weeks": sum(a or 0 for a in aw_known) if aw_known else None,
                "active_weeks_by_season": {str(x[1]): x[4] for x in mine if x[1] >= FROM},
                "numbers": sorted({j for x in mine for j in x[3]}),
                "status_by_season": {str(x[1]): x[2] for x in mine},
                "roster_only_seasons": [x[1] for x in mine if x[1] >= FROM and x[4] is not None and x[4] <= ROSTER_ONLY]}
        other = collections.OrderedDict()
        for t, y, _s, _j, wk in st:
            if t == fid: continue
            o = other.setdefault(t, [t, cur.get(t, t), y, y, None, None]); o[3] = max(o[3], y)
            if y >= OTHER_WEEKS_FROM: o[4] = (o[4] or 0) + (wk or 0)
        for o in other.values(): o[5] = o[4] is not None and o[4] <= ROSTER_ONLY
        awards = []
        first = min(y for _, y, *_ in st)
        for a in r[12]:
            name, kind, shelf = D["awards"][a[0]][:3]; ys = years(a[1]); lv = level(name, "nfl") or "other"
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
                if name == "Super Bowl Champion": w["title_status"] = {str(y): title_status(p, y, st, gsis.get(pfr[p] or "")) for y in ys}
                awards.append(w)
        def count(n): return sum(len(w["years"]) or 1 for w in awards if w["award"] == n)
        dr = draft.get(p)
        # the parts of a "how well known" score that aren't stored elsewhere in the record (position and draft are)
        known = {"seasons_with_team": len(seasons), "pro_bowls": count("Pro Bowl"), "first_team_all_pro": count("First-team All-Pro"),
                 "second_team_all_pro": count("Second-team All-Pro")}
        pc = PC.get(p)
        same_file = [x for x in file_names[norm(r[1])] if x != p]; same_league = [x for x in league_names[norm(r[1])] if x != p]
        players.append({"id": p, "name": r[1], "position": r[2], "team": team,
                        "colleges": pc["colleges"] if pc else [], "colleges_order": pc.get("order", "none") if pc else None, "no_college": bool(pc and pc.get("none")),
                        "other_teams": list(other.values()), "awards": awards, "draft": dr, "known": known,
                        "same_name": {"in_file": same_file, "in_league": same_league} if same_league or same_file else None,
                        "ids": EXT.get(p) or ({"pro_football_reference": pfr[p]} if pfr[p] else {})})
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
