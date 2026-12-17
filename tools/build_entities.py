#!/usr/bin/env python3
"""Build the shared tables behind the rooms: place, team, college, person ids and the external_id crosswalk.

Reads the built wings (data/*.json), the featured rooms in index.html, hand corrections (data/curated.json) and
data-raw/entities/ (tools/fetch_entities.py), data-raw/lahman/ and the Wikidata bios. Writes data/model/:

  ids.json          the id register. Ids are only ever added. Each id lists the keys (outside ids) it answers to.
  place.json        name, parent, lat/long
  team.json         league, names over time, city
  college.json      name, place, conference by season (filled by the competition layer)
  external_id.json  {person|team|college: {our id: {source: outside id}}}
  names.json        wing text -> our id, so a reader of the wing files can join to these tables
  person_link.json  people whose own source settles a name that is ambiguous for everybody else
  review.json       every name that did not match cleanly. Nothing in here was guessed.

A name is accepted only when a source settles it. Run after every wing build, then tools/check_model.py.
"""
import collections, csv, glob, gzip, json, os, re, sys, unicodedata, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_entities import clean_college, LINK, TEAM_FIELD, COLLEGE_FIELD, MAJOR, fields, title

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "data-raw"), os.path.join(ROOT, "data", "model")
WINGS = ["nfl", "mlb", "hoops", "olympics", "nhl"]
US = {"US", "United States"}
LAHMAN_SRC = "https://sabr.org/lahman-database/"

def rj(*p, default=None):
    f = os.path.join(*p)
    if not os.path.exists(f):
        if default is None: sys.exit(f"missing {f}: run tools/fetch_entities.py first")
        return default
    return json.load(open(f, encoding="utf-8"))
def wj(name, d):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True); f.write("\n")
def slug(s):
    s = unicodedata.normalize("NFKD", s.translate(str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "ß": "ss", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L", "ı": "i", "&": " and "}))).encode("ascii", "ignore").decode().lower()
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’.]", "", s))).strip("-") or "x"
def wiki(t): return "https://en.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"), safe="()',:!")
def wikidata(q): return "https://www.wikidata.org/wiki/" + q
def page_of(url): return title(urllib.parse.unquote(url.split("/wiki/", 1)[1])) if url and "/wiki/" in url else None

review = collections.defaultdict(list)

# ---------------------------------------------------------------- the id register
class Register:
    """Hands out ids. An id, once written to ids.json, keeps its meaning for good."""
    def __init__(self):
        self.ids = rj(OUT, "ids.json", default={"team": {}, "college": {}, "place": {}}) if os.path.exists(os.path.join(OUT, "ids.json")) else {"team": {}, "college": {}, "place": {}}
        self.by = {t: {k: i for i, ks in d.items() for k in ks} for t, d in self.ids.items()}
    def get(self, table, keys, want):
        hits = sorted({self.by[table][k] for k in keys if k in self.by[table]})
        if len(hits) > 1:
            review["id_conflict"].append({"table": table, "ids": hits, "keys": sorted(keys), "why": "one record now answers to two ids; decide which to keep"})
        if hits: i = hits[0]
        else:
            i, n = want, 2
            while i in self.ids[table]: i = f"{want}-{n}"; n += 1
            self.ids[table][i] = []
        for k in keys:
            if k not in self.by[table]: self.by[table][k] = i; self.ids[table][i] = sorted(self.ids[table][i] + [k])
        return i
REG = Register()

# ---------------------------------------------------------------- inputs
D = {w: rj(ROOT, "data", w + ".json") for w in WINGS}
CUR = rj(ROOT, "data", "curated.json", default={})
FEATURED = next(json.loads(l[10:].rstrip().rstrip(";")) for l in open(os.path.join(ROOT, "index.html"), encoding="utf-8") if l.startswith("const A = "))
E = os.path.join(RAW, "entities")
LINKS, T, I, PROG, BOX = (rj(E, f + ".json") for f in ("links", "titles", "items", "programs", "boxes"))
CHECKED = rj(E, "checked.json")["checked"]

