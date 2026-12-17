#!/usr/bin/env python3
"""Test tools/load_cbb.py against a made-up season, with no key and no network: python3 tools/test_load_cbb.py"""
import collections, contextlib, datetime, http.server, io, json, os, random, shutil, sys, tempfile, threading, unittest, warnings, urllib.error, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import load_cbb as L

KEY = "test-not-a-real-key"
TODAY = datetime.date(2026, 12, 17)
REAL = {1: ("West Virginia", "West Virginia Mountaineers", "WV"), 2: ("Miami", "Miami Hurricanes", "FL"), 3: ("Miami (OH)", "Miami (OH) RedHawks", "OH"), 4: ("Saint John's", "Saint John's Red Storm", "NY")}
IND, SMALL = 900, 901                                # an independent, and a school outside Division I

class Fake:
    """Answers like the API: the same fields, the season and date filters, oldest first, at most CAP games."""
    def __init__(self, seasons=(2024, 2025, 2026, 2027), per=12, cap=L.CAP):
        self.cap, self.log, self.games, self.polls, self.left = cap, [], {}, {}, 900
        self.teams = [{"id": i, "sourceId": str(5000 + i), "school": REAL.get(i, (f"School {i}",))[0], "displayName": REAL[i][1] if i in REAL else f"School {i} Owls", "currentState": REAL[i][2] if i in REAL else None,
                       "conferenceId": i % 30 + 1, "conference": f"C{i % 30 + 1}"} for i in range(1, 361)]
        self.teams += [{"id": IND, "sourceId": "1", "school": "Loner State", "displayName": "Loner State Wolves", "conferenceId": None, "conference": None}, {"id": SMALL, "sourceId": "2", "school": "Tiny College", "displayName": "Tiny College", "conferenceId": None, "conference": None}]
        self.name = {t["id"]: t["school"] for t in self.teams}; self.conf = {t["id"]: t["conference"] for t in self.teams}
        for y in seasons: self.season(y, per)
    def game(self, y, when, h, a, rnd, **kw):
        n = len(self.games[y]) + 1; s = rnd.sample(range(50, 100), 2); fin = when.date() < TODAY
        self.games[y].append(dict({"id": y * 100000 + n, "sourceId": "x", "season": y, "seasonType": "regular", "startDate": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "startTimeTbd": False, "neutralSite": False, "conferenceGame": self.conf[h] == self.conf[a] is not None,
            "tournament": None, "gameNotes": None, "status": "final" if fin else "scheduled", "homeTeamId": h, "homeTeam": self.name[h], "homeConference": self.conf[h], "homeSeed": None, "homePoints": s[0] if fin else None,
            "awayTeamId": a, "awayTeam": self.name[a], "awayConference": self.conf[a], "awaySeed": None, "awayPoints": s[1] if fin else None}, **kw))
    def season(self, y, per):
        r = random.Random(y); self.games[y] = []; d0 = datetime.datetime(y - 1, 11, 3, 0, 30)
        for k in range(per):
            ids = list(range(1, 361)); r.shuffle(ids)
            for h, a in zip(ids[::2], ids[1::2]): self.game(y, d0 + datetime.timedelta(days=9 * k, hours=r.randrange(5)), h, a, r)
        for k in range(16): self.game(y, d0 + datetime.timedelta(days=5 * k), IND, k + 1, r)
        self.game(y, d0, 1, SMALL, r); self.game(y, d0, SMALL, SMALL, r); self.game(y, d0, 1, 2, r, seasonType="preseason")
        self.game(y, d0 + datetime.timedelta(days=125), 31, 1, r, tournament="C2", gameNotes="C2 Tournament - Semifinals", conferenceGame=True)
        for k in range(34): self.game(y, datetime.datetime(y, 3, 20, 17), 2 * k + 1, 2 * k + 2, r, seasonType="postseason", tournament="NCAA", neutralSite=True, gameNotes="Men's Basketball Championship - South Region - 1st Round", homeSeed=1, awaySeed=16)
        self.polls[y] = [{"season": y, "seasonType": "regular", "week": w, "pollDate": f"{y - 1}-11-{w + 9:02d}T00:00:00.000Z", "pollType": "ap", "teamId": float(t), "team": self.name[t], "ranking": float(t), "points": 100.0, "firstPlaceVotes": None} for w in (1, 2) for t in range(1, 26)]
        self.polls[y].append(dict(self.polls[y][0], teamId=40.0, team=self.name[40], ranking=None))        # "also receiving votes"
        if datetime.date(y, 4, 10) < TODAY: self.polls[y] += [dict(p, seasonType="postseason", week=1, pollDate=f"{y}-04-08T00:00:00Z", ranking=26 - p["ranking"]) for p in self.polls[y][:25]]
    def __call__(self, req, timeout=None):
        u = urllib.parse.urlparse(req.full_url); q = dict(urllib.parse.parse_qsl(u.query)); self.log.append((u.path, q)); assert req.get_header("Authorization") == "Bearer " + KEY; assert KEY not in req.full_url
        y = int(q.get("season", 0))
        if u.path == "/info": out = {"remainingCalls": self.left}
        elif u.path == "/teams": out = self.teams
        elif u.path == "/rankings": out = self.polls[y]
        else:
            a, b = q["startDateRange"], q["endDateRange"]; out = sorted((g for g in self.games[y] if a <= g["startDate"][:19] + "Z" <= b), key=lambda g: g["startDate"])[:self.cap]
        return io.BytesIO(json.dumps(out).encode())

