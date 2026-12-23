#!/usr/bin/env python3
"""Build the shared tables behind the rooms: place, team, college, person ids and the external_id crosswalk.

Reads the built wings (data/*.json), the featured rooms in index.html, hand corrections (data/curated.json) and
data-raw/entities/ (tools/fetch_entities.py), data-raw/lahman/ and the Wikidata bios. Writes data/model/:

  ids.json          the id register. Ids are only ever added. Each id lists the keys (outside ids) it answers to.
  place.json        name, parent, lat/long
  league.json       name, sport, level, country
  team.json         league, names over time, city (and college, for a college program)
  college.json      name, place, conference by season (filled by the competition layer)
  external_id.json  {person|team|college: {our id: {source: outside id}}}
  names.json        wing text -> our id, so a reader of the wing files can join to these tables
  person_link.json  people whose own source settles a name that is ambiguous for everybody else
  review.json       every name that did not match cleanly, and every pair of rooms sharing an outside id with its verdict

data/model_decisions.json holds verdicts reached by hand. This script reads it and never writes it.
A name is accepted only when a source settles it. Run after every wing build, then tools/check_model.py.
"""
import collections, csv, glob, gzip, json, os, re, sys, unicodedata, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_ids import Register, slug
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
def wiki(t): return "https://en.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"), safe="()',:!")
def wikidata(q): return "https://www.wikidata.org/wiki/" + q
def page_of(url): return title(urllib.parse.unquote(url.split("/wiki/", 1)[1])) if url and "/wiki/" in url else None

review = collections.defaultdict(list)

# ---------------------------------------------------------------- the id register
REG = Register(os.path.join(OUT, "ids.json"), review["id_conflict"])

# ---------------------------------------------------------------- inputs
D = {w: rj(ROOT, "data", w + ".json") for w in WINGS}
CUR = rj(ROOT, "data", "curated.json", default={})
DECISIONS = rj(ROOT, "data", "model_decisions.json", default={"person_pairs": []})
DECIDED = {frozenset(p["ids"]): p for p in DECISIONS["person_pairs"]}
FIXES = rj(ROOT, "data", "room_fixes.json", default={"merge": [], "source": [], "wrong_link": []})      # already applied to the wings by tools/fix_rooms.py
MERGED_ROOM = {m["drop"]: m["keep"] for m in FIXES["merge"]}; RELINKED = {x["id"] for x in FIXES["source"] + FIXES["wrong_link"]}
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

if "new-york-ny" in place and "new-york-city-ny" in place:
    review["place"].append({"id": "new-york-ny", "same_as": "new-york-city-ny", "name": "New York, NY", "why": "one city under two labels; Lahman says New York, Wikidata says New York City. Not merged: the site's hometown pages use the label"})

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
NAMED = DECISIONS.get("college_names", {})              # spellings settled by hand; the ids are checked once every school is in the table
for c, n in sorted(used.items()):
    k = clean_college(c)
    by_hand = NAMED.get(c)
    if by_hand: names["college"][c] = by_hand; continue
    v = VOTES.get(k) or VOTES.get(c) or collections.Counter(); q = settled(v, n)
    if not q and len(v) < 2:
        x = T.get(title(k)) if k else None
        # an unlinked name counts only if it is itself the title of (or a redirect to) a school's article
        if x and x.get("qid") and not x.get("disambig"): 
            q = x["qid"] if is_school(x["qid"]) and (not v or x["qid"] in v) else None
    if not q and "[[" in c: q = school_of(title(k))          # leftover wiki code names the article outright
    names["college"][c] = add_college(q) if q else None
    if not q:
        AMBIG_C[c] = k
        review["college"].append({"name": c, "people": n, "candidates": [[add_college(x), m] for x, m in v.most_common(5)],
                                  "why": "used for more than one school" if len(v) > 1 else "too few linked pages to be sure" if v else "no source ties this name to a school"})

# ---------------------------------------------------------------- teams
SHORT = {"National Football League": "NFL", "National Basketball Association": "NBA", "Women's National Basketball Association": "WNBA", "American Basketball Association": "ABA",
         "National Hockey League": "NHL", "World Hockey Association": "WHA", "Professional Women's Hockey League": "PWHL"}
team, league = {}, {}
# Lahman's league codes, from its documentation. NN2 and NNL are two different leagues that both called themselves the Negro National League.
LAHMAN_LG = {"MLB": "Major League Baseball", "NA": "National Association", "AA": "American Association", "UA": "Union Association", "PL": "Players' League", "FL": "Federal League",
             "NNL": "Negro National League (1920-1931)", "NN2": "Negro National League (1933-1948)", "NAL": "Negro American League", "ECL": "Eastern Colored League", "ANL": "American Negro League",
             "EWL": "East-West League", "NSL": "Negro Southern League"}