# ---------------------------------------------------------------- places
WD = {"source": "https://www.wikidata.org/", "checked": "2026-10-26"}            # the day the bios were downloaded
PLACE_SRC = {"mlb": {"source": LAHMAN_SRC, "checked": "2026-10-25"}}
PTS, SEEN = collections.defaultdict(collections.Counter), {}
for w in WINGS:
    for r in D[w]["rows"]:
        b = D[w]["born"][r[4]]
        if b: SEEN.setdefault((b, D[w]["regions"][r[5]]), w)
        if b: PTS[(b, D[w]["regions"][r[5]])][(r[6], r[7]) if r[6] is not None else None] += 1
for a in FEATURED:
    if a.get("born"): PTS[(a["born"], a["region"])][(a["lat"], a["lon"]) if a.get("lat") is not None else None] += 1
for c in CUR.values():
    if c.get("born"): PTS[(c["born"], c.get("region", ""))][(c["lat"], c["lon"]) if c.get("lat") is not None else None] += 1

place, names = {}, {"place": {}, "team": {w: {} for w in WINGS}, "college": {}}
US_STATES = {r for (b, r) in PTS if re.search(r", [A-Z]{2}$", b)}
def area(name):
    """A state, country or other region; US states sit under the United States."""
    if not name: return None
    i = REG.get("place", ["region:" + name], slug(name))
    place[i] = {"name": name, "kind": "state" if name in US_STATES else "country", "parent": area("United States") if name in US_STATES else None, **WD}
    return i
for (b, region), pts in sorted(PTS.items()):
    # "California, CA" means somewhere in California. "New York, NY" is the city.
    if b == f"{region}, {region}" or b == region or (region in US_STATES and b.rsplit(", ", 1)[0] == region and region != "New York"):
        names["place"][b + "|" + region] = area(region); continue
    real = [p for p in pts if p]; spread = max((abs(p[0] - q[0]) + abs(p[1] - q[1]) for p in real for q in real), default=0)
    i = REG.get("place", [f"born:{b}|{region}"], slug(b))
    best = pts.most_common(1)[0][0] or (real[0] if real else None)
    place[i] = {"name": b.rsplit(", ", 1)[0], "kind": "town", "parent": area(region), "lat": best[0] if best else None, "lon": best[1] if best else None, **PLACE_SRC.get(SEEN.get((b, region)), WD)}
    names["place"][b + "|" + region] = i
    if spread > .25: review["place"].append({"id": i, "name": b, "points": [[*p, n] for p, n in pts.most_common() if p], "why": "the wings put this place in spots more than about 15 miles apart; two towns may share the name"})
    if not best: review["place"].append({"id": i, "name": b, "why": "no coordinates"})

# ---------------------------------------------------------------- shared lookups
def types(q): return [x[1] or "" for x in I.get(q, {}).get("types", [])]
def point(q):
    m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", I.get(q, {}).get("coord") or "")
    return (round(float(m[2]), 3), round(float(m[1]), 3)) if m else None
TOWN = collections.defaultdict(list)
for i, p in place.items():
    if p["kind"] == "town" and p["lat"] is not None: TOWN[p["name"].split(",")[0].lower()].append(i)
def town(q):
    """The place row for a Wikidata item's city. Must agree on both the name and the spot; never made up."""
    for x in I.get(q, {}).get("city", []) + I.get(q, {}).get("within", []):
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", x[2] or "")
        if not m or not x[1]: continue
        for i in TOWN.get(x[1].lower(), []):
            if abs(place[i]["lat"] - float(m[2])) < .25 and abs(place[i]["lon"] - float(m[1])) < .25: return i
    return None
def settled(c, people=0):
    """The winner of a vote between linked articles: unanimous or overwhelming, and cast by at least half the people who use the name."""
    if not c: return None
    (a, n), tot = c.most_common(1)[0], sum(c.values())
    return a if (len(c) == 1 or (n >= 50 and n / tot >= .98)) and (n >= 50 or n * 2 >= people) else None

