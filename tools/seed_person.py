#!/usr/bin/env python3
"""Seed data/model/person.json, the add-only person register, from the rooms committed today. Run once; afterwards the builds
keep it (tools/person_register.py). Refuses to overwrite an existing register.

For each room id: its wing, every outside id we have (data/model/external_id.json; for NFL rooms also the nflverse gsis id and
roster key, from the room's match in the season rosters, or from its Pro Football Reference id through players.csv), every
name seen (the room's, nflverse's display name and the roster spellings), and links to the same person's rooms in other wings
(the same Wikidata id).
"""
import collections, contextlib, csv, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_register as PR
ROOT = PR.ROOT
if os.path.exists(PR.PATH) and "--force" not in sys.argv: sys.exit(f"{PR.PATH} exists: the register is add-only")
EXT = json.load(open(os.path.join(ROOT, "data", "model", "external_id.json"), encoding="utf-8"))["person"]
KIND = {"pro_football_reference": "pfr"}
reg = PR.Register("/dev/null/none")
reg.people, reg.index = {}, {}
rooms = []                                      # (id, wing, name, era, teams)
for w in ("nfl", "mlb", "hoops", "nhl", "olympics"):
    d = json.load(open(os.path.join(ROOT, "data", w + ".json"), encoding="utf-8"))
    for r in d["rows"]: rooms.append((r[0], w, r[1], r[10], {d["teams"][i] for i in r[9]}))
html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
i = html.index("const A = [") + len("const A = ")
FEAT = json.JSONDecoder().raw_decode(html[i:])[0]
for a in FEAT: rooms.append((a["id"], "featured", a["name"], a.get("era"), set(a.get("teams") or [])))
assert len({r[0] for r in rooms}) == len(rooms), "a room id in two places"

with contextlib.redirect_stdout(io.StringIO()): import nfl_rosters as NR
football = [(r[0], r[2], r[3], r[4]) for r in rooms if r[1] == "nfl"] + [(a["id"], a["name"], a["era"], set(a["teams"])) for a in FEAT if a["sport"] == "Football"]
M = NR.match_rooms(football)
pfr2gsis = {r["pfr_id"]: r["gsis_id"] for r in NR.read_csv(os.path.join(ROOT, "data-raw", "players.csv")) if r["pfr_id"] and r["gsis_id"]}
# a second pass for the rooms the rosters' match left open (the roster files changed after the rooms were built: a new team,
# a name spelled another way): the one person left with the same name whose first season, last season and teams fit best
claimed = {k for k, _ in M.values() if k}
by_n = collections.defaultdict(list)
for k, p in NR.P.items():
    if k not in claimed:
        for n in {NR.norm(n) for n in p["names"]} | {NR.norm(p.get("display", ""))}: by_n[n].append(k)
WD_DOB = {k.split("/")[-1]: v["dob"][:10] for k, v in json.load(open(os.path.join(ROOT, "data-raw", "wd_bio.json"), encoding="utf-8")).items() if v.get("dob")}
def fit(era, teams, k, pfr=None):
    p = NR.P[k]; ys = [int(y) for y in re.findall(r"\d{4}", era or "")]
    y0, y1 = (ys[0], NR.CUR_SEASON if "present" in (era or "") else ys[-1]) if ys else (None, None)
    same_dob = 3 if pfr and p["dob"] and WD_DOB.get(pfr) == p["dob"][:10] else 0      # the birth date Wikidata gives for his PFR id
    return same_dob + (2 if min(p["seasons"]) == y0 else 0) + (1 if max(p["seasons"]) == y1 else 0) + len(teams & set(p["teams"]))
second = {}
open_rooms = [x for x in football if not M.get(x[0], (None,))[0]]
for _round in range(2):        # rooms with a PFR id (and so a Wikidata birth date) first; then what is left can fit the rest
    for rid, name, era, teams in open_rooms:
        if rid in second: continue
        pfr = (EXT.get(rid) or {}).get("pro_football_reference")
        if _round == 0 and not pfr: continue
        sc = sorted(((fit(era, teams, k, pfr), k) for k in set(by_n.get(NR.norm(name), [])) if k not in second.values()), reverse=True)
        if sc and sc[0][0] >= 2 and (len(sc) == 1 or sc[1][0] < sc[0][0]): second[rid] = sc[0][1]; M[rid] = (sc[0][1], "")
