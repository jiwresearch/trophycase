#!/usr/bin/env python3
"""Check data/model/. Run from the repo root after tools/build_entities.py: python3 tools/check_model.py [git ref]

Fails if a row has the wrong shape, an id points nowhere, a fact has no source or checked date, or an id that exists
in the git ref (default: main) was dropped, or a key moved from one id to another.
"""
import json, os, re, subprocess, sys
errs = []; M = {}
for f in ("ids", "place", "league", "team", "college", "external_id", "names", "person_link", "review"):
    M[f] = json.load(open(f"data/model/{f}.json", encoding="utf-8"))
def bad(*a): errs.append(" ".join(map(str, a)))
P, T, C, G = M["place"], M["team"], M["college"], M["league"]
people = set()
for w in ("nfl", "mlb", "hoops", "olympics", "nhl"):
    D = json.load(open(f"data/{w}.json", encoding="utf-8")); people |= {r[0] for r in D["rows"]}
    for n in D["teams"]:
        if n not in M["names"]["team"][w]: bad(w, "team name not in names.json:", n)
    for r in D["rows"]:
        b = D["born"][r[4]]
        if b and b + "|" + D["regions"][r[5]] not in M["names"]["place"]: bad(w, "birthplace not in names.json:", b)
for l in open("index.html", encoding="utf-8"):
    if l.startswith("const A = "): people |= {a["id"] for a in json.loads(l[10:].rstrip().rstrip(";"))}
for i in list(P) + list(T) + list(C) + list(G):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", i): bad("id is not a plain slug:", i)
for k, t in (("place", P), ("team", T), ("college", C), ("league", G)):
    for i in t:
        if i not in M["ids"][k]: bad(k, i, "is not in the id register")
for i, p in P.items():
    if p["parent"] and p["parent"] not in P: bad("place", i, "has unknown parent", p["parent"])
    seen, x = set(), i
    while x:
        if x in seen: bad("place", i, "is inside itself"); break
        seen.add(x); x = P.get(x, {}).get("parent")
    if p.get("lat") is not None and not (-90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180): bad("place", i, "is off the map")
for k, t in (("place", P), ("team", T), ("college", C), ("league", G)):
    for i, x in t.items():
        if not x.get("name"): bad(k, i, "has no name")
        if not re.match(r"https?://", x.get("source") or "") or not re.fullmatch(r"\d{4}-\d\d-\d\d", x.get("checked") or ""): bad(k, i, "lacks a source link or checked date")
        pl = {"team": x.get("city"), "college": x.get("place")}.get(k)
        if pl and pl not in P: bad(k, i, "has unknown place", pl)
for i, x in G.items():
    if x["level"] not in ("pro", "college", "international", None): bad("league", i, "has unknown level", x["level"])
    if x["country"] and x["country"] not in P: bad("league", i, "has unknown country", x["country"])
for i, x in T.items():
    if x["league"] and x["league"] not in G: bad("team", i, "has unknown league", x["league"])
    if x.get("college") and x["college"] not in C: bad("team", i, "has unknown college", x["college"])
    for n, a, b in x["names"]:
        if b is not None and b < a: bad("team", i, "name", n, "ends before it starts")
def known(kind, v, where):
    for x in v if isinstance(v, list) else [v]:
        if x is not None and x not in (T if kind == "team" else C): bad(where, "points at unknown", kind, x)
for w, d in M["names"]["team"].items():
    for n, v in d.items(): known("team", v, f"names {w} {n!r}")
for n, v in M["names"]["college"].items(): known("college", v, f"names college {n!r}")
for p, d in M["person_link"].items():
    if p not in people: bad("person_link: no room", p)
    for k, v in d.items():
        for x in v.values(): known(k, x, f"person_link {p}")
for k, t in (("person", people), ("team", T), ("college", C)):
    seen = {}
    for i, d in M["external_id"][k].items():
        if i not in t: bad("external_id:", k, i, "does not exist")
        for s, v in d.items():
            if s != "wikipedia" and seen.setdefault((s, v), i) != i: bad("external_id:", s, v, "is claimed by", seen[(s, v)], "and", i)