# ---------------------------------------------------------------- colleges
SCHOOL = re.compile(r"universit|college|school|academy|institute of technology|higher education|educational institution", re.I)
NOT_SCHOOL = re.compile(r"sports team|athletic|high school|secondary school|sports club", re.I)
def is_school(q): return bool(q) and any(SCHOOL.search(t) and not NOT_SCHOOL.search(t) for t in types(q))
def school_of(t):
    """Linked article -> the school's Wikidata id: the article itself, or the school its sports program belongs to."""
    m = re.match(r"\d{4}(?:–\d\d)? (.+? (?:football|basketball))(?: team| season)$", t)   # one season's team -> its program
    if m and m[1] in T: t = m[1]
    x = T.get(t)
    if not x or not x.get("qid") or x.get("disambig"): return None
    if is_school(x["qid"]): return x["qid"]
    q = x["qid"]
    tries = [q] + [p[0] for p in I.get(q, {}).get("parent", [])]
    for y in tries:
        s = PROG.get(I.get(y, {}).get("enwiki") or "")
        if s and is_school((T.get(s) or {}).get("qid")): return T[s]["qid"]
        for r in I.get(y, {}).get("represents", []):
            if is_school(r[0]): return r[0]
    return None
VOTES = {}
for d, c in LINKS["college"].items():
    v = collections.Counter()
    for t, n in c.items():
        q = school_of(t)
        if q: v[q] += n
    VOTES[d] = v
college, ext = {}, {"person": collections.defaultdict(dict), "team": collections.defaultdict(dict), "college": collections.defaultdict(dict)}
def add_college(q):
    it = I[q]; nm = it.get("enwiki") or it["label"]
    i = REG.get("college", ["wd:" + q], slug(nm))
    if i not in college:
        p = point(q); pl = town(q)
        if pl and p and abs(place[pl]["lat"] - p[0]) + abs(place[pl]["lon"] - p[1]) > .5: pl = None     # campus is nowhere near that town
        college[i] = {"name": it.get("label") or nm, "place": pl, "lat": p and p[0], "lon": p and p[1], "conference": [], "source": wikidata(q), "checked": CHECKED}
        ext["college"][i]["wikidata"] = q
        if it.get("enwiki"): ext["college"][i]["wikipedia"] = it["enwiki"]
    return i
used = collections.Counter()
for w in ("nfl", "mlb", "hoops"):
    for r in D[w]["rows"]:
        for c in D[w]["colleges"][r[8]].split("; "):
            if c not in ("", "—"): used[c] += 1
for a in FEATURED:
    for c in a.get("colleges") or []: used[c] += 1
AMBIG_C = {}
for c, n in sorted(used.items()):
    k = clean_college(c); v = VOTES.get(k) or VOTES.get(c) or collections.Counter(); q = settled(v, n)
    if not q and len(v) < 2:
        x = T.get(title(k)) if k else None
        # an unlinked name counts only if it is itself the title of (or a redirect to) a school's article
        if x and x.get("qid") and not x.get("disambig"): 
            q = x["qid"] if is_school(x["qid"]) and (not v or x["qid"] in v) else None
    names["college"][c] = add_college(q) if q else None
    if not q:
        AMBIG_C[c] = k
        review["college"].append({"name": c, "people": n, "candidates": [[add_college(x), m] for x, m in v.most_common(5)],
                                  "why": "used for more than one school" if len(v) > 1 else "too few linked pages to be sure" if v else "no source ties this name to a school"})

# ---------------------------------------------------------------- teams
team = {}
def add_team(key, want, rec, **outside):
    i = REG.get("team", [key], want); team.setdefault(i, rec)
    for s, o in outside.items(): ext["team"][i][s] = o
    return i
def spans(ys):
    ys = sorted(ys); out = []
    for y in ys:
        if out and y == out[-1][1] + 1: out[-1][1] = y
        else: out.append([y, y])
    return out

# baseball: Lahman's franchise ids are exact, season by season
FR, LG, ERA = collections.defaultdict(lambda: collections.defaultdict(set)), {}, {}
for r in csv.DictReader(open(os.path.join(RAW, "lahman", "Teams.csv"), encoding="utf-8-sig")):
    f = r["franchID"]; y = int(r["yearID"]); FR[f][r["name"]].add(y); ERA[(r["teamID"], y)] = f
    if y >= LG.get(f, (0,))[0]: LG[f] = (y, r["lgID"])
