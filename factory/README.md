# Story-time video factory

Makes narrated, captioned, illustrated kids' story videos (1280x720, 30 fps, AAC) from a small JSON file,
then publishes them to YouTube as **private, made-for-kids** uploads for the channel owner to review.

## 1. Set up a fresh session (about 3 minutes)

```bash
# code
cp -r /home/claude/youtube/factory /home/claude/factory
# python packages (run python with -I afterwards)
pip install --break-system-packages -q kokoro-onnx soundfile numpy pillow
# voice model (needs read access to the public repo thewh1teagle/kokoro-onnx: call add_repo owner=thewh1teagle repo=kokoro-onnx access=read first)
mkdir -p /home/claude/models/kokoro && cd /home/claude/models/kokoro
curl -sSL --fail -o voices-v1.0.bin   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
curl -sSL --fail -o kokoro-v1.0.int8.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
```

`gh release download` does not work in these sessions (GraphQL is blocked); use the curl lines above.
Check `ffmpeg -version` works; fonts used are Poppins (already on the image).

## 2. Write stories

One JSON per story in `/home/claude/factory/stories/<slug>.json` (see `stories/*.json` for examples):

```json
{
 "title": "Shown on the title card",
 "slug": "kebab-case-file-name",
 "yt_title": "<= 100 chars, e.g. 'Title | Bedtime Story for Kids'",
 "voice": "af_heart", "speed": 0.9,
 "end_line": "Shown on the end card",
 "description": "YouTube description",
 "tags": ["..."],
 "scenes": [
   {"art": {"sky": "day", "set": ["trees","flowers"], "chars": [["bunny", 0.4, "happy", 1.0]]},
    "text": ["One sentence per array item.", "Keep each under about 120 characters."]}
 ]
}
```

* `sky`: day, dusk, dawn, night, rainy. For `night`, add `"stars": false` to show a dark, starless sky.
* `set` props: clouds, pines, trees, house, fence, pond, path, mushrooms, flowers, puddles, acorns, leaves, autumn, sea, rainbow, fireflies, rain.
* `chars`: `[kind, x_fraction_0_to_1, mood, scale]`; kinds: bunny, bear, owl, fox, mouse, turtle; moods: happy, sleepy, surprised, sad.
  At most three characters per scene, spaced at least 0.22 apart.
* Voices: af_heart (default), af_bella, bf_emma. Slower `speed` (0.85) for bedtime, 0.92 for adventures.
* Bedtime stories for little ones: 5-6 scenes, 250-330 words. Adventure/mystery stories for bigger kids: 6-7 scenes, 400-550 words.
* Every story must be **original**: no existing books, shows, songs or characters. Keep it gentle and kind, with a small lesson or a cozy ending.
  Vary characters, settings, titles and plots from earlier stories; check `titles.txt` and do not repeat a title or plot.
* `python3 -I -c "import json;json.load(open('stories/X.json'))"` to check JSON is valid before building.

## 3. Build

```bash
cd /home/claude/factory && ./run_batch.sh slug1 slug2 ...   # run in the background (nohup ... &) and poll; each story takes ~5-8 minutes
```

Output: `/home/claude/out/<slug>/<slug>.mp4`. Text-to-speech is the slow part (about 1.7x slower than real time, two CPU cores).

Check each file before publishing: `ffprobe` shows 1280x720 h264 + aac and sensible duration; `ffmpeg -i f.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -n 11`
shows integrated loudness near -16 LUFS (use tail, never print the whole log); extract 2 frames and look at them (captions at the top, characters fully visible).

## 4. Publish

1. Copy each mp4 to `/home/claude/youtube/videos/<YYYY-MM-DD>/<slug>.mp4` and add a line to `titles.txt`, then commit and push to `main`
   (`git -c push.negotiate=true push`; a "push negotiation failed" warning is harmless). Release creation is blocked in these sessions, so files are hosted as committed files.
   Call `add_repo` (owner fanpagey68-commits, repo youtube, access push) first, then clone with `git clone --depth 1`.
2. The public URL is `https://raw.githubusercontent.com/fanpagey68-commits/youtube/main/videos/<YYYY-MM-DD>/<slug>.mp4`. Check it returns HTTP 200 with the right content-length.
3. Upload with the Windsor.ai connector: `execute_action`, connector `youtube`, action `upload_video`, account `146039` (fanpagey68@gmail.com), params:
   `video_url`, `title` (= yt_title), `description`, `tags`, `category_id` "24", **`made_for_kids`: true, `privacy_status`: "private"** (never public unless the owner says so in chat).
4. Record the returned video id next to the title in `titles.txt` and push again.

## 5. Report

Tell the owner (SendUserMessage) how many videos were uploaded, with titles and YouTube links, and anything that failed. Do not retry policy denials.
