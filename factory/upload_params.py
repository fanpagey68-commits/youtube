"""Print the Windsor upload_video params for one built story.
   python3 -I upload_params.py <variant-slug> <public raw url>      e.g. tilly-turtle-and-the-journey-to-the-sea-short-hi
Paste the printed JSON as `params` of mcp__Windsor_ai__execute_action (connector youtube, action upload_video, account 146039)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hashtags import with_hashtags
d = json.load(open(os.path.join("/home/claude/factory/stories", sys.argv[1] + ".json")))
print(json.dumps(dict(video_url=sys.argv[2], title=d["yt_title"], description=with_hashtags(d["description"], sys.argv[1]), tags=d["tags"],
                      category_id="24", made_for_kids=True, privacy_status="public"), ensure_ascii=False))
