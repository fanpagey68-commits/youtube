"""Emit build-ready story JSONs for one story and one language.

  python3 -I compose_cli.py <slug> en        -> stories/<slug>-short.json              (needs "short" block in stories/<slug>.json)
  python3 -I compose_cli.py <slug> hi|mr     -> stories/<slug>-<lang>.json + stories/<slug>-short-<lang>.json
                                                (needs i18n/<slug>.<lang>.json = {"long": {...}, "short": {...}, "speed": 0.9})

Shorts reuse the art list base["short"]["art"] (4 scenes, one or two characters each, see README).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import emit_long, emit_short, ROOT

slug, lang = sys.argv[1], sys.argv[2]
base = json.load(open(os.path.join(ROOT, "stories", slug + ".json")))
sh = base["short"]
if lang == "en":
    tr = dict(sh)
    tr.pop("art")
    tr.setdefault("card_sub", "A story for kids")
    tr.setdefault("end_title", "The End")
    print(emit_short(slug, "en", tr, sh["art"]))
else:
    d = json.load(open(os.path.join(ROOT, "i18n", "%s.%s.json" % (slug, lang))))
    print(emit_long(slug, lang, d["long"], speed=d.get("speed")))
    print(emit_short(slug, lang, d["short"], sh["art"]))
