#!/usr/bin/env python3
"""Check award rows across the wings. Run from the repo root: python3 tools/check_awards.py [--list]

Fails (exit 1) on:
  1. A single-winner award with more winners in one year than it has (ALLOW lists the real splits and ties).
  2. The same person holding the same award for the same year twice.
  3. A pro award dated before the player's first pro season (the first year of the room's era). College, youth and school
     awards are not pro awards (tools/award_level.py), nor are other leagues' awards.
Team championships (a ring or cup) dated one season before the era starts are reported but don't fail: players on the
practice squad or injured reserve that season get the ring, and the era counts roster seasons only.
Coach and executive titles on player rooms (dated after the playing career) are reported, not failed, until rooms have
coach roles (FIX_AWARDS.md).

Rooms are read the way the page shows them: the wing rows, the featured athletes in index.html over them, then the
"set" / "add" fixes in data/curated.json.
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from award_level import level

WINGS = {"nfl": "Football", "hoops": "Basketball", "mlb": "Baseball", "nhl": "Hockey"}
SPORT_WING = {v: k for k, v in WINGS.items()}

# award -> winners a year (1 when not given). Only awards that have a fixed number of winners each season.
SINGLE = {
    "nfl": {"NFL MVP": 1, "NFL Offensive Player of the Year": 1, "NFL Defensive Player of the Year": 1, "NFL Offensive Rookie of the Year": 1,
            "NFL Defensive Rookie of the Year": 1, "NFL Comeback Player of the Year": 1, "Super Bowl MVP": 1, "AFL MVP": 1,
            "Walter Payton Man of the Year": 1, "Bert Bell Award": 1, "Heisman Trophy": 1, "Outland Trophy": 1, "Maxwell Award": 1,
            "Lombardi Award": 1, "Butkus Award": 1, "Walter Camp Award": 1, "Jim Thorpe Award": 1, "Rimington Trophy": 1,
            "Davey O'Brien Award": 1, "Johnny Unitas Golden Arm Award": 1, "Bronko Nagurski Trophy": 1, "Doak Walker Award": 1,
            "Chuck Bednarik Award": 1, "Fred Biletnikoff Award": 1, "John Mackey Award": 1, "Lou Groza Award": 1, "Ray Guy Award": 1,
            "Ted Hendricks Award": 1, "Manning Award": 1, "Lott IMPACT Trophy": 1, "Walter Payton Award": 1, "Paul Hornung Award": 1,
            "Wuerffel Trophy": 1, "Buck Buchanan Award": 1},
    "hoops": {"NBA MVP": 1, "NBA Finals MVP": 1, "NBA Rookie of the Year": 1, "NBA Defensive Player of the Year": 1, "NBA Sixth Man of the Year": 1,
              "WNBA MVP": 1, "WNBA Finals MVP": 1, "WNBA Rookie of the Year": 1, "WNBA Defensive Player of the Year": 1,
              "John R. Wooden Award": 2, "Naismith College Player of the Year": 2},   # men's and women's
    "mlb": {"MVP": 2, "Cy Young Award": 2, "Rookie of the Year": 2, "World Series MVP": 1, "ALCS MVP": 1, "NLCS MVP": 1, "Hank Aaron Award": 2,
            "Roberto Clemente Award": 1, "Babe Ruth Award": 1},                       # MVP, Cy Young, ROY: one per league
    "nhl": {"Hart Trophy (NHL MVP)": 1, "Calder Trophy (Rookie of the Year)": 1, "Lady Byng Trophy": 1, "Norris Trophy": 1, "Conn Smythe Trophy": 1,
            "Art Ross Trophy": 1, "Selke Trophy": 1, "Ted Lindsay Award": 1, "Masterton Trophy": 1, "King Clancy Trophy": 1, "Vezina Trophy": 1,
            "Rocket Richard Trophy": 1, "Hobey Baker Award": 1},
}
# (wing, award, year): winners, with the reason. Each one checked against the award's own list of winners.
ALLOW = {
    ("nhl", "Vezina Trophy", 1981): (3, "Montreal's three goalies shared it (Sevigny, Herron, Larocque); before 1982 it went to the team's goalies"),
    ("nfl", "NFL MVP", 2003): (2, "AP co-MVPs Peyton Manning and Steve McNair"),
    ("nfl", "NFL MVP", 1997): (2, "AP co-MVPs Brett Favre and Barry Sanders"),
    ("nfl", "NFL MVP", 1955): (2, "UP and NEA chose different players (Otto Graham, Harlon Hill); before AP's award there was no single MVP"),
    ("mlb", "Cy Young Award", 1969): (3, "1969 AL tie: Denny McLain and Mike Cuellar, plus Tom Seaver in the NL"),
    ("mlb", "MVP", 1979): (3, "1979 NL co-MVPs Keith Hernandez and Willie Stargell, plus Don Baylor in the AL"),
    ("nhl", "Rocket Richard Trophy", 2004): (3, "three-way tie: Iginla, Kovalchuk, Nash"),
    ("nhl", "Rocket Richard Trophy", 2010): (2, "tie: Crosby, Stamkos"),
    ("nfl", "NFL MVP", 1948): (2, "AAFC co-MVPs Frankie Albert and Otto Graham (the AAFC MVP is filed as NFL MVP)"),
    ("nfl", "Super Bowl MVP", 1977): (2, "Super Bowl XII co-MVPs Harvey Martin and Randy White"),
    ("nfl", "NFL Defensive Rookie of the Year", 1980): (2, "AP co-winners Buddy Curry and Al Richardson"),
    ("nfl", "Walter Payton Man of the Year", 2000): (2, "co-winners Derrick Brooks and Jim Flanigan"),
    ("nfl", "Walter Payton Man of the Year", 2006): (2, "co-winners Drew Brees and LaDainian Tomlinson"),
    ("nfl", "Walter Payton Man of the Year", 2016): (2, "co-winners Larry Fitzgerald and Eli Manning"),
    ("hoops", "NBA Rookie of the Year", 1971): (2, "co-winners Dave Cowens and Geoff Petrie"),
    ("hoops", "NBA Rookie of the Year", 1995): (2, "co-winners Grant Hill and Jason Kidd"),
    ("hoops", "NBA Rookie of the Year", 2000): (2, "co-winners Elton Brand and Steve Francis"),
    ("mlb", "Rookie of the Year", 1976): (3, "NL co-winners Butch Metzger and Pat Zachry, plus Mark Fidrych in the AL"),
    ("mlb", "Rookie of the Year", 1979): (3, "AL co-winners John Castino and Alfredo Griffin, plus Rick Sutcliffe in the NL"),
    ("mlb", "World Series MVP", 1981): (3, "tri-MVPs Ron Cey, Pedro Guerrero and Steve Yeager"),
    ("mlb", "World Series MVP", 2001): (2, "co-MVPs Randy Johnson and Curt Schilling"),
    ("mlb", "NLCS MVP", 1990): (2, "co-MVPs Randy Myers and Rob Dibble"),
    ("mlb", "NLCS MVP", 2016): (2, "co-MVPs Javier Baez and Jon Lester"),
    ("mlb", "NLCS MVP", 2017): (2, "co-MVPs Chris Taylor and Justin Turner"),
}
# The Butkus Award has had college, pro and high-school winners each year since 2008, all under the one name.
YEAR_CAP = {("nfl", "Butkus Award"): lambda y: 3 if y >= 2008 else 1}
YEAR = re.compile(r"(?<!\d)(1[89]\d\d|20\d\d)(?:\s*[–-]\s*(1[89]\d\d|20\d\d))?(?!\d)")


def years(s):
    out = []
    for a, b in YEAR.findall(str(s or "")):
        out += list(range(int(a), int(b) + 1)) if b else [int(a)]
    return out


def rooms():
    """-> {wing: {room id: {"name", "start", "end", "awards": [(name, kind, years)]}}}"""
    out = {w: {} for w in WINGS}
    for w in WINGS:
        d = json.load(open(f"data/{w}.json", encoding="utf-8")); A = d["awards"]
        for r in d["rows"]:
            ys = years(r[10]); present = "present" in str(r[10])
            out[w][r[0]] = {"name": r[1], "start": ys[0] if ys else None, "end": None if present or not ys else ys[-1],
                            "awards": [(A[a[0]][0], A[a[0]][1], str(a[1] or "")) for a in r[12]]}
    for line in open("index.html", encoding="utf-8"):
        if line.startswith("const A = "):
            for a in json.loads(line[len("const A = "):].rstrip().rstrip(";")):
                w = SPORT_WING.get(a.get("sport"))
                if not w: continue
                cur = out[w].get(a["id"], {"name": a["name"], "start": None, "end": None})
                ys = years(a.get("era", "")) if a.get("era") else []
                out[w][a["id"]] = dict(cur, awards=[(x["n"], x.get("k", ""), str(x.get("y", ""))) for x in a.get("awards", [])],
                                       start=cur["start"] or (ys[0] if ys else None))
            break
    cur = json.load(open("data/curated.json", encoding="utf-8")) if os.path.exists("data/curated.json") else {}
    for i, c in cur.items():
        for w in WINGS:
            if i not in out[w] or not isinstance(c, dict): continue
            aw = out[w][i]["awards"]
            for s in c.get("set", []) if isinstance(c.get("set"), list) else []:
                aw[:] = [(n, k, str(s.get("y", y)) if n == s.get("n") else y) for n, k, y in aw]
            for s in c.get("add", []) if isinstance(c.get("add"), list) else []:
                if s.get("n") and not any(n == s["n"] for n, _, _ in aw): aw.append((s["n"], s.get("k", ""), str(s.get("y", ""))))
    return out


def check(R):
    fail = collections.defaultdict(list); warn = collections.defaultdict(list)
    for w, rs in R.items():
        winners = collections.defaultdict(set)
        for rid, r in rs.items():
            seen = collections.Counter()
            for n, k, y in r["awards"]:
                for yy in set(years(y)): seen[(n, yy)] += 1
                for yy in years(y):
                    if n in SINGLE[w]: winners[(n, yy)].add(rid)
            for (n, yy), c in seen.items():
                if c > 1: fail["same person, award and year twice"].append(f"{w} {rid}: {n} {yy} ×{c}")
            st, en = r["start"], r["end"]
            if not st: continue
            for n, k, y in r["awards"]:
                if level(n, w) != "pro": continue
                for yy in sorted(set(years(y))):
                    # the AFL of 1960-69 is the pro one; the 1926, 1936 and 1940 AFLs and the Arena league share the initials
                    if w == "nfl" and re.search(r"\bAFL\b|American Football League", n) and not 1960 <= yy <= 1969: continue
                    if w == "nfl" and re.search(r"\b(?:AFC|NFC)\b", n) and yy < 1970: continue
                    if yy < st:
                        if k in ("ring", "cup") and yy == st - 1: warn["team title one season before the era (practice squad / IR)"].append(f"{w} {rid}: {n} {yy} (era from {st})")
                        else: fail["pro award before the first pro season"].append(f"{w} {rid}: {n} {yy} (era from {st})")
                    elif en and yy > en + 1 and k in ("ring", "cup"):
                        warn["coach or executive title on a player room (after the playing career)"].append(f"{w} {rid}: {n} {yy} (career ended {en})")
        for (n, yy), ids in sorted(winners.items()):
            cap = YEAR_CAP[(w, n)](yy) if (w, n) in YEAR_CAP else SINGLE[w][n]
            allowed = ALLOW.get((w, n, yy), (cap, ""))[0]
            if len(ids) > max(cap, allowed):
                fail["single-winner award with too many winners in a year"].append(f"{w} {n} {yy}: {len(ids)} winners ({', '.join(sorted(ids))})")
    return fail, warn


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    fail, warn = check(rooms())
    show = "--list" in sys.argv
    for title, rows in list(fail.items()) + list(warn.items()):
        tag = "FAIL" if title in fail else "note"
        print(f"{tag}: {title}: {len(rows)}")
        for x in rows if show or tag == "FAIL" else rows[:5]: print("   ", x)
    if fail:
        print(f"check_awards: {sum(map(len, fail.values()))} problems"); sys.exit(1)
    print("check_awards: ok")


if __name__ == "__main__":
    main()
