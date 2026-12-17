#!/usr/bin/env python3
"""Fetch the outside records behind team and college names. Run before tools/build_entities.py.

Every athlete infobox already downloaded (NFL, basketball, hockey) links its teams and colleges to a Wikipedia
article. This collects those link targets, then asks Wikipedia which Wikidata item each article is, and Wikidata
where it is. For a college sports team it also finds the school: the program article's "university" field.

Output, in data-raw/entities/ (safe to re-run; finished parts are kept):
  links.json      {"team": {wing: {display name: {article: count}}}, "college": {display name: {article: count}}}
  titles.json     {article as linked: {"title": final title after redirects, "qid": Wikidata id or null}}
  items.json      {qid: {"label", "types", "league", "city", "coord", "parent", "country", "enwiki"}}
  programs.json   {program article title: school article title}
  boxes.json      {team article title: its infobox, for franchises' names over time}
"""
import collections, datetime, gzip, json, os, re, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data-raw"); OUT = os.path.join(RAW, "entities")
UA = "StaticSiteDataBuilder/1.0"
WP = "https://en.wikipedia.org/w/api.php"; SPARQL = "https://query.wikidata.org/sparql"
LINK = re.compile(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|([^\[\]]*))?\]\]")
TEAM_FIELD = re.compile(r"(team\d+|pastteams|played_for|teams?$|current_?team|draft_?team|nflteams?|former_teams?)")
COLLEGE_FIELD = re.compile(r"(college\d*$|college_team)")

# Articles whose title now means another team than when the player pages were downloaded (October 2026).
MOVED = {"Houston Comets": "Houston Comets (1997–2008)"}        # the old title became the Connecticut Sun's new name for 2027

def post(url, data, accept="application/json"):
    body = urllib.parse.urlencode(data).encode()
    for n in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"User-Agent": UA, "Accept": accept}), timeout=90) as r:
                return json.load(r)
        except Exception as e:
            if n == 5: raise
            wait = int(getattr(e, "headers", None) and e.headers.get("Retry-After") or 0) or 3 * 2 ** n
            print("  retry in", wait, "s:", e); time.sleep(wait)