LASTMLB = max(y for _, y in ERA); MLBID = {}
for f, nm in FR.items():
    last = max(nm, key=lambda n: max(nm[n])); lg = {"AL": "MLB", "NL": "MLB"}.get(LG[f][1], LG[f][1])
    MLBID[f] = add_team("lahman:" + f, slug(f"{lg} {last}"), {"league": lg, "sport": "Baseball", "name": last, "city": None, "source": LAHMAN_SRC, "checked": CHECKED,
        "names": sorted(([n, a, b if b < LASTMLB else None] for n, ys in nm.items() for a, b in spans(ys)), key=lambda x: x[1])}, lahman=f)
HOLD = {}                                            # Lahman names used by several franchises
for n in D["mlb"]["teams"]:
    fs = sorted(f for f in FR if n in FR[f])
    names["team"]["mlb"][n] = MLBID[fs[0]] if len(fs) == 1 else None
    if len(fs) != 1: HOLD[n] = fs

# football, basketball, hockey: the article each player's own infobox links to
NFLSET = set(D["nfl"]["teams"])
NOT_TEAM = re.compile(r"national .*team|league$|disambiguation|human|sport$|city|town|draft|arena|venue", re.I)
IS_TEAM = re.compile(r"(team|club|franchise)$", re.I)
SPORT = {"nfl": "Football", "hoops": "Basketball", "nhl": "Hockey"}
def league_of(q):
    ls = [x[1] for x in I.get(q, {}).get("league", []) if x[1]]
    if any("G League" in l for l in ls): return "NBA G League"
    top = ["National Football League", "National Basketball Association", "Women's National Basketball Association", "National Hockey League"]
    return next((l for l in top if l in ls), None) or next((l for l in ls if MAJOR.match(l)), ls[0] if ls else None)
SHORT = {"National Football League": "NFL", "National Basketball Association": "NBA", "Women's National Basketball Association": "WNBA", "American Basketball Association": "ABA",
         "National Hockey League": "NHL", "World Hockey Association": "WHA", "Professional Women's Hockey League": "PWHL", "American Football League": "AFL"}
SPORT_WORD = {"nfl": r"football", "hoops": r"basketball", "nhl": r"hockey"}
def other_sport(w, q):
    """A link that lands on a team in another sport (a football page linking to baseball's Detroit Tigers) is a mistake in the source."""
    said = " ".join(types(q) + [x[1] or "" for x in I.get(q, {}).get("league", [])])
    return bool(re.search(r"baseball|football|basketball|hockey|soccer", said, re.I)) and not re.search(SPORT_WORD[w], said, re.I)
def is_team(q): return bool(q) and not any(NOT_TEAM.search(t) for t in types(q)) and any(IS_TEAM.search(t) for t in types(q))

YR = r"\d{4}"
def plainbox(s):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\{\{(?:nfly|nhly|nbay|wnbay|NFL Year|aafc year|aflyear)\|(\d{4})(?:\|(\d{4}))?[^}]*\}\}", lambda m: m[1] + ("–" + m[2] if m[2] else ""), s, flags=re.I)
    s = re.sub(r"\[\[([^\[\]|]*\|)?([^\[\]]*)\]\]", r"\2", s)
    s = re.sub(r"\{\{efn.*?\}\}|'{2,}|\{\{(?:nowrap|small)\|", "", s, flags=re.S)
    return re.sub(r"<[^>]+>", "\n", s)
