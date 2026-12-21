#!/usr/bin/env python3
"""Build one NFL franchise file for the bar game: data/game/nfl/<code>.json. Run from the repo root after build_entities.py and
build_stints.py:  python3 tools/build_game_nfl.py pit

Only the franchises in FRANCHISES are built; Pittsburgh is the first, checked by hand before the other 31 are added.
Reads only built files and data-raw: data/nfl.json, data/model/{stint/nfl,team,person_college,external_id}.json,
data-raw/players.csv (draft), data-raw/wiki_infobox.jsonl.gz (draft, where players.csv has none). Writes nothing else.

A player is in the file when he has a stint with the franchise in FROM (2010) or later. Per player:
  id, name, position
  team: seasons, active_weeks (2010 on; null before), numbers worn for the franchise
  colleges: [[college id or null, name], ...], with how they are ordered
  other_teams: [[franchise id, current name, first season, last season], ...] in career order
  awards: [{award, level, years, steeler_years}]; steeler_years are the award's seasons he spent with the franchise
          (null where the award is not for a season: a hall of fame, an all-time team, a retired number)
  known: the parts of a "how well known" score, kept apart: seasons with the team, Pro Bowls, first- and second-team
         All-Pros, draft round and pick, position
  same_name: other rooms with the same name, in this file and in the league
"""
import collections, csv, datetime, gzip, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from award_level import level
SCHEMA = 1
FROM = 2010
FRANCHISES = {"pit": "nfl-pittsburgh-steelers"}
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
            draft[p] = {"year": int(r["draft_year"]), "round": int(r["draft_round"]), "pick": int(r["draft_pick"]) if r["draft_pick"].isdigit() else None,
                        "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"}
        elif r and r["rookie_season"].isdigit() and int(r["rookie_season"]) >= 1936:      # the draft began in 1936
            draft[p] = {"undrafted": True, "source": "https://github.com/nflverse/nflverse-data/releases/tag/players"}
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

    players = []
    for p in ids:
        r = row[p]; st = sorted(by_person[p], key=lambda x: (x[1], x[0]))
        mine = [x for x in st if x[0] == fid]
        seasons = sorted({x[1] for x in mine})
        aw_known = [x[4] for x in mine if x[1] >= FROM]
        team = {"seasons": seasons, "active_weeks": sum(a or 0 for a in aw_known) if aw_known else None,
                "active_weeks_by_season": {str(x[1]): x[4] for x in mine if x[1] >= FROM},
                "numbers": sorted({j for x in mine for j in x[3]}),
                "status_by_season": {str(x[1]): x[2] for x in mine}}
        other = collections.OrderedDict()
        for t, y, *_ in st:
            if t == fid: continue
            o = other.setdefault(t, [t, cur.get(t, t), y, y]); o[3] = max(o[3], y)
        awards = []
        for a in r[12]:
            name, kind, shelf = D["awards"][a[0]][:3]; ys = years(a[1]); lv = level(name, "nfl") or "other"
            if NOT_SEASON.search(name) or not ys: sy = None
            elif lv in ("pro", "other"): sy = [y for y in ys if y in seasons]     # "other": no level known (PFWA All-Rookie Team)
            else: sy = []
            awards.append({"award": name, "level": lv, "years": ys, "steeler_years": sy})
        def count(n): return sum(len(w["years"]) or 1 for w in awards if w["award"] == n)
        dr = draft.get(p)
        known = {"seasons_with_team": len(seasons), "pro_bowls": count("Pro Bowl"), "first_team_all_pro": count("First-team All-Pro"),
                 "second_team_all_pro": count("Second-team All-Pro"), "draft_round": dr.get("round") if dr else None, "draft_pick": dr.get("pick") if dr else None, "undrafted": bool(dr and dr.get("undrafted")),
                 "position": r[2]}
        pc = PC.get(p)
        same_file = [x for x in file_names[norm(r[1])] if x != p]; same_league = [x for x in league_names[norm(r[1])] if x != p]
        players.append({"id": p, "name": r[1], "position": r[2], "team": team,
                        "colleges": pc["colleges"] if pc else [], "colleges_order": pc.get("order", "none") if pc else None, "no_college": bool(pc and pc.get("none")),
                        "other_teams": list(other.values()), "awards": awards, "draft": dr, "known": known,
                        "same_name": {"in_file": same_file, "in_league": same_league} if same_league or same_file else None,
                        "ids": EXT.get(p) or ({"pro_football_reference": pfr[p]} if pfr[p] else {})})
    return {"schema": SCHEMA, "built": datetime.date.today().isoformat(), "franchise": fid, "name": cur[fid], "from": FROM,
            "credit": CREDIT,
            "sources": {"rosters": "https://github.com/nflverse/nflverse-data/releases/tag/rosters", "weekly_rosters": "https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters",
                        "players": "https://github.com/nflverse/nflverse-data/releases/tag/players", "wikipedia": "https://en.wikipedia.org/", "wikidata": "https://www.wikidata.org/"},
            "checked": {"stints": S["checked"], "teams": TEAM[fid]["checked"]},
            "notes": {"active_weeks": S["active_weeks"], "numbers": f"jersey numbers are in the rosters from {S['jerseys_from']} on",
                      "steeler_years": "the award's seasons he spent with the franchise (any part of the season); null for awards that are not for a season",
                      "status_codes": S["status_codes"]},
            "players": players}

if __name__ == "__main__":
    codes = sys.argv[1:] or ["pit"]
    for c in codes:
        if c not in FRANCHISES: sys.exit(f"{c}: not built yet (only {', '.join(FRANCHISES)})")
        doc = build(c); out = os.path.join(ROOT, "data", "game", "nfl", c + ".json"); os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
        print(f"{out}: {len(doc['players'])} players, {os.path.getsize(out):,} bytes")
