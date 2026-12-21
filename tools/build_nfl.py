#!/usr/bin/env python3
"""Build data/nfl.json for Trophy Case from nflverse rosters (+ Wikidata if present).

Inputs (relative to repo root):
  data-raw/sr/<year>.csv        nflverse season rosters 1920-current
  data-raw/players.csv          nflverse player table (colleges for 1970+)
  data-raw/wd_bio.json          optional, from tools/fetch_wikidata.py
  data-raw/wd_awards.json       optional
  index.html                    read only, to skip athletes already curated there
Output: data/nfl.json (compact; expanded by the page at load time)
"""
import csv, glob, json, os, re, sys, unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nfl_rosters import *      # the rosters, grouped into people: P, plus team names, champions and name helpers

# ---------------- Wikidata (optional) ----------------
bio = {}
wd_awards = defaultdict(list)
bio_path = os.path.join(RAW, "wd_bio.json")
if os.path.exists(bio_path):
    bio = {k.split("/")[-1]: dict(v, pfr=k.split("/")[-1]) for k, v in json.load(open(bio_path)).items()}
    for a in json.load(open(os.path.join(RAW, "wd_awards.json"))):
        a["pfr"] = a["pfr"].split("/")[-1]
        wd_awards[a["pfr"]].append(a)
    print(f"Wikidata: {len(bio)} players, {sum(len(v) for v in wd_awards.values())} award rows")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gzip
import wiki_awards
WIKI = {}
for wp in (os.path.join(RAW, "wiki_infobox.jsonl.gz"), os.path.join(RAW, "wiki_infobox.jsonl.gz.part")):
    if os.path.exists(wp):
        opener = gzip.open if wp.endswith(".gz") else open
        with opener(wp, "rt", encoding="utf-8") as fh:
            for line in fh:
                try: r = json.loads(line)
                except Exception: continue
                if r.get("pfr") and r.get("infobox"):
                    try:
                        WP_ = wiki_awards.parse(r["infobox"]); WP_["cat_hof"] = r.get("hof"); WIKI[r["pfr"]] = WP_
                    except Exception as e:
                        pass
        print(f"Wikipedia infoboxes parsed: {len(WIKI)} ({os.path.basename(wp)})")
        break