SPAN = YR + r"(?:\s*[–-]\s*(?:" + YR + r"|\d\d(?!\d)|present))?"
def names_over_time(t, known):
    """[[name, first year, last year or None]] as dated in the franchise's own infobox."""
    box = plainbox(BOX.get(t, "").split("\n'''")[0]); out = []
    for n in known:
        if n not in box: continue
        for m in re.finditer(r"(?:^|\n|=)[ *]*" + re.escape(n) + r"[\s*]*\(?\s*(" + SPAN + r"(?:[,;\s]*(?:and )?(?:\([A-Z]+\)\s*)?" + SPAN + r")*)", box):
            got = [[int(a), None if b == "present" else int(b) if len(b) == 4 else int(a[:2] + b) if b else int(a)] for a, b in re.findall(r"(" + YR + r")(?:\s*[–-]\s*(" + YR + r"|\d\d(?!\d)|present))?", m[1])]
            kept = 0
            for a, b in got:
                if (b == a and a > 1951) or (b is not None and b < a): continue      # a lone recent year is a stray date, not an era
                kept += 1
                if out and out[-1][0] == n and out[-1][2] == a: out[-1][2] = b     # 1972-1979 (WHA), 1979-1997 (NHL)
                elif [n, a, b] not in out: out.append([n, a, b])
            if kept: break
    return sorted(out, key=lambda x: x[1])
bare = lambda t: re.sub(r"\s*\(.*\)$", "", t)
MERGED = {"Card-Pitt", "Steagles", "Phil-Pitt Steagles"}              # two clubs sharing one wartime season, not a franchise
def current(t):
    """'History of the Detroit Lions' is about the Detroit Lions."""
    m = re.match(r"History of the (.+)$", t)
    return m[1] if m and T.get(m[1], {}).get("qid") else t
HIST, CANON = {}, {}
for w in ("nfl", "hoops", "nhl"):
    known = [n for n in D[w]["teams"] if len(n) > 5 and "/" not in n]
    arts = collections.Counter()
    for d, c in LINKS["team"][w].items():
        for t, n in c.items():
            if T[t].get("qid"): arts[current(T[t]["title"])] += n
    for t in arts:
        h = names_over_time(t, sorted(set(known) | {bare(t)})) if t in BOX else []
        if h: HIST[(w, t)] = h
    # One franchise only when each article's dated history names the other.
    up = {t: t for t in arts}
    def root(t):
        while up[t] != t: t = up[t]
        return t
    said = {t: {n[0] for n in HIST.get((w, t), [])} - MERGED for t in arts}
    dated = [t for t in arts if said[t] and t not in MERGED]
    for t in dated:
        for u in dated:
            if t < u and bare(u) in said[t] and bare(t) in said[u]: up[root(u)] = root(t)
    groups = collections.defaultdict(list)
    for t in arts: groups[root(t)].append(t)
    for g in groups.values():
        live = [t for t in g if any(n == bare(t) and b is None for x in g for n, a, b in HIST.get((w, x), []))]
        c = max(live or g, key=lambda t: (arts[t], t))
        for t in g: CANON[(w, t)] = c
        HIST[(w, c)] = sorted((list(x) for x in {tuple(n) for x in g for n in HIST.get((w, x), [])}), key=lambda x: (x[1], x[2] or 9999))
def franchise(w, t): t = current(t); return CANON.get((w, t), t)
TV = {}
def add_wiki_team(w, t):
    t = franchise(w, t); q = T[t]["qid"] if t in T else None
    if not q: return None
    lg = league_of(q); lg = SHORT.get(lg, lg)
    h = HIST.get((w, t)) or []
    return add_team("wd:" + q, slug(f"{lg if lg in SHORT.values() else SPORT[w]} {t}"), {"league": lg, "sport": SPORT[w], "name": t, "city": town(q), "names": h, "source": wiki(t), "checked": CHECKED}, wikidata=q, wikipedia=t)
AMBIG_T = {}
for w in ("nfl", "hoops", "nhl"):
    cnt = collections.Counter(D[w]["teams"][i] for r in D[w]["rows"] for i in r[9])
    for n in D[w]["teams"]:
        k = re.sub(r"^[→\s*]+", "", n); v = collections.Counter(); bad = collections.Counter()
        for t, m in (LINKS["team"][w].get(n) or LINKS["team"][w].get(k) or {}).items():
            x = T[t]
            if x.get("qid") and not x.get("disambig") and is_team(x["qid"]) and not other_sport(w, x["qid"]): v[franchise(w, x["title"])] += m
            else: bad[x["title"]] += m
        t = settled(v, cnt[n])
        if not t and len(v) == 1:                    # few links, but the name is the team's own title or one its dated history lists
            u = next(iter(v)); t = u if k == bare(u) or k in {x[0] for x in HIST.get((w, u), [])} else None
        names["team"][w][n] = add_wiki_team(w, t) if t else None
        if not names["team"][w][n]:
            AMBIG_T[(w, n)] = k
            review["team"].append({"wing": w, "name": n, "people": cnt[n], "candidates": [[add_wiki_team(w, x) or x, m] for x, m in v.most_common(5)], "other_links": [x for x, _ in bad.most_common(3)],
                                   "why": "used for more than one team" if len(v) > 1 else "too few linked pages to be sure" if v else "no source ties this name to a team"})