how = collections.Counter({"nfl: second pass (name, seasons, teams)": len(second)})
for rid, w, name, era, teams in rooms:
    ids = {KIND.get(k, k): v for k, v in (EXT.get(rid) or {}).items()}
    names = [name]
    if rid in M:
        k, _ = M[rid]
        if k:
            p = NR.P[k]; how["nfl: matched in the rosters"] += 1
            if p["gsis"]: ids["gsis"] = p["gsis"]
            else: ids["nflverse_key"] = k
            if p["pfr"] and "pfr" not in ids: ids["pfr"] = p["pfr"]
            names += [p.get("display", "")] + sorted(p["names"])
        elif ids.get("pfr") in pfr2gsis: ids["gsis"] = pfr2gsis[ids["pfr"]]; how["nfl: gsis through the PFR id"] += 1
        else: how["nfl: no nflverse id"] += 1
    reg.people[rid] = {"wing": w, "ids": {}, "names": [], "added": "2026-12-21", "links": []}
    if w == "featured": reg.people[rid]["sport"] = next(a["sport"] for a in FEAT if a["id"] == rid)
    reg.note(rid, ids, None)
    for n in names:
        if n and n not in reg.people[rid]["names"]: reg.people[rid]["names"].append(n)
# the same person in two wings: the same Wikidata id
by_q = collections.defaultdict(list)
for rid, e in reg.people.items():
    if e["ids"].get("wikidata"): by_q[e["ids"]["wikidata"]].append(rid)
for q, rs in by_q.items():
    if len({reg.people[r]["wing"] for r in rs}) > 1:
        for r in rs: reg.people[r]["links"] = sorted(x for x in rs if x != r)
# NFL and baseball rooms: the same name and birth date (the baseball rooms carry no Wikidata id)
dob = {}
for rid, (k, _) in M.items():
    if k and NR.P[k]["dob"]: dob[rid] = NR.P[k]["dob"][:10]
for r in csv.DictReader(open(os.path.join(ROOT, "data-raw", "lahman", "People.csv"), encoding="utf-8-sig")):
    if r["birthYear"] and r["birthMonth"] and r["birthDay"]:
        dob["L:" + r["playerID"]] = f"{int(r['birthYear']):04d}-{int(r['birthMonth']):02d}-{int(r['birthDay']):02d}"
by_nd = collections.defaultdict(list)
for rid, e in reg.people.items():
    d_ = dob.get(rid) or (dob.get("L:" + e["ids"]["lahman"]) if e["ids"].get("lahman") else None)
    if d_: by_nd[(NR.norm(e["names"][0]), d_)].append(rid)
for rs in by_nd.values():
    if len({reg.people[r]["wing"] for r in rs}) > 1:
        for r in rs: reg.people[r]["links"] = sorted(set(reg.people[r]["links"]) | {x for x in rs if x != r})
# ids that were published and then merged into another room (data/aliases.json): reserved, never given out again
for drop, keep in json.load(open(os.path.join(ROOT, "data", "aliases.json"), encoding="utf-8")).items():
    if drop not in reg.people and keep in reg.people:
        reg.people[drop] = {"wing": reg.people[keep]["wing"], "ids": {}, "names": [], "added": "2026-12-21", "links": [], "alias_of": keep}
dup = {k: v for k, v in collections.Counter((k, v) for e in reg.people.values() for k, v in e["ids"].items() if k in PR.LOOKUP).items() if v > 1}
reg.doc = {"schema": 1, "seeded": "2026-12-21 from the rooms committed on fix-awards (8956671)",
           "note": PR.__doc__.strip(), "people": reg.people}
reg.path = PR.PATH; reg.save()
print(len(reg.people), "people;", dict(how), "; linked across wings:", sum(1 for e in reg.people.values() if e["links"]),
      "; outside ids on more than one room:", len(dup), list(dup.items())[:8])