for x in M["review"].get("person", []):
    if x["verdict"] not in ("same person", "wrong link", "unclear", "undecided"): bad("review: unknown verdict", x["ids"])
    if x["verdict"] != "undecided" and not (x["reason"] and x["source"] and x["checked"]): bad("review: verdict without a reason, source or date", x["ids"])
    for i in x["ids"]:
        if i not in people: bad("review: no room", i)
# seasons, team-seasons and stints (tools/build_stints.py), then the same tables from each feed that keeps its own folder
def load(*p):
    f = os.path.join("data/model", *p); return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
ROLES = {"player", "head coach", "coordinator", "GM"}
def check_seasons(where, season, team_season, teams):
    for i, x in season.items():
        if x["league"] not in G: bad(where, "season", i, "has unknown league", x["league"])
        if i != f"{x['league']}-{x['year']}": bad(where, "season", i, "does not match its league and year")
        if not re.match(r"https?://", x.get("source") or "") or not x.get("checked"): bad(where, "season", i, "lacks a source link or checked date")
    for i, x in team_season.items():
        if x["team"] not in teams: bad(where, "team_season", i, "has unknown team", x["team"])
        if x["season"] not in season: bad(where, "team_season", i, "has unknown season", x["season"])
        elif i != f"{x['team']}-{season[x['season']]['year']}": bad(where, "team_season", i, "does not match its team and year")
S, TS = load("season.json"), load("team_season.json"); check_seasons("", S, TS, T); nst = 0
for f in sorted(os.listdir("data/model/stint")) if os.path.isdir("data/model/stint") else []:
    d = load("stint", f); seen = set(); nst += len(d["rows"])
    for i in d["people"]:
        if i not in people: bad("stint", f, "unknown person", i)
    for i in d["team_seasons"]:
        if i not in TS: bad("stint", f, "unknown team-season", i)
    for r in d["roles"]:
        if r not in ROLES: bad("stint", f, "unknown role", r)
    for u in d["sources"]:
        if not re.match(r"https?://", u): bad("stint", f, "source is not a link:", u)
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", d["checked"]): bad("stint", f, "has no checked date")
    for r in d["rows"]:
        if tuple(r[:3]) in seen: bad("stint", f, "lists twice:", d["people"][r[0]], d["team_seasons"][r[1]])
        seen.add(tuple(r[:3]))
        if not all(0 <= x < len(d[k]) for x, k in zip(r, ("people", "team_seasons", "roles", "sources"))): bad("stint", f, "row points outside its lists", r)
