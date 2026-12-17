#!/usr/bin/env python3
"""Load men's Division I basketball from CollegeBasketballData.com (CBBD) into data/model/cbb/.

  python3 tools/load_cbb.py                 this season; also any of the last three seasons not loaded yet
  python3 tools/load_cbb.py --all           this season and the last three, all fetched again
  python3 tools/load_cbb.py --season 2025   one season (a season is named by the year it ends)
  python3 tools/load_cbb.py --odds-names F  also match The Odds API's team names; F is a JSON list of names

The API key is read from ~/.cbbd_key (one line). It is never printed, logged or written anywhere.
Safe to run every night: the same answers give the same files, and nothing is written unless every season loads cleanly.
A season costs about 8 calls (1 for teams, 6 for games, 1 for the AP poll) of roughly 1,000 a month.

Writes, in data/model/cbb/:
  team.json         one row per Division I program, plus "cbb-non-d-i", which stands for every other opponent
  season.json       league, year, first and last game
  game-<year>.json  {source, checked, cols, rows}; one row per game, oldest first
  team_season.json  conference, record (added up from the games), final AP ranking, NCAA tournament and seed
  ranking.json      {source, checked, cols, rows}; the AP poll by week
  external_id.json  our team id -> CBBD id, the id CBBD gives as its own source, The Odds API name
  review.json       what could not be settled
Team ids are added to data/model/ids.json. No odds, lines or predictions belong in this repo.
"""
import argparse, collections, datetime, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from model_ids import Register, slug

MODEL = os.path.join(ROOT, "data", "model")
KEY_FILE = os.path.expanduser("~/.cbbd_key")
API, SITE = "https://api.collegebasketballdata.com", "https://collegebasketballdata.com/"
LEAGUE, NON = "ncaa-division-i-mens-basketball", "cbb-non-d-i"
CAP = 3000                                           # the most games one call returns
ET = ZoneInfo("America/New_York")
GAME_COLS = ["id", "season", "date", "tip", "home", "away", "home_score", "away_score", "neutral_site", "conference_game", "type", "round", "tournament", "note", "status", "non_d_i_name"]
RANK_COLS = ["league", "season", "type", "week", "date", "team", "rank", "poll", "points", "first_place_votes"]
STATES = dict(x.split(":") for x in ("AL:alabama AK:alaska AZ:arizona AR:arkansas CA:california CO:colorado CT:connecticut DE:delaware DC:district-of-columbia FL:florida GA:georgia HI:hawaii ID:idaho IL:illinois IN:indiana IA:iowa KS:kansas "
    "KY:kentucky LA:louisiana ME:maine MD:maryland MA:massachusetts MI:michigan MN:minnesota MS:mississippi MO:missouri MT:montana NE:nebraska NV:nevada NH:new-hampshire NJ:new-jersey NM:new-mexico NY:new-york NC:north-carolina "
    "ND:north-dakota OH:ohio OK:oklahoma OR:oregon PA:pennsylvania RI:rhode-island SC:south-carolina SD:south-dakota TN:tennessee TX:texas UT:utah VT:vermont VA:virginia WA:washington WV:west-virginia WI:wisconsin WY:wyoming").split())

class Stop(Exception):
    """Something is wrong that a person has to fix. Shown as one plain line; nothing has been written."""

# ---------------------------------------------------------------- the API
def read_key(path=None):
    path = path or KEY_FILE
    try: key = open(path, encoding="utf-8").read().strip()
    except FileNotFoundError: raise Stop(f"No CBBD key found. Get a free one at {SITE} and save it, alone on one line, in {path}")
    except (OSError, UnicodeDecodeError): raise Stop(f"Could not read {path}. It should be a plain text file holding only the key.")
    if key.lower().startswith("bearer "): key = key[7:].strip()
    if not key: raise Stop(f"{path} is empty. Paste the CBBD key into it, alone on one line.")
    if not re.fullmatch(r"[\x21-\x7e]+", key): raise Stop(f"{path} should hold only the key: one line, no spaces.")
    if os.stat(path).st_mode & 0o077: print(f"note: other accounts on this computer can read {path}; `chmod 600 {path}` fixes that")
    return key

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None      # never carry the key to another address

