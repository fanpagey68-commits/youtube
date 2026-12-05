"""Hashtags appended to a story video's description (owner asked for them on 2026-12-05 to help discovery).
Only hashtags that really describe the video: YouTube removes misleading ones, and ignores all of them above 60."""
import json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
GENRE = {
    "bedtime":   {"en": "#BedtimeStories", "hi": "#सोनेकीकहानी", "mr": "#झोपेचीगोष्ट"},
    "mystery":   {"en": "#MysteryStory",   "hi": "#रहस्यकहानी",  "mr": "#रहस्यगोष्ट"},
    "adventure": {"en": "#AdventureStory", "hi": "#साहसकीकहानी", "mr": "#साहसकथा"},
    "moral":     {"en": "#MoralStories",   "hi": "#नैतिककहानी",  "mr": "#बोधकथा"},
}
BASE = {
    "en": ["#KidsStories", "#StoryTime", "#StoriesForKids", "#CartoonStory"],
    "hi": ["#HindiKahani", "#बच्चोंकीकहानी", "#HindiStories", "#KidsStories"],
    "mr": ["#MarathiGoshti", "#मराठीगोष्ट", "#लहानमुलांचीगोष्ट", "#MarathiStories"],
}


def base_slug(variant):
    return re.sub(r"(-short)?(-hi|-mr)?$", "", variant)


def genre(variant):
    """From the English base story's title (the first story has none: use its opening description sentence)."""
    d = json.load(open(os.path.join(ROOT, "stories", base_slug(variant) + ".json")))
    t = (d.get("yt_title") or d["description"].split(".")[0]).lower()
    if "bedtime" in t or "sleepy" in t:
        return "bedtime"
    if "mystery" in t:
        return "mystery"
    if "adventure" in t:
        return "adventure"
    return "moral"


def with_hashtags(description, variant):
    d = json.load(open(os.path.join(ROOT, "stories", variant + ".json")))
    lang, fmt = d.get("lang", "en"), d.get("format", "long")
    wanted = (["#Shorts"] if fmt == "short" else []) + [GENRE[genre(variant)][lang]] + BASE[lang]
    have = {h.lower() for h in re.findall(r"#[^\s#.,!?।]+", description)}
    new = [h for h in wanted if h.lower() not in have]
    return description.rstrip() + ("\n\n" + " ".join(new) if new else "")
