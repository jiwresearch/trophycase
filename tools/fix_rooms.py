#!/usr/bin/env python3
"""Apply data/room_fixes.json to the built wings. Runs at the end of every wing build (before exclude_russia.py); safe to re-run.

  college     school names the builds garbled, by wing: {"rooms": {room id: name}, "labels": {garbled name: name}}
  wrong_link  rooms that were tied to another person's article: every fact that came from it is replaced by what the rosters say
  source      rooms whose facts are right but whose source link went to another person's page
  awards      names cut off inside a wiki link: "drop" the broken ones, put the infobox's own in their place
  award_year  a year that doesn't belong to a season award: {"award", "year", "rooms"}; the award goes too when no other year is left
  merge       two rooms for one person: "drop" is folded into "keep", and the old id redirects (data/aliases.json)

Leftover wiki markup in award names, team names and Big Moments is cleaned as well.
"""
import html, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINGS = {"nfl": "rooms", "mlb": "mlb-rooms", "hoops": "hoops-rooms", "olympics": "olympics-rooms", "nhl": "nhl-rooms"}
POSSIBLE_MARKUP = re.compile(r"\[\[|\]\]|\{\{|\}\}|<!--|-->|\n|&(?:amp|nbsp|ndash|mdash);")
def clean(s):
    """Plain text from a label with leftover wiki markup."""
    if not POSSIBLE_MARKUP.search(s): return s
    s = re.sub(r"<!--.*|-->.*", "", html.unescape(s).replace("\xa0", " "), flags=re.S)
    s = re.sub(r"\{\{\s*\w+\s*\||\}\}|\{\{", "", s); s = re.sub(r"\[\[(?:[^\[\]|]*\|)?|\]\]", "", s)
    return re.sub(r"\s+", " ", s).strip()
def shard(s_):
    h = 7
    for ch in s_: h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return str(h % 256)
