#!/usr/bin/env python3
"""Settle the daily game's automatic picks ahead of time, in data/auto_picks.json: {"YYYY-MM-DD": {"id": room, "clues": [only when pinned], "held": [why, when kept by hand]}}.

Days with a hand-written puzzle (data/puzzles.json) don't need one. A pick must come from a room that passes every check below, so run
this after tools/build_stints.py and whenever tools/check_puzzles.py says a pick no longer passes. It keeps every pick that still passes,
swaps the ones that don't, and fills the calendar a year out. It never touches a day that is today, or already over, or tomorrow
(it is already tomorrow somewhere).

A room passes when: it is not in data/model/review.json, under its own name or through its hometown, college or team; its pin is on the map;
every team it lists is in its stints; its stints fall inside its career years; its trophies and first Big Moment fall in or around its career;
and no clue gives the name away. Hockey rooms never pass: we have no openly licensed source that dates a player's teams.

Run: python3 tools/daily_picks.py [days ahead, default 365]
"""
import collections, datetime, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def rj(*p, default=None):
    f = os.path.join(ROOT, *p)
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) or default is None else default
SHELF = {"Championships": 0, "Individual": 1, "International": 2, "Honors & Service": 3, "Selections": 4}
HOF = re.compile(r"^(Pro Football|Naismith|National Baseball|Hockey) Hall of Fame")
MARKUP = re.compile(r"\[\[|\]\]|\{\{|\}\}|<|\n|&\w+;")
years = lambda s: [int(y) for y in re.findall(r"\d{4}", s or "")]

def rooms():
    """The rooms as index.html puts them together (addGen, applyCurated)."""
    out, cur = {}, rj("data", "curated.json", default={})
    for l in open(os.path.join(ROOT, "index.html"), encoding="utf-8"):
        if l.startswith("const A = "):
            for a in json.loads(l[10:].rstrip().rstrip(";")): out[a["id"]] = {**a, "wing": {"Football": "nfl", "Baseball": "mlb", "Basketball": "hoops", "Hockey": "nhl"}.get(a["sport"]), "college": a.get("college") or "—"}
            break
    for w in ("nfl", "mlb", "hoops", "olympics", "nhl"):
        D = rj("data", w + ".json")
        for r in D["rows"]:
            if r[0] in out: continue
            aw = [{"n": D["awards"][a[0]][0], "c": D["awards"][a[0]][2], "y": a[1], "x": a[2]} for a in r[12]]
            out[r[0]] = {"id": r[0], "name": r[1], "wing": w, "hof": r[3] == 1, "born": D["born"][r[4]], "region": D["regions"][r[5]], "lat": r[6], "college": D["colleges"][r[8]], "teams": [D["teams"][t] for t in r[9]], "era": r[10], "awards": aw, "stories": [],
                         "sport": D["sports"][r[16]] if D.get("sports") and len(r) > 16 and r[16] is not None else D.get("sport", "Football")}
    for i, c in cur.items():
        if i in out:
            out[i].update({k: c[k] for k in ("born", "region", "lat", "teams", "era", "stories") if c.get(k) is not None})
            for w in out[i]["awards"]: w.update(c.get("set", {}).get(w["n"], {}))
            out[i]["awards"] += [w for w in c.get("add", []) if w["n"] not in {v["n"] for v in out[i]["awards"]}]
    return out