class Base(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore", ResourceWarning)
        self.dir = tempfile.mkdtemp(); self.model = os.path.join(self.dir, "data", "model"); os.makedirs(self.model); self.addCleanup(shutil.rmtree, self.dir)
        for f in ("college", "place", "names", "ids"): shutil.copy(os.path.join(L.MODEL, f + ".json"), self.model)
        p = os.path.join(self.model, "ids.json"); ids = json.load(open(p, encoding="utf-8")); ids["team"] = {k: v for k, v in ids["team"].items() if not k.startswith("cbb-")}      # the made-up teams reuse CBBD's numbers
        with open(p, "w", encoding="utf-8") as f: json.dump(ids, f)
    def run_load(self, fake, years=(2024, 2025, 2026, 2027), **kw):
        api = L.Api(KEY, pause=0); api.open = fake; files = L.load(api, list(years), TODAY, model=self.model, say=lambda *_: None, **kw); self.calls = api.calls
        return {os.path.relpath(k, self.model): v for k, v in files.items()}
    def save(self, files): L.write({os.path.join(self.model, k): v for k, v in files.items()})
    def bytes(self):
        return {os.path.join(d, f): open(os.path.join(d, f), "rb").read() for d, _, fs in os.walk(self.model) for f in fs}

    def same(self, a):
        b = self.bytes(); self.assertEqual([os.path.basename(f) for f in sorted(set(a) | set(b)) if a.get(f) != b.get(f)], [], "files changed")

class Key(Base):
    def path(self, text=None):
        p = os.path.join(self.dir, "key")
        if text is not None: open(p, "w").write(text); os.chmod(p, 0o600)
        return p
    def test_missing_or_bad(self):
        for text, say in ((None, "No CBBD key found"), ("", "is empty"), (" \n", "is empty"), ("two words\n", "only the key"), ("a\nb", "only the key")):
            with self.assertRaisesRegex(L.Stop, say): L.read_key(self.path(text))
    def test_good(self):
        self.assertEqual(L.read_key(self.path(KEY + "\n")), KEY); self.assertEqual(L.read_key(self.path("Bearer " + KEY)), KEY)
    def test_main_without_key(self):
        was, L.KEY_FILE = L.KEY_FILE, os.path.join(self.dir, "none"); err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err): self.assertEqual(L.main([]), 2)
        finally: L.KEY_FILE = was
        self.assertEqual(len(err.getvalue().strip().splitlines()), 1); self.assertNotIn("Traceback", err.getvalue())
    def test_refused_key_is_not_shown(self):
        for code, say in ((401, "refused the key"), (403, "refused the key"), (404, "HTTP 404"), (429, "allowance"), (503, "4 tries")):
            def no(req, timeout=None): raise urllib.error.HTTPError(req.full_url, code, KEY, {}, None)
            api = L.Api(KEY, pause=0); api.open = no
            with self.assertRaisesRegex(L.Stop, say) as e: api.get("/teams")
            self.assertNotIn(KEY, str(e.exception))
    def test_redirect_is_not_followed(self):
        seen = []
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self): seen.append(self.path); self.send_response(302); self.send_header("Location", "/elsewhere"); self.end_headers()
            def log_message(self, *a): pass
        s = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); was, L.API = L.API, f"http://127.0.0.1:{s.server_port}"
        try:
            with self.assertRaises(L.Stop): L.Api(KEY, pause=0).get("/teams")
        finally: L.API = was; s.shutdown(); s.server_close()
        self.assertEqual(seen, ["/teams"])