def load(name): 
    p = os.path.join(OUT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
def save(name, d): json.dump(d, open(os.path.join(OUT, name), "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
def chunks(xs, n): xs = sorted(xs); return [xs[i:i + n] for i in range(0, len(xs), n)]
def title(t): t = " ".join(t.replace("_", " ").split()); return t[:1].upper() + t[1:]

def clean_college(c):
    """Undo leftover wiki markup in a college name: '*Idaho', '[[Miami RedHawks men's basketball', 'South Florida (2013&ndash'."""
    c = re.sub(r"<!--.*", "", c).replace("[[", "").replace("]]", "").split("|")[-1].split("#")[0]
    return " ".join(re.sub(r"\s*\(\d{4}.*$", "", c).lstrip("*→ ").split())

def fields(box):
    out, cur = {}, None
    for ln in box.split("\n"):
        m = re.match(r"\s*\|\s*([A-Za-z_ ]+?\d*)\s*=\s*(.*)", ln)
        if m: cur = m.group(1).strip().lower(); out[cur] = m.group(2)
        elif cur: out[cur] += "\n" + ln
    return out

def collect():
    team = {}; college = collections.defaultdict(collections.Counter)
    for wing, p in (("nfl", "wiki_infobox.jsonl.gz"), ("hoops", "hoops/infobox.jsonl.gz"), ("nhl", "nhl/infobox.jsonl.gz")):
        team[wing] = collections.defaultdict(collections.Counter)
        for line in gzip.open(os.path.join(RAW, p), "rt", encoding="utf-8"):
            for k, v in fields(json.loads(line).get("infobox") or "").items():
                to = college if COLLEGE_FIELD.match(k) else team[wing] if TEAM_FIELD.match(k) else None
                if to is None: continue
                for m in LINK.finditer(v):
                    t = title(m.group(1))
                    d = re.sub(r"'{2,}|<[^>]*>|\{\{nowrap\|", "", m.group(2) or m.group(1)).strip()
                    if t and d and not re.match(r"(File|Image|Category):", t): to[d][t] += 1
    return {"team": team, "college": college}

def resolve(want):
    done = load("titles.json"); todo = [t for t in want if t not in done]
    print(len(todo), "article titles to resolve")
    for n, ch in enumerate(chunks(todo, 50)):
        q = post(WP, {"action": "query", "titles": "|".join(sorted({MOVED.get(t, t) for t in ch})), "redirects": 1, "prop": "pageprops", "ppprop": "wikibase_item|disambiguation", "format": "json", "formatversion": 2})["query"]
        hop = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in q.get(k, [])}
        page = {p["title"]: p for p in q.get("pages", [])}
        for t in ch:
            f, seen = MOVED.get(t, t), set()
            while f in hop and f not in seen: seen.add(f); f = hop[f]
            p = page.get(f, {}); pp = p.get("pageprops", {})
            done[t] = {"title": f, "qid": pp.get("wikibase_item"), **({"missing": True} if p.get("missing") or not p else {}), **({"disambig": True} if "disambiguation" in pp else {})}
        if n % 20 == 19: save("titles.json", done)
        time.sleep(.3)
    save("titles.json", done); return done

def items(want):
    done = load("items.json"); todo = [q for q in want if q and q not in done]
    print(len(todo), "Wikidata items to read")
    for n, ch in enumerate(chunks(todo, 200)):
        q = """SELECT ?i ?p ?v ?vl ?coord WHERE { VALUES ?i { %s } VALUES (?p ?w) { (wdt:P31 1) (wdt:P118 1) (wdt:P159 1) (wdt:P131 1) (wdt:P831 1) (wdt:P1268 1) (wdt:P17 1) (wdt:P625 1) }
 ?i ?p ?v . OPTIONAL { ?v rdfs:label ?e . FILTER(lang(?e)="en") } OPTIONAL { ?v rdfs:label ?m . FILTER(lang(?m)="mul") } BIND(COALESCE(?e,?m) AS ?vl) OPTIONAL { ?v wdt:P625 ?coord } }""" % " ".join("wd:" + x for x in ch)
        rows = post(SPARQL, {"query": q}, "application/sparql-results+json")["results"]["bindings"]
        lab = post(SPARQL, {"query": "SELECT ?i ?l ?s WHERE { VALUES ?i { %s } OPTIONAL { ?i rdfs:label ?e . FILTER(lang(?e)='en') } OPTIONAL { ?i rdfs:label ?m . FILTER(lang(?m)='mul') } BIND(COALESCE(?e,?m) AS ?l) OPTIONAL { ?a schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?s } }" % " ".join("wd:" + x for x in ch)}, "application/sparql-results+json")["results"]["bindings"]
        got = {x: {"qid": x} for x in ch}; val = lambda b, k: b.get(k, {}).get("value")
        for b in lab:
            g = got[val(b, "i").rsplit("/", 1)[1]]; g["label"] = val(b, "l"); g["enwiki"] = val(b, "s")
        name = {"P31": "types", "P118": "league", "P159": "city", "P131": "within", "P831": "parent", "P1268": "represents", "P17": "country"}
        for b in rows:
            g = got[val(b, "i").rsplit("/", 1)[1]]; p = val(b, "p").rsplit("/", 1)[1]
            if p == "P625": g["coord"] = val(b, "v"); continue
            e = [val(b, "v").rsplit("/", 1)[1], val(b, "vl"), val(b, "coord")]
            if e not in g.setdefault(name[p], []): g[name[p]].append(e)
        done.update(got); save("items.json", done); print("  ", (n + 1) * 200); time.sleep(1)
    return done

def programs(want):
    """The school behind a program article, from its infobox's university (or college/school) field."""
    done = load("programs.json"); todo = [t for t in want if t not in done]
    print(len(todo), "program articles to read")
    for ch in chunks(todo, 20):
        q = post(WP, {"action": "query", "titles": "|".join(ch), "redirects": 1, "prop": "revisions", "rvprop": "content", "rvslots": "main", "rvsection": 0, "format": "json", "formatversion": 2})["query"]
        hop = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in q.get(k, [])}
        text = {p["title"]: p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "") for p in q.get("pages", [])}
        for t in ch:
            m = re.search(r"\|\s*(?:university|college|school|institution)\s*=\s*[^\n]*?\[\[([^\[\]|#]+)", text.get(hop.get(t, t), ""), re.I)
            done[t] = title(m.group(1)) if m else None
        save("programs.json", done); time.sleep(.5)
    return done