LAHMAN_OTHER = {"IND": "Independent Negro league clubs", "EAS": "Negro leagues all-star squads, East", "WES": "Negro leagues all-star squads, West"}
COUNTRY = {"nfl": "united-states", "american-football-league-1960-1969": "united-states", "wnba": "united-states", "mlb": None, "nba": None, "nhl": None}                    # MLB, NBA and NHL play in two countries
def add_league(name, sport, q=None, source=None):
    """A league's id. Two leagues may share a name (the CFL's and the PBA's 'National League'), so Wikidata's id is the key when there is one."""
    if not name: return None
    i = REG.get("league", ["wd:" + q if q else "league:" + name], {"Major League Baseball": "mlb"}.get(name) or slug(SHORT.get(name, name)))
    level = "international" if name == "Olympics" else "pro" if name in ("All-America Football Conference", "American Football League (1960-1969)") else "college" if re.search(r"NCAA|NAIA|college|U Sports|Southeastern Conference|Big Ten|Big 12|Conference$", name, re.I) else "pro" if name in SHORT or name in SHORT.values() or source == LAHMAN_SRC else None
    league.setdefault(i, {"name": next((k for k, v in SHORT.items() if v == name), name), "sport": sport, "level": level, "country": COUNTRY.get(i),
                          "source": source or (wikidata(q) if q else None), "checked": CHECKED})
    return i