class Api:
    def __init__(self, key, pause=.3):
        self._key, self.calls, self.pause = key, 0, pause
        self.open = urllib.request.build_opener(NoRedirect).open
    def get(self, path, **q):
        url = API + path + ("?" + urllib.parse.urlencode(q) if q else "")
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + self._key, "Accept": "application/json", "User-Agent": "StaticSiteDataBuilder/1.0"})
        for n in range(4):
            if path != "/info": self.calls += 1
            try:
                with self.open(req, timeout=60) as r: body = r.read()
                time.sleep(self.pause)
                try: return json.loads(body)
                except ValueError: raise Stop(f"CBBD sent something other than JSON for {path}.") from None
            except urllib.error.HTTPError as e:
                if e.code in (401, 403): raise Stop(f"CBBD refused the key (HTTP {e.code}). Check the key in {KEY_FILE}.") from None
                if e.code < 500 and e.code != 429: raise Stop(f"CBBD answered HTTP {e.code} for {path}.") from None
                why = f"HTTP {e.code}"
            except (urllib.error.URLError, OSError): why = "no connection"
            if n < 3: time.sleep(self.pause * 10 * 3 ** n)
        raise Stop(f"CBBD did not answer {path} after 4 tries ({why})." + (" The monthly allowance may be used up." if why == "HTTP 429" else ""))