MAJOR = re.compile(r"^(National Football League|National Basketball Association|Women's National Basketball Association|American Basketball Association|"
                   r"National Hockey League|World Hockey Association|American Football League|All-America Football Conference|Professional Women's Hockey League)$")

def boxes(want):
    done = load("boxes.json"); todo = [t for t in want if t not in done]
    print(len(todo), "franchise articles to read")
    for ch in chunks(todo, 20):
        q = post(WP, {"action": "query", "titles": "|".join(ch), "prop": "revisions", "rvprop": "content", "rvslots": "main", "rvsection": 0, "format": "json", "formatversion": 2})["query"]
        for p in q.get("pages", []): done[p["title"]] = p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "")
        save("boxes.json", done); time.sleep(.5)

def main():
    os.makedirs(OUT, exist_ok=True)
    L = collect(); save("links.json", L)
    names = {t for w in L["team"].values() for c in w.values() for t in c} | {t for c in L["college"].values() for t in c}
    T = resolve(names | {MOVED[t] for t in names if t in MOVED}); I = items({x["qid"] for x in T.values()})
    col = {T[t]["qid"] for c in L["college"].values() for t in c if T[t]["qid"]}
    par = {p[0] for q in col for p in I[q].get("parent", []) + I[q].get("represents", [])}
    I = items(par)
    prog = {I[q]["enwiki"] for q in col | par if q in I and I[q].get("enwiki")}
    P = programs(prog)
    T = resolve({s for s in P.values() if s}); items({T[s]["qid"] for s in P.values() if s})
    # Try each college name as an article title too; the build only accepts ones that are really schools.
    bare = {clean_college(c) for f in ("nfl", "hoops", "mlb") for x in json.load(open(os.path.join(ROOT, "data", f + ".json"), encoding="utf-8"))["colleges"] for c in x.split("; ")}
    T = resolve({title(b) for b in bare if b})
    items({T[title(b)]["qid"] for b in bare if b})
    I = load("items.json")
    nfl = set(json.load(open(os.path.join(ROOT, "data", "nfl.json"), encoding="utf-8"))["teams"])
    big = {T[t]["title"] for w, ds in L["team"].items() for d, c in ds.items() for t in c
           if T[t]["qid"] and ((w == "nfl" and d in nfl) or any(MAJOR.match(x[1] or "") for x in I[T[t]["qid"]].get("league", [])))}
    boxes(big)
    # Former names often have their own article with no league on record (Seattle SuperSonics). Read the ones a franchise's history links to.
    B = load("boxes.json")
    old = {title(m.group(1)) for t in big for k in ("history", "folded", "franchise") for m in LINK.finditer(fields(B.get(t, "")).get(k, ""))}
    boxes({T[t]["title"] for t in old if t in T and T[t].get("qid") and not T[t].get("disambig")} | {T[t]["title"] for c in L["team"]["hoops"].values() for t in c if t in old and T[t].get("qid")})
    json.dump({"checked": datetime.date.today().isoformat()}, open(os.path.join(OUT, "checked.json"), "w"))
    print("done")

if __name__ == "__main__": main()