add_league("American Football League (1960-1969)", "Football", source="https://en.wikipedia.org/wiki/American_Football_League")      # used by tools/build_stints.py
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
    MLBID[f] = add_team("lahman:" + f, slug(f"{lg} {last}"), {"league": add_league(LAHMAN_LG.get(lg) or LAHMAN_OTHER.get(lg) or lg, "Baseball", source=LAHMAN_SRC), "sport": "Baseball", "name": last, "city": None, "source": LAHMAN_SRC, "checked": CHECKED,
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
    qs = {x[1]: x[0] for x in I.get(q, {}).get("league", []) if x[1]}; ls = list(qs)
    g = next((l for l in ls if "G League" in l), None)
    if g: return "NBA G League", qs[g]
    top = ["National Football League", "National Basketball Association", "Women's National Basketball Association", "National Hockey League"]
    l = next((l for l in top if l in ls), None) or next((l for l in ls if MAJOR.match(l)), ls[0] if ls else None)
    return l, qs.get(l)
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
    if re.search(r"\{\{(?:ubl|unbulleted list|plainlist|flatlist)", s, re.I): s = re.sub(r"\|(?!\s*\w+\s*=)", "\n", s)      # list templates put each line between bars
    return re.sub(r"<[^>]+>", "\n", s)
SPAN = YR + r"(?:\s*[–-]\s*(?:" + YR + r"|\d\d(?!\d)|present))?"
def names_over_time(t, known):
    """[[name, first year, last year or None]] as dated in the franchise's own infobox."""
    box = plainbox(BOX.get(t, "").split("\n'''")[0]); out = []
    for n in known:
        if n not in box: continue
        for m in re.finditer(r"(?:^|\n|=)[ *]*" + re.escape(n) + r"[\s*]*(?:\([A-Z]{2,5}(?:/[A-Z]{2,5})?\)\s*)?\(?\s*(" + SPAN + r"(?:[,;\s]*(?:and )?(?:\([A-Z]+\)\s*)?" + SPAN + r")*)", box):
            got = [[int(a), None if b == "present" else int(b) if len(b) == 4 else int(a[:2] + b) if b else int(a)] for a, b in re.findall(r"(" + YR + r")(?:\s*[–-]\s*(" + YR + r"|\d\d(?!\d)|present))?", m[1])]
            kept = 0
            for a, b in got:
                if (b == a and a > 1951) or (b is not None and b < a): continue      # a lone recent year is a stray date, not an era
                if any(x[0] == n and (x[2] is None or a < x[2] or (a, b) == (x[1], x[2])) for x in out if x[0] == n): continue     # the same era again, from another part of the box
                kept += 1
                if out and out[-1][0] == n and out[-1][2] == a: out[-1][2] = b     # 1972-1979 (WHA), 1979-1997 (NHL)
                elif [n, a, b] not in out: out.append([n, a, b])
    return sorted(out, key=lambda x: x[1])
bare = lambda t: re.sub(r"\s*\(.*\)$", "", t)
def gridiron_history(t):
    """An NFL franchise's names over time from its 'Infobox gridiron football team': the former names in hist_misc, each with
    its years, and the current name from hist_yr ("1946–1995, 1999": the Browns' two eras), the last era open-ended.
    names_over_time reads only names the wing files use and never dates the current one, so 19 current franchises had no
    history and Washington's stopped at the Football Team (2021). None when the article has no such infobox."""
    box = BOX.get(t, "")
    if not re.search(r"\{\{\s*Infobox (?:gridiron football|NFL) team", box, re.I): return None
    def field(k):
        m = re.search(r"\n\|\s*" + k + r"\s*=([^\n]*(?:\n(?!\s*\|)[^\n]*)*)", box)
        return plainbox(m[1]) if m else ""
    def spans(x):
        out = []
        for a, b in re.findall(r"(" + YR + r")(?:\s*[–-]\s*(" + YR + r"|\d\d(?!\d)|present))?", x):
            out.append([int(a), None if b == "present" else int(b) if len(b) == 4 else int(a[:2] + b) if b else int(a)])
        return out
    out = []
    for ln in "\n".join(field(k) for k in ("hist_misc", "hist_misc2", "hist_misc3")).split("\n"):
        if not ln.strip().startswith("*") or ln.strip().startswith("**"): continue
        m = re.match(r"[*\s]*(.+?)\s*\((" + YR + r"[^)]*)\)", ln.strip())
        if not m: continue
        n = re.sub(r'["\']', "", m[1]).strip()
        out += [[n, a, b] for a, b in spans(m[2])]
    name = plainbox(field("name")).strip() or bare(t)
    cur = spans(field("hist_yr"))
    if not cur:
        return sorted(out, key=lambda x: x[1]) or None
    for i, (a, b) in enumerate(cur):
        out.append([name, a, None if i == len(cur) - 1 else (b if b != a or i < len(cur) - 1 else a)])
    return sorted(out, key=lambda x: (x[1], x[2] or 9999))
MERGED = {"Card-Pitt", "Steagles", "Phil-Pitt Steagles"}              # two clubs sharing one wartime season, not a franchise
def current(t):
    """'History of the Detroit Lions' is about the Detroit Lions."""
    m = re.match(r"History of the (.+)$", t)
    return m[1] if m and T.get(m[1], {}).get("qid") else t
HIST, CANON, GROUP, SAME_NAME = {}, {}, {}, []
for w in ("nfl", "hoops", "nhl"):
    known = [n for n in D[w]["teams"] if len(n) > 5 and "/" not in n]
    arts = collections.Counter()
    for d, c in LINKS["team"][w].items():
        for t, n in c.items():
            if T[t].get("qid"): arts[current(T[t]["title"])] += n
    for t in arts:
        h = names_over_time(t, sorted(set(known) | {bare(t)})) if t in BOX else []
        if h: HIST[(w, t)] = h
    # One franchise only when each article's dated history names the other. Two clubs that merely share a name
    # (the Winnipeg Jets of 1972 and of 2011) each list that name, so a shared name proves nothing.
    up = {t: t for t in arts}
    def root(t):
        while up[t] != t: t = up[t]
        return t
    said = {t: {n[0] for n in HIST.get((w, t), [])} - MERGED for t in arts}
    dated = [t for t in arts if said[t] and t not in MERGED]
    for t in dated:
        for u in dated:
            if t < u and bare(t) != bare(u) and bare(u) in said[t] and bare(t) in said[u]: up[root(u)] = root(t)
    for t in dated:
        for u in dated:
            if t < u and bare(t) == bare(u) and root(t) != root(u) and any(n[0] == bare(t) and n[1] not in {x[1] for x in HIST[(w, t)] if x[0] == n[0]} ^ {n[1]} for n in HIST[(w, u)]):
                SAME_NAME.append((w, t, u))
    groups = collections.defaultdict(list)
    for t in arts: groups[root(t)].append(t)
    for g in groups.values():
        live = [t for t in g if any(n == bare(t) and b is None for x in g for n, a, b in HIST.get((w, x), []))]
        c = max(live or g, key=lambda t: ("(" not in t, arts[t], t))
        for t in g: CANON[(w, t)] = c
        GROUP[(w, c)] = sorted(g)
        if len({bare(t) for t in g}) < len(g): review["team"].append({"wing": w, "name": bare(c), "articles": sorted(g), "people": 0, "candidates": [], "why": "two clubs of one name, joined because each article lists the other as its own history; confirm they are one franchise"})
        HIST[(w, c)] = sorted((list(x) for x in {tuple(n) for x in g for n in HIST.get((w, x), [])}), key=lambda x: (x[1], x[2] or 9999))
def franchise(w, t): t = current(t); return CANON.get((w, t), t)
CBB = "ncaa-division-i-mens-basketball"
def add_wiki_team(w, t):
    t = franchise(w, t); q = T[t]["qid"] if t in T else None
    if not q: return None
    lg, lq = league_of(q)
    if not lg: lg, lq = next(((a, b) for a, b in (league_of((T.get(x) or {}).get("qid")) for x in GROUP.get((w, t), [])) if a), (None, None))     # a former name's article may carry the league
    lid = add_league(lg, SPORT[w], lq); lg = SHORT.get(lg, lg)
    if lid == CBB: return None                       # men's Division I programs come from tools/load_cbb.py, with their own ids
    h = (gridiron_history(t) if w == "nfl" else None) or HIST.get((w, t)) or []
    return add_team("wd:" + q, slug(f"{lg if lg in SHORT.values() else SPORT[w]} {t}"), {"league": lid, "sport": SPORT[w], "name": t, "city": town(q), "names": h, "source": wiki(t), "checked": CHECKED}, wikidata=q, wikipedia=t)
for w, t, u in SAME_NAME:
    review["team"].append({"wing": w, "name": bare(t), "articles": [t, u], "people": 0, "candidates": [], "why": "two articles share this name and an overlapping history; kept as two clubs"})
add_league("NCAA Division I men's basketball", "Basketball", "Q94861615")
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
    names["team"]["olympics"][n] = add_team("olympic:" + n, "olympic-" + slug(n), {"league": add_league("Olympics", None, source="https://www.olympedia.org/"), "sport": None, "name": n, "city": None, "country": REG.by["place"].get("region:" + n), "names": [], "source": "https://www.olympedia.org/countries", "checked": CHECKED})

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
CLAIMS = collections.defaultdict(list)
# an outside id a room's article gives wrongly (data/model_decisions.json "outside_ids"): the decision's value replaces it
ID_FIX = {pid: {k: v for k, v in d.items() if k not in ("wrong", "reason", "source", "checked")} for pid, d in DECISIONS.get("outside_ids", {}).get("rooms", {}).items()}
def claim(pid, src, val):
    if pid in ID_FIX and src in ID_FIX[pid]: val = ID_FIX[pid][src]
    if val: CLAIMS[(src, val)].append(pid)
WRONG = {i for p in DECIDED.values() if p["verdict"] == "wrong link" and p["belongs_to"] for i in p["ids"] if i != p["belongs_to"]}   # rooms whose article is about somebody else
# Baseball rooms link to Baseball-Reference. Lahman's own player id usually matches that id, but not always, and Lahman sometimes gives
# two players one Baseball-Reference id. The room's own name, team names and years say which Lahman player it is.
BY_BBREF, LTEAMS, LYEARS = collections.defaultdict(list), collections.defaultdict(set), collections.defaultdict(set)
for k, p in PEOPLE.items(): BY_BBREF[p["bbrefID"]].append(k)
TNAME = {(r["teamID"], r["yearID"]): "Los Angeles Angels" if r["franchID"] == "ANA" and int(r["yearID"]) >= 2016 else r["name"] for r in csv.DictReader(open(os.path.join(RAW, "lahman", "Teams.csv"), encoding="utf-8-sig"))}
for r in csv.DictReader(open(os.path.join(RAW, "lahman", "Appearances.csv"), encoding="utf-8-sig")):
    if (r["teamID"], r["yearID"]) in TNAME and r["lgID"] not in ("EAS", "WES"): LTEAMS[r["playerID"]].add(TNAME[(r["teamID"], r["yearID"])]); LYEARS[r["playerID"]].add(int(r["yearID"]))
LAHMAN = {x["id"]: x["lahman"] for x in FIXES["source"]}      # rooms whose link goes to Lahman itself
for r in D["mlb"]["rows"]:
    if r[0] in LAHMAN: continue
    nm = {D["mlb"]["teams"][i] for i in r[9]}; y0 = int(r[10][:4])
    fit = [k for k in BY_BBREF[r[14]] if LTEAMS[k] == nm and min(LYEARS[k]) == y0]
    if len(fit) > 1: fit = [k for k in fit if slug(PEOPLE[k]["nameFirst"] + " " + PEOPLE[k]["nameLast"]) == slug(r[1])]      # some have no Baseball-Reference id at all
    if len(fit) == 1: LAHMAN[r[0]] = fit[0]
    else: review["lahman"].append({"id": r[0], "baseball_reference": r[14], "candidates": fit, "why": "no single Lahman player has this room's teams and first season"})
for w, rows in [(w, D[w]["rows"]) for w in WINGS] + [(m["drop_wing"], [(m["keep"],) + (None,) * 13 + (m["drop_source"],)]) for m in FIXES["merge"] if m.get("drop_source")]:
    for r in rows:                                   # a merged room also answers to the outside ids of the room it took in
        pid, src = r[0], r[14]
        if w == "mlb":
            src = LAHMAN.get(pid); p = PEOPLE.get(src, {}); claim(pid, "lahman", src)
            # Lahman sometimes gives a player another man's Baseball-Reference id. The id spells the player's first name (lockhHU01 is Hubert, not A.J.).
            q = PEOPLE.get(r[14]); code = re.sub(r"\d+$", "", r[14])[-2:]
            fits = lambda m: any(slug(x).replace("-", "").startswith(code) for x in (m["nameFirst"] + " " + m["nameGiven"]).split())
            if q and r[14] != src and q["bbrefID"] != r[14] and not fits(p) and fits(q): review["baseball_reference"].append({"id": pid, "held_back": r[14], "looks_like": next((k for k, v in LAHMAN.items() if v == r[14]), r[14]), "why": "the room links to a Baseball-Reference page that looks like another player's"})
            elif not r[14].startswith("http"): claim(pid, "baseball_reference", r[14])
            claim(pid, "retrosheet", p.get("retroID"))
            mine = {n: [MLBID[f] for f in HOLD[n] if f in APP[src]] for n in (D[w]["teams"][i] for i in r[9]) if n in HOLD}
            own = {n: v[0] if len(v) == 1 else v for n, v in mine.items() if v}
            if own: person_link[pid] = {"team": own}
            continue
        pg = page_of(src)
        if pid in WRONG: continue
        if pg: ext["person"][pid].setdefault("wikipedia", pg)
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
def team_id(w, t):
    i = REG.by["team"].get("wd:" + (T.get(franchise(w, t)) or {}).get("qid", "-")); return i if i in team else None
# each person's own article, when it really is about them
ART = {}
NO_COLLEGE = {"No College", "None", "none"}
for w, p in (("nfl", "wiki_infobox.jsonl.gz"), ("hoops", "hoops/infobox.jsonl.gz"), ("nhl", "nhl/infobox.jsonl.gz")):
    row = collections.defaultdict(list)
    for r in D[w]["rows"]:
        if page_of(r[14]) and r[0] not in WRONG: row[page_of(r[14])].append(r)
    for line in gzip.open(os.path.join(RAW, p), "rt", encoding="utf-8"):
        x = json.loads(line); rs = row.get(title(x["title"])) or row.get(title(x.get("page") or "")) or []
        if not rs: continue
        own = {"team": collections.defaultdict(set), "college": collections.defaultdict(set)}
        wanted = {y for r in rs for i in r[9] for n in [D[w]["teams"][i]] if (w, n) in AMBIG_T for y in (n, AMBIG_T[(w, n)])}      # only a name a room uses may add a team
        for k, v in fields(x.get("infobox") or "").items():
            kind = "college" if COLLEGE_FIELD.match(k) else "team" if TEAM_FIELD.match(k) else None
            for m in LINK.finditer(v) if kind else ():
                d = re.sub(r"'{2,}|<[^>]*>|\{\{nowrap\|", "", m.group(2) or m.group(1)).strip(); t = title(m.group(1))
                if kind == "team" and T.get(t, {}).get("qid") and is_team(T[t]["qid"]) and not other_sport(w, T[t]["qid"]): own[kind][d].add(add_wiki_team(w, T[t]["title"]) if d in wanted else team_id(w, T[t]["title"]))
                if kind == "college" and school_of(t): own[kind][d].add(add_college(school_of(t)))
        for r in rs:
            ours = {D[w]["teams"][i] for i in r[9]}; ids = {names["team"][w][n] for n in ours} - {None}
            listed = {i for v in own["team"].values() for i in v if i}
            said = x.get("infobox") or ""                                                           # the rosters' teams by name or nickname, anywhere in the article's box
            if w == "nfl" and r[0] not in DECISIONS.get("articles", {}).get("rooms", {}) and any(i.startswith("nfl-") for i in listed) and ours and not ids & listed and not any(n in said or n.split()[-1] in said for n in ours):
                review["article"].append({"id": r[0], "article": x["title"], "room_teams": sorted(ours), "article_teams": sorted(listed), "why": "the linked article names none of this room's teams; it may be about another player of the same name"}); ext["person"][r[0]].pop("wikipedia", None); continue
            ART.setdefault(r[0], own)
for w in ("nfl", "hoops", "nhl"):
    for r in D[w]["rows"]:
        own = ART.get(r[0])
        if not own: continue
        for n in {D[w]["teams"][i] for i in r[9]}:
            if (w, n) not in AMBIG_T: continue
            got = sorted((own["team"].get(n) or own["team"].get(AMBIG_T[(w, n)]) or set()) - {None})
            if got: person_link.setdefault(r[0], {}).setdefault("team", {})[n] = got[0] if len(got) == 1 else got

# ---------------------------------------------------------------- colleges whose name alone does not settle it
PLAIN = {"university", "college", "univ", "coll", "state", "st", "of", "the", "at", "and", "cc", "jc", "comm", "community", "junior", "county", "institute", "a", "in", "u", "men", "s", "mens", "football", "basketball"}
def words(x): return {t for t in re.split(r"[^a-z0-9]+", unicodedata.normalize("NFKD", x.lower().replace("&amp;", "&")).encode("ascii", "ignore").decode()) if t}
def key_words(x): return words(x) - PLAIN
CWORDS = {i: words(c["name"]) | words(ext["college"][i].get("wikipedia", "")) for i, c in college.items()}
HOW = collections.Counter()
def link_college(pid, n, i, how): person_link.setdefault(pid, {}).setdefault("college", {})[n] = i; HOW[how] += 1
ROOMS = []                                                      # (wing, person, career start, college names)
for w in ("nfl", "mlb", "hoops"):
    for r in D[w]["rows"]:
        cs = [c for c in D[w]["colleges"][r[8]].split("; ") if c not in ("", "—") and c not in NO_COLLEGE]
        if cs: ROOMS.append((w, r[0], int(r[10][:4]), cs, [(D[w]["awards"][x[0]][0]) for x in r[12]]))
def mine(pid, n): return names["college"][n] or person_link.get(pid, {}).get("college", {}).get(n)
# 0. nflverse's own spelling. Its players table writes Ohio's school "Miami (Ohio)" or "Miami, O." (64 rows) and the University
# of Miami plain "Miami": all 76 plain-"Miami" rows that carry a conference say ACC, none MAC. The season rosters before 1970
# also write Ohio's players plain "Miami", so only a player whose players-table entry says plain "Miami" is settled this way.
PCSV = list(csv.DictReader(open(os.path.join(RAW, "players.csv"), encoding="utf-8")))
PC_PFR = {r["pfr_id"]: r for r in PCSV if r["pfr_id"]}
_pn = lambda n: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", (n or "").lower()))
PC_NAME = collections.defaultdict(list)
for r in PCSV:
    if r["rookie_season"]: PC_NAME[(_pn(r["display_name"]), int(r["rookie_season"]))].append(r)
NFL_NAME = {r[0]: r[1] for r in D["nfl"]["rows"]}
NFLVERSE_PLAIN = {"Miami": "university-of-miami"}
def players_row(pid, y):
    """The room's row in nflverse's players table: by its Pro Football Reference id, else the one row with its name and first season."""
    r = PC_PFR.get(ext["person"].get(pid, {}).get("pro_football_reference", ""))
    if r: return r
    c = PC_NAME.get((_pn(NFL_NAME.get(pid)), y), [])
    return c[0] if len(c) == 1 else None
for w, pid, y, cs, aw in ROOMS:
    if w != "nfl": continue
    for n in cs:
        if n in NFLVERSE_PLAIN and not mine(pid, n):
            r = players_row(pid, y)
            if r and n in r["college_name"].split("; "): link_college(pid, n, NFLVERSE_PLAIN[n], "nflverse spelling")
CAND = {n: {add_college(q) for q in (VOTES.get(k) or VOTES.get(n) or {})} for n, k in AMBIG_C.items()}
# 1. the person's own article: the same wording, or the one school left over once the other names are matched
SEEN_C = collections.defaultdict(collections.Counter)
for again in (1, 2):
    for w, pid, y, cs, aw in ROOMS:
        own = ART.get(pid, {}).get("college")
        if not own: continue
        for n in cs:
            if mine(pid, n): continue
            got = sorted((own.get(n) or own.get(AMBIG_C[n]) or set()) - {None})
            if len(got) == 1: link_college(pid, n, got[0], "own article"); SEEN_C[n][got[0]] += 1
        left = [n for n in cs if not mine(pid, n)]; rest = {i for v in own.values() for i in v} - {mine(pid, n) for n in cs}
        if len(left) == 1 and len(rest) == 1:
            n, i = left[0], next(iter(rest)); said = words(" ".join(d for d, v in own.items() if i in v))
            if i in CAND[n] or (key_words(n) and key_words(n) <= CWORDS.get(i, words(college[i]["name"])) | said): link_college(pid, n, i, "own article"); SEEN_C[n][i] += 1
# 2. a spelling that every checked person used for one school, with no other school it could mean
for n in sorted(AMBIG_C):
    v = SEEN_C[n]; kw = key_words(n)
    if len(v) == 1 and sum(v.values()) >= 3 and CAND[n] <= set(v) and kw:
        i = next(iter(v))
        if not any(j != i and kw <= ws for j, ws in CWORDS.items()): names["college"][n] = i; HOW["every checked person agrees (names)"] += 1
# 3. sport and years: at least 20 checked people with this name, in this sport, whose careers began the same decade, all at one school
TEN = collections.defaultdict(collections.Counter)
for w, pid, y, cs, aw in ROOMS:
    for n in cs:
        i = person_link.get(pid, {}).get("college", {}).get(n)
        if i: TEN[(w, n, y // 10)][i] += 1
# 4. conference: an all-conference or conference award that players of only one of the candidate schools have won
CONF = re.compile(r"\b(?:All-)?(ACC|SEC|MAC|Big East|Big Ten|Big 12|Big Eight|Big Sky|Big South|Big West|Pac-\d+|SWC|WAC|MEAC|SWAC|Sun Belt|Conference USA|C-USA|AAC|MVC|Missouri Valley|Southland|SoCon|Southern Conference|Patriot League|Ivy League|Atlantic 10|A-10|CAA|Horizon League|Mountain West|MWC|MAAC|NEC|OVC|WCC|Summit League|America East|ASUN)\b")
AFF = collections.defaultdict(collections.Counter)
for w, pid, y, cs, aw in ROOMS:
    if len(cs) == 1 and mine(pid, cs[0]) and not isinstance(mine(pid, cs[0]), list):
        for c in {m[1] for a in aw for m in [CONF.search(a)] if m}: AFF[(w, c)][mine(pid, cs[0])] += 1
for w, pid, y, cs, aw in ROOMS:
    for n in cs:
        if mine(pid, n): continue
        cand = CAND[n] | set(SEEN_C[n])
        for c in sorted({m[1] for a in aw for m in [CONF.search(a)] if m}):
            hit = {i for i in cand if AFF[(w, c)][i]}
            if len(cand) > 1 and len(hit) == 1 and AFF[(w, c)][min(hit)] >= 3: link_college(pid, n, min(hit), "conference award"); break
        else:
            v = TEN[(w, n, y // 10)]
            if len(v) == 1 and sum(v.values()) >= 20: link_college(pid, n, next(iter(v)), "sport and years")
for n, i in NAMED.items():
    if i not in college: review["college_decision"].append({"name": n, "id": i, "why": "data/model_decisions.json points at a school that is not in the table"}); names["college"][n] = None
review["college"] = [x for x in review["college"] if not names["college"][x["name"]] and x["name"] not in NO_COLLEGE]
for x in review["college"]: x["candidates"] = [[i, VOTE] for i, VOTE in (collections.Counter(dict(x["candidates"])) | SEEN_C[x["name"]]).most_common(5)]

# how many people behind each ambiguous name were settled one by one
done = collections.Counter((k, n) for p in person_link.values() for k, v in p.items() for n in v)
for kind in ("team", "college"):
    for x in review[kind]: x["settled_one_by_one"] = done[(kind, x["name"])]
    if kind == "college":
        for x in review[kind]: x["unsettled"] = sorted(pid for w, pid, y, cs, aw in ROOMS if x["name"] in cs and not mine(pid, x["name"]))[:40]
        review[kind] = [x for x in review[kind] if x["people"] > x["settled_one_by_one"]]
    review[kind].sort(key=lambda x: (-(x["people"] - x["settled_one_by_one"]), x["name"]))
for n, fs in HOLD.items(): review["team"].append({"wing": "mlb", "name": n, "candidates": [[MLBID[f], len(FR[f][n])] for f in fs], "settled_one_by_one": done[("team", n)], "why": "several franchises used this name; settled per player from Lahman appearances" if fs else "not a Lahman team name"})

# one outside id, one room. Where two rooms claim the same id, the decision file says whose it is; nothing is merged.
pairs = collections.defaultdict(dict)
for (src, val), pids in sorted(CLAIMS.items()):
    pids = sorted(set(pids))
    if len(pids) == 1: ext["person"][pids[0]][src] = val; continue
    v = DECIDED.get(frozenset(pids)); pairs[tuple(v["ids"] if v else pids)][src] = val
    if v and v["verdict"] == "wrong link" and v["belongs_to"]: ext["person"][v["belongs_to"]][src] = val
    elif v and v["verdict"] == "same person": ext["person"][v["ids"][0]][src] = val
for p in DECIDED.values(): pairs.setdefault(tuple(p["ids"]), {})
for ids, shared in sorted(pairs.items()):
    v = DECIDED.get(frozenset(ids))
    if v and (v.get("settled") or v["verdict"] == "same person" and MERGED_ROOM.keys() & set(ids) or v["verdict"] == "wrong link" and RELINKED & set(ids)): continue      # dealt with
    review["person"].append({"ids": list(ids), "shared": shared, **({k: v[k] for k in ("verdict", "belongs_to", "reason", "source", "checked")} if v else {"verdict": "undecided", "belongs_to": None, "reason": "two rooms share an outside id and nobody has looked yet; add a verdict to data/model_decisions.json", "source": None, "checked": None})})
review["person"].sort(key=lambda x: (["undecided", "unclear", "wrong link", "same person"].index(x["verdict"]), x["ids"]))

# which team each linked article means, for tools/build_stints.py
json.dump({w: {t: team_id(w, x["title"]) for t, x in T.items() if x.get("qid") and not x.get("disambig") and team_id(w, x["title"])} for w in ("nfl", "hoops", "nhl")},
          open(os.path.join(E, "article_team.json"), "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True)
json.dump(LAHMAN, open(os.path.join(E, "lahman_room.json"), "w", encoding="utf-8"), sort_keys=True)
os.makedirs(OUT, exist_ok=True)
# a school's conference by season, from the college basketball layer once it has been loaded
cbb_team, cbb_ts = (rj(OUT, "cbb", f, default={}) for f in ("team.json", "team_season.json"))
for x in cbb_ts.values():
    c = cbb_team[x["team"]]["college"]
    if c in college and x["conference"]: college[c]["conference"].append([x["season"], x["conference"]])
for c in college.values(): c["conference"].sort()
if not review["id_conflict"]: del review["id_conflict"]
# every NFL room's colleges as a list, each tied to a college id (None where no source settles it), in the order attended when
# the room's own article lists them (infoboxes list schools in the order attended), else in the order the source gave.
# A room whose college is "No College" or "None" has an empty list and none: true.
person_college = {}
NFL_COLLEGES = [(r[0], D["nfl"]["colleges"][r[8]].split("; ")) for r in D["nfl"]["rows"]]
NFL_COLLEGES += [(a["id"], a.get("colleges") or (a.get("college") or "").split("; ")) for a in FEATURED if a["sport"] == "Football"]   # featured rooms
for rid, names_ in NFL_COLLEGES:
    r = [rid]
    raw = [c for c in names_ if c not in ("", "—", "NA", "Unknown")]      # "Unknown": no information, not "none"
    if not raw: continue
    if all(c in NO_COLLEGE for c in raw): person_college[r[0]] = {"colleges": [], "none": True}; continue
    got = [[mine(r[0], c) if not isinstance(mine(r[0], c), list) else None, c] for c in raw if c not in NO_COLLEGE]
    own = list((ART.get(r[0]) or {}).get("college", {}).values())
    pos = {}
    for k, ids in enumerate(own):
        for i in ids: pos.setdefault(i, k)
    order = "one school"
    if len(got) > 1:
        if all(g[0] in pos for g in got): got.sort(key=lambda g: pos[g[0]]); order = "as the player's own article lists them"
        else: order = "as the source lists them (not known to be the order attended)"
    person_college[r[0]] = {"colleges": got, "order": order}
for f, d in (("person_college.json", person_college), ("ids.json", REG.ids), ("place.json", place), ("league.json", league), ("team.json", team), ("college.json", college), ("external_id.json", ext), ("names.json", names), ("person_link.json", person_link), ("review.json", review)): wj(f, d)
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
print("colleges settled person by person:", dict(HOW))
