"""The add-only person register: data/model/person.json. One entry per room id that has ever been published.

A room id, once in the register and on the site, is permanent: it is never removed and never given to anyone else. A build looks a person up
by an outside id first (nflverse gsis id, Pro Football Reference, Lahman, Basketball-Reference, Wikidata ...) and reuses the
room id it finds; a name it hasn't seen for him is added to his names, never a new id. A person the register doesn't know
gets a new id (the usual slug rules, avoiding every id in the register), which is then added.

Entry: {"wing" (nfl, mlb, hoops, nhl, olympics, or featured: a hand-made room in index.html, with its "sport"), "ids": {kind: value}, "names": [...], "added": date, "links": [room ids of the same person in other wings]}
"links" only records a match (a shared Wikidata id); no id is changed because of it.
"""
import datetime, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH = os.path.join(ROOT, "data", "model", "person.json")
# the outside ids a person can carry, strongest first: a lookup tries them in this order
KINDS = ("gsis", "nflverse_key", "pfr", "lahman", "baseball_reference", "retrosheet", "basketball_reference", "basketball_reference_wnba",
         "hockey_reference", "olympedia", "wikidata", "wikipedia")
# keys that identify a person on their own (a Wikipedia title can be renamed or shared, so it never decides a lookup)
LOOKUP = ("gsis", "nflverse_key", "pfr", "lahman", "baseball_reference", "retrosheet", "basketball_reference", "basketball_reference_wnba",
          "hockey_reference", "olympedia", "wikidata")


class Register:
    def __init__(self, path=PATH):
        self.path = path
        d = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"people": {}}
        self.doc = d
        self.people = d["people"]
        self.index = {}
        for rid, e in self.people.items():
            for k, v in e["ids"].items():
                if k in LOOKUP and v: self.index.setdefault((k, v), rid)
        self.added, self.renamed, self.reused = [], [], 0

    def all_ids(self): return set(self.people)

    def lookup(self, wing, ids):
        """-> the registered room id of the person with any of these outside ids in this wing, or None."""
        for k in LOOKUP:
            v = ids.get(k)
            rid = self.index.get((k, v)) if v else None
            if rid and self.people[rid]["wing"] == wing: return rid
        return None

    def note(self, rid, ids, name):
        """Record outside ids and a name for a registered room (adds only; never changes a value already there)."""
        e = self.people[rid]
        for k, v in ids.items():
            if v and k in KINDS and k not in e["ids"]:
                e["ids"][k] = v
                if k in LOOKUP: self.index.setdefault((k, v), rid)
        if name and name not in e["names"]: e["names"].append(name); self.renamed.append((rid, name))

    def add(self, rid, wing, ids, name):
        assert rid not in self.people, rid
        self.people[rid] = {"wing": wing, "ids": {}, "names": [], "added": datetime.date.today().isoformat(), "links": [], "pending": True}
        self.note(rid, ids, name); self.renamed = [x for x in self.renamed if x[0] != rid]; self.added.append(rid)

    def save(self):
        for e in self.people.values():
            e["ids"] = {k: e["ids"][k] for k in KINDS if k in e["ids"]}
        self.doc["people"] = {k: self.people[k] for k in sorted(self.people)}
        write(self.doc, self.path)


def write(doc, path):
    """One person per line, in id order, so a change to the register shows as a small difference in git."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("{\n")
        for k, v in doc.items():
            if k != "people": f.write(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")) + ",\n")
        f.write('"people":{\n')
        ks = sorted(doc["people"])
        for i, k in enumerate(ks):
            f.write(json.dumps(k, ensure_ascii=False) + ":" + json.dumps(doc["people"][k], ensure_ascii=False, separators=(",", ":"))
                    + ("," if i < len(ks) - 1 else "") + "\n")
        f.write("}}\n")


def assign(reg, wing, ids, name, base, y0, used):
    """The room id for one person in a build. used: ids this build has already given out (and the featured rooms).
    Reuses a registered id (unless another person in this build has it already); else makes a new one with the slug rules,
    avoiding every registered id, and registers it."""
    rid = reg.lookup(wing, ids)
    if rid and rid not in used:
        reg.note(rid, ids, name); reg.reused += 1
        return rid
    taken = used | reg.all_ids()
    rid = base
    if rid in taken:
        rid = f"{base}-{y0}"; n = 2
        while rid in taken: rid = f"{base}-{y0}-{n}"; n += 1
    reg.add(rid, wing, ids, name)
    return rid


def claim_all():
    """Register every room id now in a wing file or featured in index.html that the register doesn't have yet (the wings
    that don't look people up yet: their new ids still become permanent). Run at the end of each build."""
    import re
    reg = Register(); n = 0
    on_site = set()
    for w in ("nfl", "mlb", "hoops", "nhl", "olympics"):
        p = os.path.join(ROOT, "data", w + ".json")
        if os.path.exists(p): on_site |= {r[0] for r in json.load(open(p, encoding="utf-8"))["rows"]}
    # an id a build added that didn't reach the site (a Russia-born athlete exclude_russia removed, a room fix_rooms dropped)
    # was never published: it leaves the register; every other new id becomes permanent
    dropped = sorted(r for r, e in reg.people.items() if e.get("pending") and r not in on_site)
    for r in dropped: del reg.people[r]
    for e in reg.people.values(): e.pop("pending", None)
    for w in ("nfl", "mlb", "hoops", "nhl", "olympics"):
        p = os.path.join(ROOT, "data", w + ".json")
        if not os.path.exists(p): continue
        for r in json.load(open(p, encoding="utf-8"))["rows"]:
            if r[0] not in reg.people: reg.add(r[0], w, {}, r[1]); reg.people[r[0]].pop("pending"); n += 1
    html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    i = html.index("const A = [") + len("const A = ")
    for a in json.JSONDecoder().raw_decode(html[i:])[0]:
        if a["id"] not in reg.people:
            reg.add(a["id"], "featured", {}, a["name"]); reg.people[a["id"]]["sport"] = a.get("sport", ""); reg.people[a["id"]].pop("pending"); n += 1
    reg.save()
    print(f"person register: {n} new ids claimed, {len(dropped)} unpublished new ids let go {dropped[:10]}, {len(reg.people)} in all")


if __name__ == "__main__":
    claim_all()