# college basketball (tools/load_cbb.py); the folder appears after the first load
if os.path.isdir("data/model/cbb"):
    BT, BS, BTS, BX = (load("cbb", f + ".json") for f in ("team", "season", "team_season", "external_id")); NON = "cbb-non-d-i"; check_seasons("cbb", BS, BTS, BT)
    for i, x in BT.items():
        if i not in M["ids"]["team"]: bad("cbb team", i, "is not in the id register")
        if i in T: bad("cbb team", i, "is also in team.json")
        if i != NON and x["league"] not in G: bad("cbb team", i, "has unknown league", x["league"])
        if x["college"] and x["college"] not in C: bad("cbb team", i, "has unknown college", x["college"])
        if not re.match(r"https?://", x.get("source") or "") or not x.get("checked"): bad("cbb team", i, "lacks a source link or checked date")
    seen = {}
    for i, d in BX["team"].items():
        if i not in BT: bad("cbb external_id", i, "does not exist")
        for s, v in d.items():
            if v is not None and seen.setdefault((s, v), i) != i: bad("cbb external_id", s, v, "is claimed by", seen[(s, v)], "and", i)
    tally, games = {}, set()
    for i, x in BS.items():
        g = load("cbb", f"game-{x['year']}.json")
        if not g: bad("cbb season", i, "has no games file"); continue
        if not re.match(r"https?://", g["source"]) or not g["checked"]: bad("cbb games", i, "lack a source link or checked date")
        for r in g["rows"]:
            r = dict(zip(g["cols"], r)); h, a = f"{r['home']}-{x['year']}", f"{r['away']}-{x['year']}"
            if r["id"] in games: bad("cbb game", r["id"], "is listed twice")
            games.add(r["id"])
            if r["season"] != i or not f"{x['year'] - 1}-10-01" <= r["date"] <= f"{x['year']}-05-01": bad("cbb game", r["id"], "is in the wrong season")
            if r["home"] == r["away"]: bad("cbb game", r["id"], "has one team on both sides")
            for t, k in ((r["home"], h), (r["away"], a)):
                if t != NON and k not in BTS: bad("cbb game", r["id"], "has a team with no team-season:", t)
            if (r["home_score"] is None) != (r["away_score"] is None): bad("cbb game", r["id"], "has only one score")
            if r["home_score"] is not None:
                won = r["home_score"] > r["away_score"]
                tally.setdefault(h, [0, 0])[0 if won else 1] += 1; tally.setdefault(a, [0, 0])[1 if won else 0] += 1
    for i, x in BTS.items():
        if x["record"] != tally.get(i, [0, 0]): bad("cbb team_season", i, "record", x["record"], "does not add up from its games", tally.get(i))
    R = load("cbb", "ranking.json"); seen = set()
    for r in R["rows"]:
        r = dict(zip(R["cols"], r)); k = (r["season"], r["type"], r["week"], r["poll"], r["team"])
        if k in seen: bad("cbb ranking lists twice:", k)
        seen.add(k)
        if f"{r['team']}-{r['season'][-4:]}" not in BTS: bad("cbb ranking has a team with no team-season:", k)
        if not 1 <= r["rank"] <= 25: bad("cbb ranking out of range:", k, r["rank"])
    print(f"college basketball: {len(BT)} teams, {len(BTS)} team-seasons, {len(games)} games, {len(R['rows'])} poll places;", {k: len(v) for k, v in load("cbb", "review.json").items()}, "to review")
ref = sys.argv[1] if len(sys.argv) > 1 else "main"
# a room's id is for good: it is still a room, or data/aliases.json sends it to one, or the Russia rule took it out
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exclude_russia import born_in_russia
AL = json.load(open("data/aliases.json", encoding="utf-8"))
for a, b in AL.items():
    if a in people: bad("alias", a, "is also a room")
    if b not in people: bad("alias", a, "points at no room:", b)
for w in ("nfl", "mlb", "hoops", "olympics", "nhl"):
    was = subprocess.run(["git", "show", f"{ref}:data/{w}.json"], capture_output=True, text=True)
    W = json.loads(was.stdout) if was.returncode == 0 else {"rows": []}
    for r in W["rows"]:
        if r[0] not in people and r[0] not in AL and not born_in_russia(W["born"][r[4]], W["regions"][r[5]]): bad("room", r[0], f"was in {ref} and is gone with no alias")
old = subprocess.run(["git", "show", f"{ref}:data/aliases.json"], capture_output=True, text=True)
for a in json.loads(old.stdout) if old.returncode == 0 else {}:
    if a not in AL: bad("alias", a, f"was in {ref} and is gone")
old = subprocess.run(["git", "show", f"{ref}:data/model/ids.json"], capture_output=True, text=True)
if old.returncode == 0:
    for k, d in json.loads(old.stdout).items():
        now = {key: i for i, ks in M["ids"][k].items() for key in ks}
        for i, ks in d.items():
            if i not in M["ids"][k]: bad(k, i, f"was an id in {ref} and is gone")
            for key in ks:
                if now.get(key) != i: bad(k, key, f"belonged to {i} in {ref} and now belongs to {now.get(key)}")
print(f"{len(S)} seasons, {len(TS)} team-seasons, {nst} stints")
print(f"{len(P)} places, {len(T)} teams, {len(G)} leagues, {len(C)} colleges, {len(people)} people;", {k: len(v) for k, v in M["review"].items()}, "to review")
for e in errs[:60]: print("  ERROR:", e)
if errs: print(len(errs), "errors")
sys.exit(1 if errs else 0)