def iso(d): return d.strftime("%Y-%m-%dT%H:%M:%SZ")
def when(s): 
    d = datetime.datetime.fromisoformat(re.sub(r"\.\d+", "", s).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
def fetch_games(api, season):
    """Every game of a season, a month at a time. A window that comes back full is cut in half and asked again."""
    got = {}; sec = datetime.timedelta(seconds=1)
    def window(a, b):
        rows = api.get("/games", season=season, startDateRange=iso(a), endDateRange=iso(b))
        if len(rows) >= CAP:
            if b - a < datetime.timedelta(hours=2): raise Stop(f"More than {CAP} games in two hours from {iso(a)}; something is wrong with the answer.")
            mid = (a + (b - a) / 2).replace(microsecond=0); window(a, mid); window(mid + sec, b)
        else: got.update((g["id"], g) for g in rows if g["season"] == season)
    starts = [datetime.datetime(season - 1, 10, 1)] + [datetime.datetime(*x, 1) for x in ((season - 1, 12), (season, 1), (season, 2), (season, 3), (season, 4), (season, 5))]
    for a, b in zip(starts, starts[1:]): window(a, b - sec)
    return sorted(got.values(), key=lambda g: (g["startDate"], g["id"]))

# ---------------------------------------------------------------- reading the answers
ROUNDS = [(r"first four", "First Four"), (r"(1st|first) round", "First round"), (r"(2nd|second) round", "Second round"), (r"(3rd|third) round", "Third round"), (r"sweet (16|sixteen)|regional semifinals?", "Sweet 16"),
          (r"elite (8|eight)|regional finals?", "Elite Eight"), (r"quarter-?finals?", "Quarterfinal"), (r"semi-?finals?", "Semifinal"), (r"final four|national semifinals?", "Final Four"),
          (r"(3rd|third)[ -]place( game)?", "Third place"), (r"(national |tournament )?championship( game)?|finals?|title game", "Final")]
def round_of(note):
    """The round, when the note's last part is one ('... - South Region - 1st Round'). Other wording is left alone and stays in the note."""
    last = re.split(r"\s+[-–|]\s+|\s*[:|]\s*", (note or "").strip())[-1].strip().lower()
    return next((name for pat, name in ROUNDS if re.fullmatch(pat, last)), None)

def division_one(teams, games):
    """Who is Division I this season: every school CBBD lists in a conference, plus independents.
    An independent has no conference, so it is told apart by its schedule: 15 or more games against Division I schools."""
    d1 = {t["id"] for t in teams if t.get("conferenceId") is not None}; n = collections.Counter()
    for g in games:
        if g["status"] == "cancelled" or g["seasonType"] == "preseason": continue
        h, a = g["homeTeamId"], g["awayTeamId"]
        if (h in d1) != (a in d1): n[a if h in d1 else h] += 1
    alone = {t for t, k in n.items() if k >= 15}
    if not 300 <= len(d1 | alone) <= 420: raise Stop(f"CBBD lists {len(d1 | alone)} Division I teams, which cannot be right.")
    return d1, alone

def match_college(t, colleges, places, named):
    """(college id or None, candidates). A name counts only when the school is also in the state CBBD gives."""
    s = t["school"]; bare = re.sub(r"\s*\(.*\)$", "", s); full = {c["name"]: i for i, c in colleges.items()}
    cand = {named.get(s)} | {full.get(x) for x in (bare, f"{bare} University", f"University of {bare}", f"{bare} College", bare.replace("St.", "State") + " University")}
    cand = sorted(c for c in cand if c in colleges)
    def state(c):
        p = colleges[c]["place"]
        while p and places.get(p, {}).get("kind") != "state": p = places.get(p, {}).get("parent")
        return p
    st = (t.get("currentState") or "").strip(); st = STATES.get(st.upper()) or slug(st) if st else None
    ok = [c for c in cand if st and state(c) == st]
    return (ok[0] if len(ok) == 1 else None), cand

def build_games(year, games, tid, review):
    """CBBD games -> our rows. Exhibitions and games with no Division I team are left out."""
    rows = []
    for g in games:
        h, a = tid.get(g["homeTeamId"], NON), tid.get(g["awayTeamId"], NON)
        if g["seasonType"] == "preseason" or h == a == NON: continue
        t = when(g["startDate"]); final = g["status"] == "final"; hp, ap = (g.get("homePoints"), g.get("awayPoints")) if final else (None, None); status = g["status"]
        if final and (hp is None or ap is None or hp == ap):
            review["game"].append({"game": f"cbbd-{g['id']}", "season": year, "why": "marked final without two different scores; left out of the records"}); hp = ap = None
        rows.append([f"cbbd-{g['id']}", f"{LEAGUE}-{year}", t.astimezone(ET).date().isoformat(), None if g.get("startTimeTbd") else iso(t.astimezone(datetime.timezone.utc)), h, a, hp, ap,
                     bool(g.get("neutralSite")), bool(g.get("conferenceGame")), g["seasonType"], round_of(g.get("gameNotes")), g.get("tournament") or None, (g.get("gameNotes") or "").strip() or None, status,
                     g["homeTeam"] if h == NON else g["awayTeam"] if a == NON else None])
    return sorted(rows, key=lambda r: (r[2], r[3] or "", r[0]))

def records(rows):
    """{team: [wins, losses, conference wins, conference losses]}, added up from the games. Tournament games are not conference-standings games."""
    rec = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        x = dict(zip(GAME_COLS, r))
        if x["home_score"] is None: continue
        won = x["home_score"] > x["away_score"]; league = x["conference_game"] and x["type"] == "regular" and not x["tournament"] and not x["round"]
        for t, w in ((x["home"], won), (x["away"], not won)):
            rec[t][0 if w else 1] += 1
            if league: rec[t][2 if w else 3] += 1
    rec.pop(NON, None); return rec

def build_rankings(year, polls, tid, review):
    rows, seen = [], set()
    for p in polls:
        if p["pollType"].lower() not in ("ap", "ap top 25") or p.get("ranking") is None: continue
        t = tid.get(int(p["teamId"])); k = (p["seasonType"], p["week"], p["teamId"])
        if not t: review["ranking"].append({"season": year, "week": p["week"], "name": p["team"], "why": "ranked, but not in this season's list of Division I teams"}); continue
        if k in seen: continue
        seen.add(k); num = lambda v: None if v is None else int(v)
        rows.append([LEAGUE, f"{LEAGUE}-{year}", p["seasonType"], p["week"], p["pollDate"][:10] if p.get("pollDate") else None, t, int(p["ranking"]), "AP", num(p.get("points")), num(p.get("firstPlaceVotes"))])
    order = {"preseason": 0, "regular": 1, "postseason": 2}
    return sorted(rows, key=lambda r: (order[r[2]], r[3], r[6], r[5]))

def build_team_seasons(year, teams, games, d1, rows, polls, tid, done, review):
    conf = {t["id"]: t.get("conference") for t in teams}; played = collections.defaultdict(collections.Counter)
    for g in games:
        for s in ("home", "away"):
            if g.get(s + "Conference"): played[g[s + "TeamId"]][g[s + "Conference"]] += 1
    rec = records(rows); last = [r for r in polls if r[2] == "postseason"]; final = {}
    if last: w = max(r[3] for r in last); final = {r[5]: r[6] for r in last if r[3] == w}
    elif done: review["season"].append({"season": year, "why": "no AP poll after the tournament, so final rankings are blank"})
    ncaa = {}
    for g in games:
        if (g.get("tournament") or "").strip().upper() in ("NCAA", "NCAA TOURNAMENT"):
            for s in ("home", "away"): ncaa.setdefault(tid.get(g[s + "TeamId"]), g.get(s + "Seed"))
    field = done and 64 <= len(ncaa) <= 80           # 68 teams today; the field may grow
    if done and not field: review["season"].append({"season": year, "why": f"{len(ncaa)} teams have NCAA tournament games, which is not a full field, so tournament and seed are blank"})
    out = {}
    for c in d1:
        t = tid[c]; w = rec.get(t, [0, 0, 0, 0])
        out[f"{t}-{year}"] = {"team": t, "season": f"{LEAGUE}-{year}", "conference": conf.get(c) or (played[c].most_common(1)[0][0] if played[c] else None), "division": None, "record": w[:2], "conference_record": w[2:],
                              "final_ranking": final.get(t), "made_playoffs": t in ncaa if field else None, "seed": ncaa.get(t) if field else None}
    return out

# ---------------------------------------------------------------- putting it together
def rj(*p):
    f = os.path.join(*p); return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
def this_season(today): return today.year + (today.month >= 7)

def load(api, years, today, model=MODEL, odds_names=None, say=print):
    """Fetch and build the given seasons. Returns {file path: contents}; the caller writes them."""
    out = os.path.join(model, "cbb"); checked = today.isoformat(); rv = collections.defaultdict(list)
    info = api.get("/info"); left = info.get("remainingCalls") if isinstance(info, dict) else None
    if left is not None and left < 10 * len(years): raise Stop(f"Only {int(left)} CBBD calls are left this month and this run needs about {8 * len(years)}. Nothing was fetched.")
    colleges, places, names = rj(model, "college.json"), rj(model, "place.json"), rj(model, "names.json").get("college", {})
    years = set(years); reg = Register(os.path.join(model, "ids.json"), rv["id_conflict"]); hand = rj(os.path.dirname(model), "model_decisions.json").get("cbb_colleges", {})
    team, season, ts, ext = (rj(out, f + ".json") for f in ("team", "season", "team_season", "external_id")); ext = ext.get("team", {})
    old = rj(out, "ranking.json"); ranks = [r for r in old.get("rows", []) if int(r[1][-4:]) not in years]; files = {}
    team[NON] = {"league": None, "name": "non-D-I", "school": None, "names": [], "sport": "Basketball", "city": None, "college": None, "source": SITE, "checked": checked}
    reg.get("team", ["cbbd:non-d-i"], NON)
    for y in sorted(years):
        teams = api.get("/teams", season=y); games = fetch_games(api, y); polls = api.get("/rankings", season=y, pollType="ap")
        member, alone = division_one(teams, games); d1 = member | alone; info = {t["id"]: t for t in teams}; tid = {}
        for c in sorted(d1):
            t = info.get(c) or {"id": c, "school": next(g[s + "Team"] for g in games for s in ("home", "away") if g[s + "TeamId"] == c)}
            i = tid[c] = reg.get("team", [f"cbbd:{c}"], "cbb-" + slug(t["school"]))
            col, cand = match_college(t, colleges, places, names)
            if t["school"] in hand: col = hand[t["school"]]
            if col and col not in colleges: raise Stop(f"data/model_decisions.json ties {t['school']} to {col}, which is not a college id.")
            team[i] = {"league": LEAGUE, "name": t.get("displayName") or t["school"], "school": t["school"], "names": [], "sport": "Basketball", "city": colleges[col]["place"] if col else None, "college": col, "source": SITE, "checked": checked}
            x = ext.setdefault(i, {}); x["cbbd"] = c; x["cbbd_source"] = t.get("sourceId") or x.get("cbbd_source"); x.setdefault("odds_api", None)
            if not col: rv["college"].append({"team": i, "name": t["school"], "state": t.get("currentState"), "candidates": cand, "why": "name matches, state does not or is unknown" if cand else "no college in college.json has this name"})
            if c in alone: rv["independent"].append({"team": i, "season": y, "why": "no conference listed; counted as Division I because it plays 15 or more Division I teams"})
        rows = build_games(y, games, tid, rv); done = y < this_season(today)
        if not rows: raise Stop(f"CBBD has no games for {y}.")
        before = rj(out, f"game-{y}.json").get("rows", []); fin = lambda rs: sum(r[6] is not None for r in rs)
        if fin(rows) < fin(before) * .98: raise Stop(f"CBBD now gives {fin(rows)} finished games for {y}, down from {fin(before)}. Nothing was written.")
        pr = build_rankings(y, polls, tid, rv); ranks += pr
        season[f"{LEAGUE}-{y}"] = {"league": LEAGUE, "year": y, "label": f"{y - 1}-{y % 100:02d}", "first_game": rows[0][2], "last_game": rows[-1][2], "source": SITE, "checked": checked}
        ts = {k: v for k, v in ts.items() if v["season"] != f"{LEAGUE}-{y}"}; ts.update(build_team_seasons(y, teams, games, d1, rows, pr, tid, done, rv))
        files[f"cbb/game-{y}.json"] = {"source": SITE, "checked": checked, "cols": GAME_COLS, "rows": rows}
        say(f"  {y - 1}-{y % 100:02d}: {len(d1)} teams, {len(rows)} games ({fin(rows)} finished), {len(pr)} AP poll places")
    if odds_names is not None:
        norm = lambda s: slug(s.replace("St.", "State")); by = collections.defaultdict(set)
        for i, t in team.items():
            if i != NON: by[norm(t["name"])].add(i)
        for n in sorted(set(odds_names)):
            hit = by.get(norm(n), set())
            if len(hit) == 1: ext[min(hit)]["odds_api"] = n
            else: rv["odds_api"].append({"name": n, "candidates": sorted(hit), "why": "no program has exactly this name" if not hit else "more than one program has this name"})
    # notes about seasons and schools this run did not look at still stand
    seen = {x["team"] for x in ts.values() if int(x["season"][-4:]) in years}
    for k, notes in rj(out, "review.json").items():
        rv[k] += [x for x in notes if k != "id_conflict" and (x["season"] not in years if "season" in x else x["team"] not in seen if "team" in x else odds_names is None)]
    ranks.sort(key=lambda r: r[1])
    uniq = lambda rs: [json.loads(x) for x in sorted({json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rs})]
    files.update({"cbb/team.json": team, "cbb/season.json": season, "cbb/team_season.json": ts, "cbb/external_id.json": {"team": ext}, "cbb/review.json": {k: uniq(v) for k, v in rv.items() if v},
                  "cbb/ranking.json": {"source": SITE, "checked": checked, "cols": RANK_COLS, "rows": ranks}, "ids.json": reg.ids})
    return {os.path.join(model, k): v for k, v in files.items()}

def write(files):
    """Write beside each file first, then swap them all in, so a crash cannot leave half a set."""
    for f, d in files.items():
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f + ".new", "w", encoding="utf-8") as o: json.dump(d, o, ensure_ascii=False, separators=(",", ":"), sort_keys=True); o.write("\n")
    for f in files: os.replace(f + ".new", f)

