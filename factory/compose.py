"""Compose language / Shorts story JSONs from an English base story.

emit_long(slug, lang, tr)   -> stories/<slug>-<lang>.json  (art copied from stories/<slug>.json)
emit_short(slug, lang, tr, short_art)  -> stories/<slug>-short[-<lang>].json   (9:16, under 60 s)

tr = dict(title, yt_title, end_line, description, tags, card_sub, end_title, texts)
 texts: list (one per scene) of lists of sentences.  For shorts the number of scenes is len(short_art).
"""
import json, os

ROOT = "/home/claude/factory"
VOICE = {"en": "af_heart", "hi": "hf_alpha", "mr": "hf_alpha"}


def _load(slug):
    return json.load(open(os.path.join(ROOT, "stories", slug + ".json")))


def emit_long(slug, lang, tr, speed=None):
    base = _load(slug)
    assert len(tr["texts"]) == len(base["scenes"]), "scene count mismatch for %s/%s" % (slug, lang)
    story = dict(title=tr["title"], slug="%s-%s" % (slug, lang), yt_title=tr["yt_title"], lang=lang, format="long",
                 voice=VOICE[lang], speed=speed or base.get("speed", 0.9), end_line=tr["end_line"],
                 card_sub=tr["card_sub"], end_title=tr["end_title"], description=tr["description"], tags=tr["tags"],
                 scenes=[dict(art=b["art"], text=t) for b, t in zip(base["scenes"], tr["texts"])])
    out = os.path.join(ROOT, "stories", story["slug"] + ".json")
    json.dump(story, open(out, "w"), ensure_ascii=False, indent=1)
    return out


def emit_short(slug, lang, tr, short_art, speed=0.95):
    assert len(tr["texts"]) == len(short_art), "short scene count mismatch for %s/%s" % (slug, lang)
    suffix = "short" if lang == "en" else "short-" + lang
    story = dict(title=tr["title"], slug="%s-%s" % (slug, suffix), yt_title=tr["yt_title"], lang=lang, format="short",
                 voice=VOICE[lang], speed=speed, end_line=tr["end_line"], card_sub=tr["card_sub"], end_title=tr["end_title"],
                 description=tr["description"], tags=tr["tags"],
                 scenes=[dict(art=a, text=t) for a, t in zip(short_art, tr["texts"])])
    out = os.path.join(ROOT, "stories", story["slug"] + ".json")
    json.dump(story, open(out, "w"), ensure_ascii=False, indent=1)
    return out
