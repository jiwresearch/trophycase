"""Ids for data/model/, shared by every script that adds to ids.json."""
import json, os, re, unicodedata

def slug(s):
    s = unicodedata.normalize("NFKD", s.translate(str.maketrans({"–": "-", "—": "-", "ø": "o", "Ø": "O", "æ": "ae", "ß": "ss", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L", "ı": "i", "&": " and "}))).encode("ascii", "ignore").decode().lower()
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’.]", "", s))).strip("-") or "x"

class Register:
    """Hands out ids. An id, once written to ids.json, keeps its meaning for good."""
    def __init__(self, path, conflicts):
        self.conflicts = conflicts
        self.ids = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        for t in ("team", "college", "place", "league"): self.ids.setdefault(t, {})
        self.by = {t: {k: i for i, ks in d.items() for k in ks} for t, d in self.ids.items()}
    def get(self, table, keys, want):
        hits = sorted({self.by[table][k] for k in keys if k in self.by[table]})
        if len(hits) > 1:
            self.conflicts.append({"table": table, "ids": hits, "keys": sorted(keys), "why": "one record now answers to two ids; decide which to keep"})
        if hits: i = hits[0]
        else:
            i, n = want, 2
            while i in self.ids[table]: i = f"{want}-{n}"; n += 1
            self.ids[table][i] = []
        for k in keys:
            if k not in self.by[table]: self.by[table][k] = i; self.ids[table][i] = sorted(self.ids[table][i] + [k])
        return i
