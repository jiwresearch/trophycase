#!/usr/bin/env python3
"""Correct known wrong map pins in the wing files. Runs at the end of every build; safe to re-run.

Wikidata has "New York" the state as some athletes' birthplace, centred at 43, -75, and the builds read that as the city
"New York, NY". The baseball build then reused the point for everyone Lahman lists as born in New York City.
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (birthplace label, wrong pin) -> right pin. The right one is the pin the wings already use for "New York City, NY" (Wikidata Q60).
PINS = {("New York, NY", 43.0, -75.0): (40.713, -74.006)}
for w in ("nfl", "mlb", "hoops", "olympics", "nhl"):
    p = os.path.join(ROOT, "data", w + ".json")
    if not os.path.exists(p): continue
    d = json.load(open(p, encoding="utf-8")); n = 0
    for r in d["rows"]:
        to = PINS.get((d["born"][r[4]], r[6], r[7]))
        if to: r[6], r[7] = to; n += 1
    if n:
        with open(p, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{w}: {n} pins corrected")