# ---------------- award lists (award-first) ----------------
import award_lists
AWARDS_BY_PFR = defaultdict(dict)   # pfr -> {award: set(years)}
_ap = os.path.join(RAW, "award_pages.jsonl.gz")
if os.path.exists(_ap):
    _t2p = {}
    with gzip.open(os.path.join(RAW, "wiki_infobox.jsonl.gz"), "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("pfr"):
                _t2p[award_lists.canon_title(r["title"])] = r["pfr"]; _t2p[award_lists.canon_title(r["page"])] = r["pfr"]
    _bio_raw = json.load(open(os.path.join(RAW, "wd_bio.json")))
    _n2p = defaultdict(list)
    for k_, b_ in _bio_raw.items():
        if b_.get("name"): _n2p[award_lists.norm(b_["name"])].append(k_.split("/")[-1])
    _car = {}
    for r in read_csv(os.path.join(RAW, "players.csv")):
        if r["pfr_id"] and r["rookie_season"] and r["last_season"]:
            _car[r["pfr_id"]] = (int(r["rookie_season"]), int(r["last_season"]))
    _pages = [json.loads(l) for l in gzip.open(_ap, "rt", encoding="utf-8")]
    AWARD_LISTS = award_lists.award_winners(_pages, award_lists.Resolver(_t2p, _n2p, _car))
    for aw_, d_ in AWARD_LISTS.items():
        for k_, ys_ in d_.items(): AWARDS_BY_PFR[k_][aw_] = set(ys_)
    print(f"Award lists: {len(AWARD_LISTS)} awards, {sum(len(d) for d in AWARD_LISTS.values())} winner entries")
else:
    AWARD_LISTS = {}

COUNTRY_FIX = {"Zaire": "Democratic Republic of the Congo", "Ayutthaya Kingdom": "Thailand", "Qajar Iran": "Iran",
               "Italian Libya": "Libya", "People's Republic of China": "China", "The Bahamas": "Bahamas"}

hof_path = os.path.join(RAW, "wd_hof.json")
WD_HOF = json.load(open(hof_path)) if os.path.exists(hof_path) else {}
if WD_HOF: print(f"Hall of Fame list: {len(WD_HOF)}")
by_namedob = {}
for b in bio.values():
    if b.get("name") and b.get("dob"):
        by_namedob.setdefault((norm(b["name"]), b["dob"][:10]), b)

STATE_ABBR = {"Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA","Colorado":"CO","Connecticut":"CT","Delaware":"DE",
 "Florida":"FL","Georgia":"GA","Hawaii":"HI","Idaho":"ID","Illinois":"IL","Indiana":"IN","Iowa":"IA","Kansas":"KS","Kentucky":"KY","Louisiana":"LA",
 "Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN","Mississippi":"MS","Missouri":"MO","Montana":"MT","Nebraska":"NE",
 "Nevada":"NV","New Hampshire":"NH","New Jersey":"NJ","New Mexico":"NM","New York":"NY","North Carolina":"NC","North Dakota":"ND","Ohio":"OH",
 "Oklahoma":"OK","Oregon":"OR","Pennsylvania":"PA","Rhode Island":"RI","South Carolina":"SC","South Dakota":"SD","Tennessee":"TN","Texas":"TX",
 "Utah":"UT","Vermont":"VT","Virginia":"VA","Washington":"WA","West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY"}

def place(b):
    """-> (born label, region, lat, lon) or None"""
    if not b or not b.get("pobL") or not b.get("coord"): return None
    m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", b["coord"])
    if not m: return None
    lon, lat = float(m.group(1)), float(m.group(2))
    town = re.sub(r",.*$", "", b["pobL"]).strip()
    st, ctry = b.get("stateL"), b.get("countryL")
    if st in STATE_ABBR:
        return f"{town}, {STATE_ABBR[st]}", st, round(lat, 3), round(lon, 3)
    if b["pobL"] in ("Washington, D.C.",) or town == "Washington, D.C." or (ctry == "United States" and "Washington" in town and "D.C" in b["pobL"]):
        return "Washington, DC", "District of Columbia", round(lat, 3), round(lon, 3)
    if ctry and ctry != "United States":
        ctry = COUNTRY_FIX.get(ctry, ctry)
        return f"{town}, {ctry}", ctry, round(lat, 3), round(lon, 3)
    if ctry == "United States" and st:
        return f"{town}, {st}", st, round(lat, 3), round(lon, 3)
    return None

# award label -> (display name, kind, shelf)
AWARD_MAP = [
    (r"^Pro Football Hall of Fame$", ("Pro Football Hall of Fame", "plaque", "Honors & Service")),
    (r"^College Football Hall of Fame$", ("College Football Hall of Fame", "plaque", "Honors & Service")),
    (r"^Canadian Football Hall of Fame$", ("Canadian Football Hall of Fame", "plaque", "Honors & Service")),
    (r"Sports Hall of Fame$|Athletic Hall of Fame$", None),  # keeps its own name, see below
    (r"^Super Bowl Most Valuable Player", ("Super Bowl MVP", "statue", "Individual")),
    (r"^National Football League Most Valuable Player|^AP NFL Most Valuable|^NFL Most Valuable", ("NFL MVP", "statue", "Individual")),
    (r"NFL Offensive Player of the Year", ("NFL Offensive Player of the Year", "statue", "Individual")),
    (r"NFL Defensive Player of the Year", ("NFL Defensive Player of the Year", "statue", "Individual")),
    (r"Offensive Rookie of the Year|^NFL Rookie of the Year", ("NFL Rookie of the Year", "statue", "Individual")),
    (r"Defensive Rookie of the Year", ("NFL Defensive Rookie of the Year", "statue", "Individual")),
    (r"Comeback Player of the Year", ("NFL Comeback Player of the Year", "statue", "Individual")),
    (r"^Walter Payton Man of the Year", ("Walter Payton Man of the Year", "plaque", "Honors & Service")),
    (r"^All-Pro$", ("First-team All-Pro", "statue", "Individual")),
    (r"^PFWA All-Rookie Team$", ("PFWA All-Rookie Team", "star", "Selections")),
    (r"^College Football All-America Team$", ("All-American", "statue", "Individual")),
    (r"^Purple Heart$|^Bronze Star Medal$|^Silver Star$|^Navy Cross$|^Distinguished Service Cross|^Medal of Honor$", "SELF_MEDAL"),
    (r"^Presidential Medal of Freedom$", ("Presidential Medal of Freedom", "medal", "Honors & Service")),
    (r"^(Heisman Trophy|Maxwell Award|Outland Trophy|Davey O'Brien Award|Doak Walker Award|Fred Biletnikoff Award|Chuck Bednarik Award|Jim Thorpe Award|Lombardi Award|Walter Camp Award|Butkus Award|Bert Bell Award|Bronko Nagurski Trophy|Johnny Unitas Golden Arm Award|Ray Guy Award|Lou Groza Award|Paul Hornung Award|Manning Award|Walter Payton Award|John Mackey Award|Dick Butkus Award|Chicago Tribune Silver Football|Jon Cornish Trophy|Lott IMPACT Trophy|Ted Hendricks Award|Rimington Trophy|Vince Lombardi Award)$", "SELF_STATUE"),
    (r"^Associated Press College Football Player of the Year$|^The Sporting News College Football Player of the Year$", "SELF_STATUE"),
]
def map_award(label):
    for pat, out in AWARD_MAP:
        if re.search(pat, label, re.I):
            if out is None: return (label, "plaque", "Honors & Service")
            if out == "SELF_MEDAL": return (label, "medal", "Honors & Service")
            if out == "SELF_STATUE": return (label, "statue", "Individual")
            return out
    return None

def compress_years(ys):
    ys = sorted(set(ys))
    if not ys: return ""
    out, s, p = [], ys[0], ys[0]
    for y in ys[1:]:
        if y != p + 1:
            out.append(f"{s}" if s == p else f"{s}–{p}"); s = y
        p = y
    out.append(f"{s}" if s == p else f"{s}–{p}")
    return ", ".join(out)

# ---------------- curated athletes (skip duplicates) ----------------
html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
i = html.index("const A = [") + len("const A = ")
CUR, _ = json.JSONDecoder().raw_decode(html[i:])
cur_by_name = defaultdict(list)
for a in CUR:
    if a["sport"] == "Football": cur_by_name[norm(a["name"])].append(a)

# match the curated rooms' college names so hubs merge
COLLEGE_ALIAS = {"West Virginia": "West Virginia University", "Marshall": "Marshall University", "Penn State": "Penn State University",
                 "Pittsburgh": "University of Pittsburgh", "USC": "University of Southern California", "Southern California": "University of Southern California",
                 "Kent State": "Kent State University", "Miami (FL)": "University of Miami", "Mississippi Valley State University": "Mississippi Valley State"}


POS_FULL = {"QB": "Quarterback", "RB": "Running back", "WR": "Wide receiver", "TE": "Tight end", "OL": "Offensive lineman",
            "DL": "Defensive lineman", "LB": "Linebacker", "DB": "Defensive back", "K": "Kicker", "P": "Punter", "LS": "Long snapper",
            "FB": "Fullback", "T": "Tackle", "G": "Guard", "C": "Center", "DE": "Defensive end", "DT": "Defensive tackle",
            "CB": "Cornerback", "S": "Safety", "SPEC": "Special teams player"}
ROMAN_OF = {}
for _y in range(1966, 2030):
    _n = _y - 1965; _r = ""
    for _v, _s in [(50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while _n >= _v: _r += _s; _n -= _v
    ROMAN_OF[_y] = _r

def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def expand_years(ystr):
    ys = []
    for part in re.split(r",\s*", ystr or ""):
        m = re.match(r"(\d{4})\s*[–-]\s*(\d{4})", part)
        if m: ys += list(range(int(m.group(1)), int(m.group(2)) + 1))
        elif re.fullmatch(r"\d{4}", part.strip()): ys.append(int(part))
    return sorted(set(ys))

def team_in(p, y):
    best = [t for t, ys in p["team_seasons"].items() if y in ys]
    return best[0] if best else (p["teams"][-1] if p["teams"] else "")

def franchise(t):
    special = {"Dallas Texans": "chiefs", "Houston Oilers": "titans", "Tennessee Oilers": "titans", "Washington Football Team": "wash",
               "Washington Commanders": "wash", "Washington Redskins": "wash", "Boston Redskins": "wash", "Boston Braves": "wash",
               "Decatur Staleys": "bears", "Chicago Staleys": "bears", "Pittsburgh Pirates": "steelers", "Portsmouth Spartans": "lions",
               "Boston Patriots": "patriots", "Los Angeles Chargers": "chargers", "Phoenix Cardinals": "cardinals"}
    return special.get(t, t.split()[-1].lower())

def the(team):
    return team if team.startswith("the ") else "the " + team

def make_story(p, name, awards, W, y0, y1, college):
    cands = []
    first = name.split()[0]
    aw = {w["n"]: w for w in awards}
    # draft
    d = W["draft"] if W and W.get("draft") else None
    if not d and p.get("draft") and p["draft"][0].isdigit():
        dd = p["draft"]; d = [int(dd[0]), int(dd[1]) if dd[1].isdigit() else None, int(dd[2]) if dd[2].isdigit() else None]
    if d and d[0]:
        team = team_name(p["draft"][3], d[0]) if p.get("draft") and p["draft"][3] else team_in(p, d[0] if d[0] in p["seasons"] else y0)
        pick = f" with the {ordinal(d[2])} overall pick" if d[2] else (f" in round {d[1]}" if d[1] else "")
        col = f" out of {college}" if college and college != "—" else ""
        cands.append((d[0], f"Drafted by {the(team)}", f"The {team} took {name}{pick} in the {d[0]} draft{col}.", 3))
    else:
        t0 = team_in(p, y0)
        cands.append((y0, f"Breaks in with {the(t0)}", f"{name} played his first pro season with {the(t0)} in {y0}.", 1))
    # titles
    for nm, label in (("Super Bowl Champion", "Wins Super Bowl"), ("NFL Championship", "Wins the NFL title"), ("AFL Championship", "Wins the AFL title"), ("AAFC Championship", "Wins the AAFC title")):
        if nm in aw:
            ys = expand_years(aw[nm]["y"])
            if ys:
                y = ys[0]; n = aw[nm].get("x", len(ys)) or 1
                head = f"{label} {ROMAN_OF[y]}" if nm == "Super Bowl Champion" and y in ROMAN_OF else label
                more = f" It was the first of {n}." if n > 1 else ""
                cands.append((y, head, f"{name} and {the(team_in(p, y))} won the championship for the {y} season.{more}", 8))
                break
    for nm, head, txt, pr in (("NFL MVP", "Named league MVP", "{name} was voted the NFL's Most Valuable Player for the {y} season.", 9),
                              ("AFL MVP", "Named AFL MVP", "{name} was voted the AFL's Most Valuable Player for the {y} season.", 9),
                              ("Super Bowl MVP", "Super Bowl MVP", "{name} was named Most Valuable Player of Super Bowl {r}.", 7),
                              ("NFL Defensive Player of the Year", "Defensive Player of the Year", "{name} was named the NFL's Defensive Player of the Year for {y}.", 6),
                              ("NFL Offensive Player of the Year", "Offensive Player of the Year", "{name} was named the NFL's Offensive Player of the Year for {y}.", 6),
                              ("NFL Offensive Rookie of the Year", "Rookie of the Year", "{name} was named the NFL's Offensive Rookie of the Year for {y}.", 5),
                              ("NFL Defensive Rookie of the Year", "Rookie of the Year", "{name} was named the NFL's Defensive Rookie of the Year for {y}.", 5),
                              ("First-team All-Pro", "First-team All-Pro", "{name} was named first-team All-Pro for the {y} season.", 4),
                              ("Pro Bowl", "First Pro Bowl", "{name} was picked for his first Pro Bowl after the {y} season.", 3)):
        if nm in aw:
            ys = expand_years(aw[nm]["y"])
            if ys:
                y = ys[0]; n = aw[nm].get("x", len(ys)) or 1
                t = txt.format(name=name, y=y, r=ROMAN_OF.get(y, ""))
                if n > 1: t += f" He would earn it {n} times in all." if nm not in ("Pro Bowl",) else f" He made {n} Pro Bowls in all."
                cands.append((y, head, t, pr))
    # first team change
    moved = [t for t in p["teams"][1:] if franchise(t) != franchise(p["teams"][0])]
    if moved:
        t1 = moved[0]; y = min(p["team_seasons"][t1])
        prevs = [t for t in p["teams"] if min(p["team_seasons"][t]) < y]; prev = prevs[-1] if prevs else p["teams"][0]
        k = len({yy for t in p["teams"] if franchise(t) == franchise(prev) for yy in p["team_seasons"][t] if yy < y})
        cands.append((y, f"Joins {the(t1)}", f"After {k} season{'s' if k != 1 else ''} with {the(prev)}, {name} moved on to {the(t1)} in {y}.", 2))
    if "Pro Football Hall of Fame" in aw:
        ys = expand_years(aw["Pro Football Hall of Fame"]["y"])
        cands.append((ys[0] if ys else "Canton", "Enshrined in Canton", f"{name} was inducted into the Pro Football Hall of Fame{(' in ' + str(ys[0])) if ys else ''}.", 10))
    top = sorted(cands, key=lambda c: -c[3])[:3]
    top.sort(key=lambda c: c[0] if isinstance(c[0], int) else 9999)
    return [[str(c[0]), c[1], c[2]] for c in top]

LINE_ORDER = ["Pro Football Hall of Fame", "Super Bowl Champion", "NFL MVP", "AFL MVP", "Super Bowl MVP", "NFL Championship",
              "AFL Championship", "NFL Defensive Player of the Year", "NFL Offensive Player of the Year", "First-team All-Pro", "Pro Bowl"]
def make_line(pos, teams, era, awards):
    who = POS_FULL.get(pos, pos or "Player")
    tl = " and ".join(teams) if len(teams) <= 2 else f"{teams[0]}, {teams[1]} and {len(teams) - 2} other team{'s' if len(teams) > 3 else ''}"
    aw = {w["n"]: w for w in awards}
    hl = []
    for n in LINE_ORDER:
        if n in aw:
            x = aw[n].get("x", 1)
            label = {"Pro Football Hall of Fame": "Hall of Famer", "Super Bowl Champion": "Super Bowl champion"}.get(n, n)
            hl.append(f"{x}× {label}" if x > 1 else label)
        if len(hl) == 3: break
    return f"{who} for the {tl}, {era}." + (" " + ", ".join(hl) + "." if hl else "")

# ---------------- assemble ----------------
out = []
TITLE_SHIFT = Counter()   # pro titles moved from the game's year to the season's
LIST_ONLY = ("Walter Payton Man of the Year",)   # awards whose list page is complete and names only the winners
LIST_STATS = defaultdict(lambda: [0, 0])  # award -> [players given it from the list, of those whose own page also lists it]
ids = set()
skipped_curated = []
stats = Counter()
import person_register
REG = person_register.Register()          # data/model/person.json: a person already published keeps his room id
CUR_IDS = {a["id"] for a in CUR}
for k, p in P.items():
    name = p.get("display") or p["names"].most_common(1)[0][0]
    seasons = sorted(p["seasons"])
    y0, y1 = seasons[0], seasons[-1]
    # curated duplicate?
    dup = None
    for a in cur_by_name.get(norm(name), []):
        m = re.findall(r"\d{4}", a["era"])
        nick = lambda t: t.split()[-1].lower()
        cur_nicks = {nick(t) for t in a["teams"] if "(" not in t}
        if m and int(m[0]) - 3 <= y1 and (a["era"].endswith("present") or int(m[-1]) + 3 >= y0) and (cur_nicks & {nick(t) for t in p["teams"]} or not a["teams"]):
            dup = a
    if dup:
        skipped_curated.append((name, dup["id"])); continue
    b = bio.get(p["pfr"]) if p["pfr"] else None
    if not b and p["dob"]: b = by_namedob.get((norm(name), p["dob"]))
    pl = place(b)
    awards = []
    # championships from rosters
    sb = [y for y in seasons if y in SB and (canon(SB[y]), y) in p["codes"]]
    nfl = [y for y in seasons if y in NFL_CH and (canon(NFL_CH[y]), y) in p["codes"]]
    afl = [y for y in seasons if y in AFL_CH and (AFL_CH[y], y) in p["codes"]]
    aafc = [y for y in seasons if y in AAFC_CH and (AAFC_CH[y], y) in p["codes"]]
    for nm, k2, ys in (("Super Bowl Champion", "ring", sb), ("NFL Championship", "cup", nfl), ("AFL Championship", "cup", afl), ("AAFC Championship", "cup", aafc)):
        if ys:
            w = {"n": nm, "k": k2, "c": "Championships", "y": compress_years(ys)}
            if len(ys) > 1: w["x"] = len(ys)
            awards.append(w)
    hof = False
    W = WIKI.get(b["pfr"]) if b else None
    if not W and p["pfr"]: W = WIKI.get(p["pfr"])
    if W and W["trophies"]:
        roster = {w["n"]: w for w in awards}
        awards = []
        for t in W["trophies"]:
            ys = [y for y in t["ys"] if 1900 < y <= CUR_SEASON + 1]
            nm = t["n"]
            if nm in wiki_awards.NFL_NAMED and ys and max(ys) < y0 - 1:
                # an "NFL" award won before the first NFL season is a college one with the same name: Michael Penix Jr.'s
                # "AP Comeback Player of the Year (2022)" is college football's, won at Washington
                nm = t.get("raw") or nm
                if nm in wiki_awards.NFL_NAMED: nm = "College " + nm[4:] if nm.startswith("NFL ") else "College " + nm
            if nm in roster and ys:
                # a pro title is dated by its season: a year the player's team didn't win, the year after a season it did, is
                # the year the game was played (Super Bowl XLIII, 2008 season, played in 2009)
                won = set(expand_years(roster[nm]["y"]))
                fixed = sorted({y - 1 if y not in won and y - 1 in won and y - 1 not in ys else y for y in ys})
                if fixed != sorted(set(ys)): TITLE_SHIFT[nm] += 1; ys = fixed
            w = {"n": nm, "k": t["k"], "c": t["c"], "y": compress_years(ys)}
            if t["x"] > 1: w["x"] = t["x"]
            if t["n"] in roster and not ys:  # wiki line without years: borrow roster years
                w["y"] = roster[t["n"]]["y"]; w["x"] = max(w.get("x", 1), roster[t["n"]].get("x", 1))
                if w["x"] == 1: w.pop("x")
            awards.append(w)
            if t["n"] == "Pro Football Hall of Fame": hof = True
        have = {w["n"] for w in awards}
        for n_, w in roster.items():  # titles the infobox forgot
            if n_ not in have: awards.append(w)
    # merge the award lists: union of years with what the player's own page says
    lst = AWARDS_BY_PFR.get(p["pfr"]) if p["pfr"] else None
    if not lst and b: lst = AWARDS_BY_PFR.get(b["pfr"])
    if lst:
        byn = {w["n"]: w for w in awards}
        if ("NFL Offensive Rookie of the Year" in lst or "NFL Defensive Rookie of the Year" in lst) and "Rookie of the Year" in byn:
            awards = [w for w in awards if w["n"] != "Rookie of the Year"]; byn.pop("Rookie of the Year")
        for an, ys in lst.items():
            ys = {y for y in ys if 1880 < y <= CUR_SEASON + 1}
            if an in byn and W and any(t["n"] == an and (t["ys"] or t["x"] > 1) for t in W["trophies"]):
                pass  # the player's own page already gives this award with its years/count; trust it over list mentions
            elif an in byn:
                w = byn[an]; old_ys = set(expand_years(w["y"]))
                allys = sorted(old_ys | ys)
                w["y"] = compress_years(allys)
                xx = max(w.get("x", 1), len(allys))
                if xx > 1: w["x"] = xx
            else:
                k2, c2 = award_lists.kind_of(an)
                w = {"n": an, "k": k2, "c": c2, "y": compress_years(sorted(ys))}
                if len(ys) > 1: w["x"] = len(ys)
                awards.append(w); byn[an] = w
            if an == "Pro Football Hall of Fame": hof = True
            LIST_STATS[an][0] += 1
            if p["pfr"] in WIKI and any(t["n"] == an for t in WIKI[p["pfr"]]["trophies"]): LIST_STATS[an][1] += 1
    if W and W.get("cat_hof") and not hof:
        awards.append({"n": "Pro Football Hall of Fame", "k": "plaque", "c": "Honors & Service", "y": ""}); hof = True
    if b and not (W and W["trophies"]):
        got = defaultdict(list)
        for a in wd_awards.get(b["pfr"], []):
            m = map_award(a["award"])
            if m:
                t = int(a["t"]) if a["t"].isdigit() else None
                # Wikidata dates are sometimes wrong: drop pro-award years outside the career, college-award years after it began
                if t and m[1] == "statue" and m[0].startswith(("NFL", "Super Bowl", "First-team All-Pro")) and not (y0 <= t <= y1 + 1): t = "bad"
                elif t and m[2] == "Individual" and not m[0].startswith(("NFL", "Super Bowl", "First-team")) and t > y0: t = "bad"
                got[m].append(t)
        for (nm, k2, c), ys in got.items():
            yy = sorted({y for y in ys if isinstance(y, int)})
            if not yy and all(y == "bad" for y in ys): yy = []
            same = next((w for w in awards if w["n"] == nm), None)
            if same:      # already there from the award lists: add Wikidata's years to it, don't list the award twice (Rich Glover's Lombardi)
                allys = sorted(set(expand_years(same["y"])) | set(yy))
                if allys: same["y"] = compress_years(allys)
                if len(allys) > 1: same["x"] = max(same.get("x", 1), len(allys))
                continue
            w = {"n": nm, "k": k2, "c": c, "y": compress_years(yy) if yy else ""}
            n = max(len(yy), 1)
            if n > 1: w["x"] = n
            awards.append(w)
            if nm == "Pro Football Hall of Fame": hof = True
    # Awards whose list page names every winner: a year the list doesn't give this player is not his. Infoboxes list team
    # nominees for the Walter Payton Man of the Year (Phil Simms 1993, Bryan Scott 2012).
    for an in LIST_ONLY:
        w = next((w for w in awards if w["n"] == an), None)
        if w is None or an not in AWARD_LISTS: continue
        ok = set(AWARDS_BY_PFR.get(p["pfr"], {}).get(an, set())) | (set(AWARDS_BY_PFR.get(b["pfr"], {}).get(an, set())) if b else set())
        ys = [y for y in expand_years(w["y"]) if y in ok]
        if not ys: awards.remove(w); continue
        w["y"] = compress_years(ys); w.pop("x", None)
        if len(ys) > 1: w["x"] = len(ys)
    if not hof and p["pfr"] and p["pfr"] in WD_HOF:
        t = WD_HOF[p["pfr"]].get("t", "")
        awards.append({"n": "Pro Football Hall of Fame", "k": "plaque", "c": "Honors & Service", "y": t})
        hof = True
    grp = "active" if p["status_cur"] else ("hof" if hof else "past")
    stats[grp] += 1
    if pl: stats["with_birthplace"] += 1
    col = p["college"] or ("; ".join(W.get("colleges") or [W.get("college", "")]) if W else "") or ""
    col = "; ".join(COLLEGE_ALIAS.get(c.strip(), c.strip()) for c in col.split(";")) if col else ""
    pos = p["pos"].most_common(1)[0][0] if p["pos"] else ""
    pid = person_register.assign(REG, "nfl", {"gsis": p["gsis"], "pfr": p["pfr"], "nflverse_key": None if k.startswith("g:") else k},
                                 name, slug(name) or "player", y0, ids | CUR_IDS)
    ids.add(pid)
    wv = []
    if pl and pl[1] == "West Virginia": wv.append("born")
    if re.search(r"West Virginia Univ", col): wv.append("wvu")
    if re.search(r"^Marshall", col): wv.append("marshall")
    one = p["college"] or ((W.get("colleges") or [""])[0] if W else "")       # the story names one school, not the full list
    one = "; ".join(COLLEGE_ALIAS.get(c.strip(), c.strip()) for c in one.split(";")) if one else ""
    stories_ = make_story(p, name, awards, W, y0, y1, one)
    stats_ = (W["stats"][:6] if W else [])
    era_ = f"{y0}–present" if grp == "active" else (f"{y0}" if y0 == y1 else f"{y0}–{y1}")
    line_ = make_line(pos, p["teams"], era_.replace("–present", " to now"), awards)
    rec = {
        "stories": stories_, "stats": stats_, "line": line_,
        "id": pid, "name": name, "pos": pos, "grp": grp,
        "born": pl[0] if pl else "", "region": pl[1] if pl else "", "lat": pl[2] if pl else None, "lon": pl[3] if pl else None,
        "college": col or "—", "teams": p["teams"], "era": f"{y0}–present" if grp == "active" else (f"{y0}" if y0 == y1 else f"{y0}–{y1}"),
        "jersey": int(p["jersey"]) if p["jersey"].isdigit() else None, "awards": awards, "wv": wv,
        "src": b.get("wp") if b and b.get("wp") else (f"https://www.pro-football-reference.com/players/{p['pfr'][0]}/{p['pfr']}.htm" if p["pfr"] else ""),
    }
    out.append(rec)

# ---------------- compact encode ----------------
def table(vals):
    order = [v for v, _ in Counter(vals).most_common()]
    return order, {v: i for i, v in enumerate(order)}
T_team, T_team_i = table(t for r in out for t in r["teams"])
T_col, T_col_i = table(r["college"] for r in out)
T_born, T_born_i = table(r["born"] for r in out)
T_reg, T_reg_i = table(r["region"] for r in out)
T_aw, T_aw_i = table((w["n"], w["k"], w["c"]) for r in out for w in r["awards"])
GRP = {"active": 0, "hof": 1, "past": 2}
rows_out = []
for r in sorted(out, key=lambda r: (GRP[r["grp"]], r["name"])):
    rows_out.append([r["id"], r["name"], r["pos"], GRP[r["grp"]], T_born_i[r["born"]], T_reg_i[r["region"]], r["lat"], r["lon"],
                     T_col_i[r["college"]], [T_team_i[t] for t in r["teams"]], r["era"], r["jersey"],
                     [[T_aw_i[(w["n"], w["k"], w["c"])], w["y"], w.get("x", 0)] for w in r["awards"]], r["wv"], r["src"]])
doc = {"v": 2, "built": CUR_SEASON, "teams": T_team, "colleges": T_col, "born": T_born, "regions": T_reg,
       "awards": [list(a) for a in T_aw], "rows": rows_out}
os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
# room details (stories + career stats) in 256 shards, fetched when a room opens
def shard(s_):
    h = 7
    for ch in s_:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 256
rooms_dir = os.path.join(ROOT, "data", "rooms")
os.makedirs(rooms_dir, exist_ok=True)
for f_ in glob.glob(os.path.join(rooms_dir, "*.json")): os.remove(f_)
shards = defaultdict(dict)
for r in out:
    shards[shard(r["id"])][r["id"]] = [r["stories"], r["stats"]]
for k_, v_ in shards.items():
    json.dump(v_, open(os.path.join(rooms_dir, f"{k_}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"Room details: {len(shards)} shards, {sum(os.path.getsize(f) for f in glob.glob(os.path.join(rooms_dir, '*.json')))/1e6:.1f} MB total")
outp = os.path.join(ROOT, "data", "nfl.json")
json.dump(doc, open(outp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"Wrote {outp}: {len(rows_out)} players, {os.path.getsize(outp)/1e6:.1f} MB")
print("Groups:", dict(stats))
print("\nAward check (list winners matched to players | how many of them their own Wikipedia page also lists):")
print("Pro titles moved to the season year:", dict(TITLE_SHIFT))
for an, (n_, agree) in sorted(LIST_STATS.items(), key=lambda kv: -kv[1][0]):
    print(f"  {an:42s} {n_:5d} | {agree:5d} ({100*agree/max(n_,1):.0f}%)")
with_aw = sum(1 for r in out if r["awards"]); print(f"\nPlayers with at least one trophy: {with_aw} of {len(out)} ({100*with_aw/len(out):.0f}%)")
print(f"Skipped {len(skipped_curated)} already curated:", skipped_curated[:40])

REG.save()
print(f"person register: {REG.reused} room ids reused, {len(REG.added)} new {REG.added[:20]}, {len(REG.renamed)} new names {REG.renamed[:10]}")
_gone = sorted(r for r, e in REG.people.items() if e["wing"] == "nfl" and r not in ids)
print(f"registered NFL rooms this build didn't make: {len(_gone)} {_gone[:30]}")

# Site policy: no Russia-born athletes, no Russian awards (see tools/exclude_russia.py).
import subprocess as _sp, sys as _sys
_sp.run([_sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fix_pins.py")], check=True)   # known wrong map pins
_sp.run([_sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fix_rooms.py")], check=True)  # wrong links, merged rooms, garbled names (data/room_fixes.json)
_sp.run([_sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "exclude_russia.py")], check=True)