class Load(Base):
    def test_tables(self):
        fake = Fake(); f = self.run_load(fake); y = 2025; rows = [dict(zip(L.GAME_COLS, r)) for r in f[f"cbb/game-{y}.json"]["rows"]]; T, TS = f["cbb/team.json"], f["cbb/team_season.json"]; S = f"{L.LEAGUE}-{y}"
        self.assertEqual(self.calls, 32); self.assertEqual(len(T), 362); self.assertEqual(len(TS), 361 * 4); self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertEqual(len(rows), len(fake.games[y]) - 2)                                          # the exhibition and the all-non-D-I game are gone
        lump = [r for r in rows if L.NON in (r["home"], r["away"])]; self.assertEqual([(r["home"], r["away"], r["non_d_i_name"]) for r in lump], [("cbb-west-virginia", L.NON, "Tiny College")])
        self.assertIn("cbb-loner-state", T); self.assertEqual({x["team"] for x in f["cbb/review.json"]["independent"]}, {"cbb-loner-state"})
        # records, counted a second way
        for c, t in ((1, "cbb-west-virginia"), (IND, "cbb-loner-state"), (77, "cbb-school-77")):
            g = [g for g in fake.games[y] if c in (g["homeTeamId"], g["awayTeamId"]) and g["seasonType"] != "preseason"]; w = sum((g["homePoints"] > g["awayPoints"]) == (g["homeTeamId"] == c) for g in g)
            self.assertEqual(TS[f"{t}-{y}"]["record"], [w, len(g) - w])
            cg = [x for x in g if x["conferenceGame"] and not x["tournament"]]; self.assertEqual(sum(TS[f"{t}-{y}"]["conference_record"]), len(cg))
        self.assertEqual((TS[f"cbb-west-virginia-{y}"]["seed"], TS[f"cbb-west-virginia-{y}"]["made_playoffs"], TS[f"cbb-west-virginia-{y}"]["final_ranking"]), (1, True, 25)); self.assertIs(TS[f"cbb-school-200-{y}"]["made_playoffs"], False)
        now = TS["cbb-west-virginia-2027"]; self.assertEqual((now["final_ranking"], now["made_playoffs"], now["seed"]), (None, None, None))      # this season is not over
        self.assertEqual({r["round"] for r in rows if r["type"] == "postseason"}, {"First round"})
        g = fake.games[y][0]; r = next(r for r in rows if r["id"] == f"cbbd-{g['id']}"); self.assertEqual(r["date"], L.when(g["startDate"]).astimezone(L.ET).date().isoformat()); self.assertEqual(r["tip"][:19], g["startDate"][:19])
        self.assertTrue(any(r["date"] != r["tip"][:10] for r in rows))                               # late tips belong to the evening before in UTC
        rk = [dict(zip(L.RANK_COLS, r)) for r in f["cbb/ranking.json"]["rows"] if r[1] == S]; self.assertEqual(len(rk), 75); self.assertEqual({r["poll"] for r in rk}, {"AP"})
        self.assertEqual(f["cbb/external_id.json"]["team"]["cbb-west-virginia"], {"cbbd": 1, "cbbd_source": "5001", "odds_api": None})
        self.assertEqual((T["cbb-west-virginia"]["college"], T["cbb-miami"]["college"], T["cbb-miami-oh"]["college"]), ("west-virginia-university", "university-of-miami", "miami-university"))
        self.assertNotIn("odds", json.dumps([f[k] for k in f if "game-" in k])); self.assertNotIn(KEY, json.dumps(f))
    def test_full_window_is_split(self):
        a = self.run_load(Fake(), [2025])["cbb/game-2025.json"]; n = self.calls; small = Fake(cap=200); was, L.CAP = L.CAP, 200
        try: b = self.run_load(small, [2025])["cbb/game-2025.json"]
        finally: L.CAP = was
        self.assertTrue(a == b, "games differ"); self.assertGreater(self.calls, n)
    def test_rerun(self):
        self.save(self.run_load(Fake())); a = self.bytes(); self.save(self.run_load(Fake())); self.same(a)
        self.save(self.run_load(Fake(), [2027])); self.same(a); self.assertEqual(self.calls, 8)               # a nightly run keeps the older seasons
        ids = json.load(open(os.path.join(self.model, "ids.json")))["team"]; renamed = Fake(); renamed.teams[0]["school"] = "WVU"; renamed.name[1] = "WVU"
        f = self.run_load(renamed); self.assertTrue(f["ids.json"]["team"] == ids, "team ids changed"); self.assertEqual(f["cbb/external_id.json"]["team"]["cbb-west-virginia"]["cbbd"], 1)
    def test_refuses_bad_answers(self):
        self.save(self.run_load(Fake())); a = self.bytes(); fewer = Fake(per=6)
        with self.assertRaisesRegex(L.Stop, "down from"): self.run_load(fewer)
        few = Fake(); few.teams = few.teams[:50]
        with self.assertRaisesRegex(L.Stop, "Division I teams"): self.run_load(few)
        low = Fake(); low.left = 5
        with self.assertRaisesRegex(L.Stop, "calls are left"): self.run_load(low)
        self.assertEqual(low.log, [("/info", {})]); self.same(a)
    def test_odds_names(self):
        f = self.run_load(Fake(), [2027], odds_names=["West Virginia Mountaineers", "Saint John's Red Storm", "Nowhere Bears"]); e = f["cbb/external_id.json"]["team"]
        self.assertEqual(e["cbb-west-virginia"]["odds_api"], "West Virginia Mountaineers"); self.assertEqual([x["name"] for x in f["cbb/review.json"]["odds_api"]], ["Nowhere Bears"])
    def test_rounds(self):
        for note, want in (("Men's Basketball Championship - South Region - Sweet 16", "Sweet 16"), ("Big 12 Championship - Final", "Final"), ("NIT - Quarterfinals", "Quarterfinal"), ("Maui Invitational", None), ("Men's Basketball Championship - National Championship", "Final"), ("Big 12 Tournament - Semifinal", "Semifinal"), (None, None)):
            self.assertEqual(L.round_of(note), want, note)

if __name__ == "__main__": unittest.main()
