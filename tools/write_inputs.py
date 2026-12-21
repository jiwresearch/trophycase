#!/usr/bin/env python3
"""Write data/model/inputs.json: every file the wing builds read, with its source, the date it was fetched (the file's
modification time), its size and its sha256, and every input a build can use that is missing.

  python3 tools/write_inputs.py [--trace READS.txt]

--trace takes a list of paths a full build opened (one per line, as recorded by a read-tracing run of build_nfl, build_mlb,
build_hoops, build_nhl and build_olympics). Without it the file list already in inputs.json is checked again.
Files inside the repo (data/, index.html, tools/) are listed with source "repo" and no hash: git keeps them.
"""
import datetime, glob, hashlib, re, importlib.util, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "data", "model", "inputs.json")
NFLVERSE = "https://github.com/nflverse/nflverse-data/releases"
SOURCES = [   # (path prefix under data-raw/, source, how it is fetched)
    ("sr/", f"{NFLVERSE}/tag/rosters", "download roster_<season>.csv"),
    ("weekly/", f"{NFLVERSE}/tag/weekly_rosters", "download roster_weekly_<season>.csv"),
    ("players.csv", f"{NFLVERSE}/tag/players", "download players.csv"),
    ("lahman/", "https://sabr.org/lahman-database/ (Lahman Baseball Database, CC BY-SA 3.0)", "download the CSV release"),
    ("geo/us_cities.csv", "https://github.com/kelvins/US-Cities-Database", "download"),
    ("wd_bio.json", "https://query.wikidata.org/ (Wikidata, CC0)", "tools/fetch_wikidata.py"),
    ("wd_awards.json", "https://query.wikidata.org/ (Wikidata, CC0)", "tools/fetch_wikidata.py"),
    ("wd_hof.json", "https://query.wikidata.org/ (Wikidata, CC0)", "tools/fetch_hof.py"),
    ("wiki_infobox.jsonl.gz", "https://en.wikipedia.org/ (Wikipedia, CC BY-SA 4.0)", "tools/fetch_wiki.py"),
    ("award_pages.jsonl.gz", "https://en.wikipedia.org/ (Wikipedia, CC BY-SA 4.0)", "tools/fetch_pages.py"),
    ("hoops/", "https://en.wikipedia.org/ and https://query.wikidata.org/", "tools/fetch_hoops.py"),
    ("nhl/", "https://en.wikipedia.org/ and https://query.wikidata.org/", "tools/fetch_nhl.py"),
    ("olympics/list_", "https://en.wikipedia.org/ (Olympic medalist lists)", "tools/fetch_olympic_lists.py"),
    ("olympics/", "https://en.wikipedia.org/ and https://query.wikidata.org/", "tools/fetch_olympics.py"),
    ("entities/", "https://query.wikidata.org/ and https://en.wikipedia.org/", "tools/fetch_entities.py"),
    ("soccer/", "https://en.wikipedia.org/ and https://query.wikidata.org/", "tools/fetch_soccer.py"),
]
# inputs a build uses when present and does without otherwise (what it loses)
OPTIONAL = [
    ("data-raw/geo/us_cities.csv", "build_mlb", "https://github.com/kelvins/US-Cities-Database", "US birthplaces get no map pin"),
    ("data-raw/lahman/Schools.csv", "build_mlb", "https://sabr.org/lahman-database/", "college names (all but the West Virginia fallback)"),
    ("data-raw/lahman/Pitching.csv", "build_mlb", "https://sabr.org/lahman-database/", "pitchers' career stats"),
    ("python:geonamescache", "build_mlb", "https://pypi.org/project/geonamescache/", "birthplaces outside the US get no map pin"),
]

def source(rel):
    for pre, src, how in SOURCES:
        if rel.startswith(pre): return src, how
    return "unknown", ""

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def main():
    if "--trace" in sys.argv:
        tr = sys.argv[sys.argv.index("--trace") + 1]
        paths = sorted({l.strip() for l in open(tr) if l.strip()})
        rels = set()
        for p in paths:
            for base in (ROOT, os.path.expanduser("~/code/tc-rebuild")):        # a trace from the rebuild copy maps onto this repo
                if p.startswith(base + os.sep): rels.add(os.path.relpath(p, base)); break
        rels = sorted(r for r in rels if not r.startswith(("tools/", ".git")) and not r.endswith(".pyc"))
        # a wing's room shards are its own output, re-read by the fix scripts at the end of a build: one line per folder
        rels = sorted({re.sub(r"^(data/(?:[a-z]+-)?rooms)/\d+\.json$", r"\1/<0-255>.json", r) for r in rels})
    else:
        old = json.load(open(OUT, encoding="utf-8"))
        rels = sorted([f["path"] for f in old["files"]] + [f["path"] for f in old["repo_files"]])
    files, repo = [], []
    for rel in rels:
        p = os.path.join(ROOT, rel)
        if not rel.startswith("data-raw/"):
            repo.append({"path": rel, "source": "repo"}); continue
        if not os.path.isfile(p): files.append({"path": rel, "missing": True}); continue
        src, how = source(rel[len("data-raw/"):])
        files.append({"path": rel, "source": src, "fetched_by": how,
                      "fetched": datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds"),
                      "bytes": os.path.getsize(p), "sha256": sha(p)})
    missing = []
    for what, by, src, loses in OPTIONAL:
        have = importlib.util.find_spec(what[7:]) is not None if what.startswith("python:") else os.path.exists(os.path.join(ROOT, what))
        if not have: missing.append({"input": what, "used_by": by, "source": src, "without_it": loses})
    doc = {"written": datetime.date.today().isoformat(),
           "note": "every file the wing builds (build_nfl, build_mlb, build_hoops, build_nhl, build_olympics and the scripts they run) "
                   "read, as recorded by a full build; fetched is the file's modification time. data-raw/ is not in git: this is the "
                   "record of what a build used. missing: inputs the builds use when present and do without otherwise",
           "files": files, "repo_files": repo, "missing": missing}
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{OUT}: {len(files)} raw files ({sum(f.get('bytes', 0) for f in files):,} bytes), {len(repo)} repo files, missing: {[m['input'] for m in missing]}")

if __name__ == "__main__": main()