def main(argv=None):
    a = argparse.ArgumentParser(description="Load men's Division I basketball from CBBD.")
    a.add_argument("--all", action="store_true"); a.add_argument("--season", type=int); a.add_argument("--odds-names", metavar="FILE"); a = a.parse_args(argv)
    today = datetime.datetime.now(ET).date(); now = this_season(today); last4 = range(now - 3, now + 1)
    try:
        api = Api(read_key())
        years = [a.season] if a.season else [y for y in last4 if a.all or y == now or not os.path.exists(os.path.join(MODEL, "cbb", f"game-{y}.json"))]
        files = load(api, years, today, odds_names=json.load(open(a.odds_names, encoding="utf-8")) if a.odds_names else None)
    except Stop as e: print(e, file=sys.stderr); return 2
    write(files); rv = files[os.path.join(MODEL, "cbb", "review.json")]
    print(f"{api.calls} calls used. To review:", {k: len(v) for k, v in rv.items()} or "nothing")
    # Site policy: no Russia-born athletes, no Russian awards. This script adds no people; the check runs after every build all the same.
    subprocess.run([sys.executable, os.path.join(HERE, "exclude_russia.py")], check=True, stdout=subprocess.DEVNULL)
    return 0

if __name__ == "__main__": sys.exit(main())