# Olympics: the team is a country
for n in D["olympics"]["teams"]:
    names["team"]["olympics"][n] = add_team("olympic:" + n, "olympic-" + slug(n), {"league": "Olympics", "sport": None, "name": n, "city": None, "country": REG.by["place"].get("region:" + n), "names": [], "source": "https://www.olympedia.org/countries", "checked": CHECKED})

# ---------------------------------------------------------------- people: outside ids, and their own links for ambiguous names
def ids_from(path, label):
    by = {}
    for k, b in rj(RAW, *path.split("/")).items():
        if b.get("wp") or label == "olympic": by[page_of(b.get("wp")) or title(k)] = (k, b)
    return by
BIO = {"nfl": ids_from("wd_bio.json", "nfl"), "hoops": ids_from("hoops/wd_bio.json", "hoops"), "nhl": ids_from("nhl/wd_bio.json", "nhl"), "olympics": ids_from("olympics/list_bio.json", "olympic")}
BIO["olympics"].update({k: v for k, v in ids_from("olympics/bio.json", "oly").items() if k not in BIO["olympics"]})
SITE = {"NBA": "basketball_reference", "WNBA": "basketball_reference_wnba", "NHL": "hockey_reference", "WHA": "hockey_reference"}
OWNER, nofind = {}, collections.Counter()
APP = collections.defaultdict(set)
for r in csv.DictReader(open(os.path.join(RAW, "lahman", "Appearances.csv"), encoding="utf-8-sig")):
    f = ERA.get((r["teamID"], int(r["yearID"])))
    if f: APP[r["playerID"]].add(f)
PEOPLE = {r["playerID"]: r for r in csv.DictReader(open(os.path.join(RAW, "lahman", "People.csv"), encoding="utf-8-sig"))}
person_link = {}
def claim(pid, src, val):
    if not val: return
    o = OWNER.setdefault((src, val), pid)
    if o != pid: review["person"].append({"ids": [o, pid], "source": src, "value": val, "why": "two rooms share one outside id; may be one person"}); return
    ext["person"][pid][src] = val
for w in WINGS:
    for r in D[w]["rows"]:
        pid, src = r[0], r[14]
        if w == "mlb":
            claim(pid, "lahman", src); p = PEOPLE.get(src, {}); claim(pid, "baseball_reference", p.get("bbrefID")); claim(pid, "retrosheet", p.get("retroID"))
            mine = {n: [MLBID[f] for f in HOLD[n] if f in APP[src]] for n in (D[w]["teams"][i] for i in r[9]) if n in HOLD}
            own = {n: v[0] if len(v) == 1 else v for n, v in mine.items() if v}
            if own: person_link[pid] = {"team": own}
            continue
        pg = page_of(src)
        if pg: ext["person"][pid]["wikipedia"] = pg
        k, b = BIO[w].get(pg, (None, None)) if pg else (None, None)
        if not b:
            m = re.search(r"pro-football-reference\.com/players/./(\w[^/]*)\.htm", src or ""); o = re.search(r"olympedia\.org/athletes/(\d+)", src or "")
            if m: claim(pid, "pro_football_reference", m[1])
            elif o: claim(pid, "olympedia", o[1])
            nofind[w] += 1; continue
        claim(pid, "wikidata", b.get("qid") or (k if re.match(r"Q\d+$", k) else None))
        if b.get("pfr"): claim(pid, "pro_football_reference", b["pfr"].split("/")[-1])
        if b.get("league") in SITE and b.get("id"): claim(pid, SITE[b["league"]], b["id"].split("/")[-1])
        if b.get("olympedia"): claim(pid, "olympedia", b["olympedia"])