def dump(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"))

def same_once(D):
    """Point every row at the first copy of a repeated team or award, once names are clean."""
    for table, col in (("teams", 9), ("awards", 12)):
        first = {}; to = [first.setdefault(json.dumps(v), i) for i, v in enumerate(D[table])]
        if len(first) == len(to): continue
        for r in D["rows"]: r[col] = list(dict.fromkeys(to[t] for t in r[col])) if col == 9 else [[to[a[0]]] + a[1:] for a in r[col]]

class Wing:
    def __init__(self, w):
        self.w, self.path = w, os.path.join(ROOT, "data", w + ".json"); self.D = json.load(open(self.path, encoding="utf-8")); self.before = json.dumps(self.D)
        self.row = {r[0]: r for r in self.D["rows"]}; self.shards = {}; self.touched = set()
    def ix(self, table, v):
        t = self.D[table]
        if v not in t: t.append(v)
        return t.index(v)
    def room(self, i):
        k = shard(i)
        if k not in self.shards: self.shards[k] = json.load(open(os.path.join(ROOT, "data", WINGS[self.w], k + ".json"), encoding="utf-8"))
        return self.shards[k]
    def set_room(self, i, stories=None, stats=None):
        d = self.room(i); new = [d[i][0] if stories is None else stories, d[i][1] if stats is None else stats]
        if new != d[i]: d[i] = new; self.touched.add(shard(i))
    def award(self, a):                                # [name, kind, shelf, years, count]
        have = next((n for n, x in enumerate(self.D["awards"]) if x[0] == a[0]), None)
        return [self.ix("awards", a[:3]) if have is None else have, a[3], a[4]]
    def save(self):
        if json.dumps(self.D) != self.before: dump(self.path, self.D)
        for k in self.touched: dump(os.path.join(ROOT, "data", WINGS[self.w], k + ".json"), self.shards[k])

def run():
    F = json.load(open(os.path.join(ROOT, "data", "room_fixes.json"), encoding="utf-8"))
    W = {w: Wing(w) for w in WINGS if os.path.exists(os.path.join(ROOT, "data", w + ".json"))}; n = dict.fromkeys(("awards", "text", "college", "award_year", "wrong_link", "source", "merge"), 0)
    for f in F["awards"]:                              # first, while the broken names can still be told apart
        x = W.get(f["wing"]); r = x and x.row.get(f["id"])
        if not r or not any(x.D["awards"][a[0]][0] in f["drop"] for a in r[12]): continue
        r[12] = [a for a in r[12] if x.D["awards"][a[0]][0] not in f["drop"]]; have = {x.D["awards"][a[0]][0] for a in r[12]}
        r[12] += [x.award(a) for a in f["awards"] if a[0] not in have]; n["awards"] += 1
    for x in W.values():
        x.D["teams"] = [clean(t) for t in x.D["teams"]]; x.D["awards"] = [[clean(a[0])] + a[1:] for a in x.D["awards"]]
        same_once(x.D)
        for k in range(256):
            p = os.path.join(ROOT, "data", WINGS[x.w], f"{k}.json")
            if not os.path.exists(p): continue
            raw = open(p, encoding="utf-8").read()
            if not re.search(r"\[\[[^\"\[]|\]\][^,\]}]|\{\{|<!--|-->|\\n|&(?:amp|nbsp|ndash|mdash);", raw): continue
            d = json.loads(raw)
            for i, v in d.items():
                new = [[[clean(t) if isinstance(t, str) else t for t in s] for s in part] for part in v]
                if new != v: d[i] = new; n["text"] += 1; x.shards[str(k)] = d; x.touched.add(str(k))
        C = F["college"].get(x.w, {})
        for i, r in x.row.items():
            old = x.D["colleges"][r[8]]; new = C.get("rooms", {}).get(i) or C.get("labels", {}).get(old)
            if not new or new == old: continue
            r[8] = x.ix("colleges", new); n["college"] += 1
            first = lambda c: c if x.w == "nfl" else c.split("; ")[0]
            st = [[s[0], s[1], re.sub(r" out of .*?\.$", "" if new == "—" else (" out of " + first(new)).replace("\\", "") + ("" if new.endswith(".") else "."), s[2]) if s[1].startswith("Drafted by") else s[2]] for s in x.room(i)[i][0]]
            x.set_room(i, stories=st)
    for f in F["wrong_link"]:
        x = W.get(f["wing"]); r = x and x.row.get(f["id"])
        if not r: continue
        r[4], r[5], r[6], r[7] = x.ix("born", ""), x.ix("regions", ""), None, None
        r[8] = x.ix("colleges", f["college"]); r[12] = [x.award(a) for a in f["awards"]]; r[13] = [t for t in r[13] if t != "born"]; r[14] = f["source"]
        if r[3] == 1: r[3] = 2                         # the Hall of Fame plaque was the other man's
        x.set_room(f["id"], f["stories"], []); n["wrong_link"] += 1
    for f in F["award_year"]:
        x = W.get(f["wing"])
        for r in (x.row[i] for i in f["rooms"] if x and i in x.row):
            for a in [a for a in r[12] if x.D["awards"][a[0]][0] == f["award"] and f["year"] in (a[1] or "").split(", ")]:
                left = [y for y in a[1].split(", ") if y != f["year"]]; n["award_year"] += 1
                if left: a[1] = ", ".join(left); a[2] = a[2] - 1 if a[2] > 2 else 0      # 0 means once
                else: r[12].remove(a)
    for f in F["source"]:
        x = W.get(f["wing"]); r = x and x.row.get(f["id"])
        if r: r[14] = f["source"]; n["source"] += 1
    for m in F["merge"]:
        x = W.get(m["wing"]); r = x and x.row.get(m["keep"])
        if not r: continue
        names = {x.D["awards"][a[0]][0] for a in r[12]}
        r[12] += [x.award(a) for a in m.get("awards", []) if a[0] not in names]
        r[9] += [t for t in (x.ix("teams", t) for t in m.get("teams", [])) if t not in r[9]]
        if m.get("era"): r[10] = m["era"]
        if m.get("jersey") and r[11] is None: r[11] = m["jersey"]
        if m.get("line"): r[15:16] = [m["line"]]
        st = m.get("stories"); sx = x.room(m["keep"])[m["keep"]][1]
        x.set_room(m["keep"], st, sx + [s for s in m.get("stats", []) if s not in sx]); n["merge"] += 1
        for y in W.values():
            if m["drop"] in y.row:
                y.D["rows"] = [q for q in y.D["rows"] if q[0] != m["drop"]]; d = y.room(m["drop"])
                if d.pop(m["drop"], None) is not None: y.touched.add(shard(m["drop"]))
    for x in W.values(): x.save()
    p = os.path.join(ROOT, "data", "aliases.json"); al = {m["drop"]: m["keep"] for m in sorted(F["merge"], key=lambda m: m["drop"])}
    dump(p, al)
    print("room fixes:", ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in n.items()))

if __name__ == "__main__": run()