class Checks:
    def __init__(self):
        self.rooms = rooms(); R, self.names, self.link, TS = (rj("data", "model", f + ".json") for f in ("review", "names", "person_link", "team_season"))
        self.listed = {i for x in R["person"] for i in x["ids"]} | {x["id"] for k in ("article", "baseball_reference", "lahman") for x in R.get(k, [])}
        self.places = {x["id"] for x in R["place"]}; self.colleges = {x["name"] for x in R["college"]}
        self.stint = collections.defaultdict(lambda: collections.defaultdict(set)); self.called = collections.defaultdict(set)
        for w in ("nfl", "mlb", "hoops", "nhl"):
            d = rj("data", "model", "stint", w + ".json")
            for p, t, *_ in d["rows"]: k = d["team_seasons"][t]; self.stint[d["people"][p]][TS[k]["team"]].add(int(k[-4:])); self.called[d["people"][p]].add(TS[k]["name"])
    def team_ids(self, a, n):
        own = self.link.get(a["id"], {}).get("team", {}).get(n); v = self.names["team"].get(a["wing"], {}).get(n) or own
        return set(v) if isinstance(v, list) else {v} if v else set()
    def trophies(self, a): return sum(w.get("x") or 1 for w in a["awards"])
    def in_game(self, a): return bool(a.get("born")) and self.trophies(a) >= 2 and bool(a["stories"] or a.get("hof") or a.get("grp") == "hof" or any(HOF.search(w["n"]) for w in a["awards"]))
    def why_not(self, i):
        """What stops a room being an automatic pick; empty when nothing does."""
        a = self.rooms.get(i)
        if not a: return ["no such room"]
        bad = []
        if a["sport"] == "Hockey": bad.append("hockey waits for an openly licensed source of dated rosters")
        if not self.in_game(a): bad.append("not decorated enough for the game, or no hometown")
        if i in self.listed: bad.append("in review.json")
        if a["lat"] is None or self.names["place"].get(f"{a['born']}|{a['region']}") in self.places | {None}: bad.append(f"hometown {a['born']} is in review.json or off the map")
        for c in a["college"].split("; "):
            if c in self.colleges and c not in self.link.get(i, {}).get("college", {}): bad.append(f"college {c} is in review.json")
        ys = years(a["era"])
        if not ys: return bad + ["no career years"]
        y0, y1 = ys[0], 9999 if "present" in a["era"] else ys[-1]
        mine = self.stint.get(i, {}); split = a["sport"] in ("Basketball", "Hockey")      # winter seasons are named by the year they end
        for t in a["teams"]:
            if t not in self.called[i] and not any(x in mine for x in self.team_ids(a, t)): bad.append(f"{t} is not in the stints")
        if not a["teams"]: bad.append("no teams")
        all_y = {y for v in mine.values() for y in v}
        if any(not y0 <= y <= y1 + split for y in all_y): bad.append(f"stints {min(all_y)}-{max(all_y)} run outside the era {a['era']}")
        for w in a["awards"]:
            late = w["c"] == "Honors & Service" or "Hall of Fame" in w["n"] or re.search(r"anniversary|all-time|greatest|century|decade", w["n"], re.I)
            for y in years(w["y"]):
                if y < y0 - 6 or (y > y1 + 1 and not late): bad.append(f"{w['n']} {y} is outside the era {a['era']}"); break
        for s in a["stories"][:1]:
            if any(not y0 - 6 <= y <= y1 + 1 for y in years(str(s[0]))[:1]): bad.append(f"the first Big Moment, {s[0]}, is outside the era {a['era']}")
        top = min(a["awards"], key=lambda w: SHELF.get(w["c"], 9), default=None)
        clues = [a["sport"], a["era"], a["born"], a["college"], top["n"] if top else "", *(a["stories"][0][:2] if a["stories"] else a["teams"])]; said = " ".join(map(str, clues))
        if MARKUP.search(said): bad.append("leftover markup in a clue")
        for n in re.split(r"[^\w']+", a["name"]):
            if len(n) > 2 and n not in ("Jr", "Sr", "III") and re.search(r"\b" + re.escape(n) + r"\b", said, re.I): bad.append(f"a clue gives away {n!r}")
        return bad

def mix(s):
    """mixHash in index.html."""
    h = 2166136261; m = 0xFFFFFFFF
    for c in s: h = (h ^ ord(c)) * 16777619 & m
    h = (h ^ h >> 16) * 2246822507 & m; h = (h ^ h >> 13) * 3266489909 & m
    return h ^ h >> 16
PATH = os.path.join(ROOT, "data", "auto_picks.json")

def main():
    ahead = int(sys.argv[1]) if len(sys.argv) > 1 else 365; C = Checks(); picks = rj("data", "auto_picks.json", default={}); hand = rj("data", "puzzles.json")
    today = datetime.date.today(); fixed_to = (today + datetime.timedelta(1)).isoformat(); used = {p["id"] for p in hand.values()} | {p["id"] for d, p in picks.items() if d <= fixed_to}
    pool = sorted((i for i, a in C.rooms.items() if C.in_game(a) and not C.why_not(i)), key=lambda i: (mix(i), i)); print(f"{len(pool)} rooms pass every check, of {sum(map(C.in_game, C.rooms.values()))} decorated enough for the game")
    for n in range(2, ahead + 1):
        d = (today + datetime.timedelta(n)).isoformat()
        if d in hand: picks.pop(d, None); continue
        p = picks.get(d); why = C.why_not(p["id"]) if p and not p.get("held") else [] if p else ["no pick yet"]      # "held": kept by hand, checks or not
        if p and p["id"] in used: why.append("used on another day")
        if why:
            later = {q["id"] for e, q in picks.items() if e > d}
            new = next((i for i in pool if i not in used and i not in later), None)
            if not new: print("the pool has run out on", d); break
            if p: print(f"{d}: {p['id']} -> {new} ({'; '.join(why)})")
            picks[d] = {"id": new}
        used.add(picks[d]["id"])
    with open(PATH, "w", encoding="utf-8") as f: f.write("{\n" + ",\n".join(f"{json.dumps(d)}: {json.dumps(p, ensure_ascii=False)}" for d, p in sorted(picks.items())) + "\n}\n")
    print(f"{len(picks)} picks, {min(picks)} to {max(picks)}")

if __name__ == "__main__": main()