for w, p in (("nfl", "wiki_infobox.jsonl.gz"), ("hoops", "hoops/infobox.jsonl.gz"), ("nhl", "nhl/infobox.jsonl.gz")):
    row = {page_of(r[14]): r for r in D[w]["rows"] if page_of(r[14])}
    for line in gzip.open(os.path.join(RAW, p), "rt", encoding="utf-8"):
        x = json.loads(line); r = row.get(title(x["title"])) or row.get(title(x.get("page") or ""))
        if not r: continue
        teams = {D[w]["teams"][i] for i in r[9] if (w, D[w]["teams"][i]) in AMBIG_T}; cols = {c for c in D[w].get("colleges", ["—"])[r[8]].split("; ") if c in AMBIG_C}
        if not teams and not cols: continue
        own = {"team": collections.defaultdict(set), "college": collections.defaultdict(set)}
        for k, v in fields(x.get("infobox") or "").items():
            kind = "college" if COLLEGE_FIELD.match(k) else "team" if TEAM_FIELD.match(k) else None
            for m in LINK.finditer(v) if kind else ():
                d = re.sub(r"'{2,}|<[^>]*>|\{\{nowrap\|", "", m.group(2) or m.group(1)).strip(); t = title(m.group(1))
                if kind == "team" and T.get(t, {}).get("qid") and is_team(T[t]["qid"]) and not other_sport(w, T[t]["qid"]): own[kind][d].add(add_wiki_team(w, T[t]["title"]))
                if kind == "college" and school_of(t): own[kind][d].add(add_college(school_of(t)))
        for kind, ns, amb in (("team", teams, lambda n: AMBIG_T[(w, n)]), ("college", cols, lambda n: AMBIG_C[n])):
            for n in ns:
                got = sorted((own[kind].get(n) or own[kind].get(amb(n)) or set()) - {None})
                if got: person_link.setdefault(r[0], {}).setdefault(kind, {})[n] = got[0] if len(got) == 1 else got

# how many people behind each ambiguous name were settled one by one
done = collections.Counter((k, n) for p in person_link.values() for k, v in p.items() for n in v)
for kind in ("team", "college"):
    for x in review[kind]: x["settled_by_own_page"] = done[(kind, x["name"])]
    review[kind].sort(key=lambda x: (-(x["people"] - x["settled_by_own_page"]), x["name"]))
for n, fs in HOLD.items(): review["team"].append({"wing": "mlb", "name": n, "candidates": [[MLBID[f], len(FR[f][n])] for f in fs], "settled_by_own_page": done[("team", n)], "why": "several franchises used this name; settled per player from Lahman appearances" if fs else "not a Lahman team name"})

os.makedirs(OUT, exist_ok=True)
for f, d in (("ids.json", REG.ids), ("place.json", place), ("team.json", team), ("college.json", college), ("external_id.json", ext), ("names.json", names), ("person_link.json", person_link), ("review.json", review)): wj(f, d)
print(f"places {len(place)}, teams {len(team)}, colleges {len(college)}, people with an outside id {sum(1 for v in ext['person'].values() if v)}")
for w in WINGS:
    tot = ok = 0
    for r in D[w]["rows"]:
        for i in r[9]: n = D[w]["teams"][i]; tot += 1; ok += bool(names["team"][w][n]) or n in person_link.get(r[0], {}).get("team", {})
    print(f"  {w}: {sum(v is not None for v in names['team'][w].values())}/{len(names['team'][w])} team names, {ok}/{tot} player-team links settled; no Wikidata record {nofind[w]}")
tot = ok = 0
for w in ("nfl", "mlb", "hoops"):
    for r in D[w]["rows"]:
        for c in D[w]["colleges"][r[8]].split("; "):
            if c not in ("", "—"): tot += 1; ok += bool(names["college"][c]) or c in person_link.get(r[0], {}).get("college", {})
print(f"  colleges: {sum(v is not None for v in names['college'].values())}/{len(names['college'])} names, {ok}/{tot} player-college links settled")
print("review:", {k: len(v) for k, v in review.items()})
