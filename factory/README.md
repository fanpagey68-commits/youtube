# Story-time video factory

Makes narrated, captioned, illustrated kids' story videos from small JSON files and publishes them to YouTube
(channel owner: fanpagey68@gmail.com, Windsor.ai YouTube account id `146039`).

Every story ships in **3 languages** (English `en`, Hindi `hi`, Marathi `mr`) and **2 formats**:

| format | size | length | slug |
|---|---|---|---|
| long | 1280x720, 30 fps | 2-5 min | `<slug>` (en), `<slug>-hi`, `<slug>-mr` |
| short (YouTube Shorts) | 720x1280, 30 fps | under 60 s | `<slug>-short`, `<slug>-short-hi`, `<slug>-short-mr` |

All uploads are **public** and **made for kids** (the owner asked for public on 2026-12-03).

## YouTube's daily upload cap (important)

On 2026-12-03 YouTube answered the 10th upload within a day with `HTTP 400 The user has exceeded the number of videos they may upload`.
This is YouTube's own per-channel 24-hour cap for an unverified channel (not Windsor's API quota). Its size is not published, it rolls over
24 hours, and phone verification (YouTube Studio > Settings > Channel > Feature eligibility > Verify phone number, only the owner can do it)
raises it. Rules that follow from this:
* **Never retry** after that error and never try to get around it. Stop uploading, leave the rest in the queue, say so in the report.
* Rendering is cheap compared with wasted effort, so uploads and production are decoupled by a queue (`queue.txt`, below).
* New videos are only produced while fewer than 10 videos are waiting in the queue.

### A second limit: Windsor's own upload capacity

On 2026-12-05 (02:41 Asia/Calcutta) the first upload of the run was refused with
`Windsor's daily YouTube upload capacity is used up. It resets at midnight Pacific Time.`
This is a different limit from the channel cap above, and phone verification is not expected to change it. Treat it the same way:
stop uploading, no retry in that run, no other upload route, leave the queue as it is and report it.
Midnight Pacific is 13:30 Asia/Calcutta in winter (12:30 during US daylight time), so a morning run in India falls late in Windsor's day.
Uploads worked at about 22:05 Asia/Calcutta the same day. If morning runs keep getting this error, tell the owner and suggest about 14:00.
It happened again on 2026-12-06 (07:44 Asia/Calcutta): the first upload was refused, and reading channel data (`get_data`) failed too with
`The daily YouTube API quota of Windsor.ai is used up`. The owner was told and a run at about 14:00 was suggested (the schedule is theirs to change).
Third morning in a row on 2026-12-07 (07:44 Asia/Calcutta = 18:14 Pacific the day before): the first upload was refused again with the same
"daily YouTube upload capacity is used up" message. Nothing was uploaded, the queue (18 videos) was left untouched and no new stories were made.
Every run at 07:43 IST lands about 6 hours before Windsor's day resets (13:30 IST), so a run at about 14:00 IST is the practical fix.

**Root cause found on 2026-12-08 (owner was live):** after the reset, the first upload worked and the next two were refused with
`You reached the daily YouTube upload limit for this team: 1 upload a day. 0 uploads remain today. The count resets at midnight Pacific Time.`
Windsor's connector account (`get_current_user`) is on the **Trial** plan (`is_paid: false`), and that plan allows **1 YouTube upload a day**
(on 2026-12-03/04/05 the limit was evidently higher, e.g. 10 uploads, so it was tightened since). So until the owner upgrades the Windsor plan
(`get_subscription_url` gives the link; only the owner can pay) a run can upload exactly one video, and only if it runs after 13:30 IST
(midnight Pacific), otherwise the day's single upload was already used or the run is refused. With 1/day, 17 queued videos = 17 days: do not produce new stories while queued videos exist.
Fourth refused morning run on 2026-12-08 (07:44 Asia/Calcutta = 02:14 UTC = 18:14 Pacific on 7 Dec): the first upload (pip-and-the-sleepy-stars-short) was refused
with the "1 upload a day. 0 uploads remain today" message. Nothing was uploaded, one attempt only, the queue (17 videos) is unchanged, no new stories were made.
A run after 13:30 IST (08:00 UTC) is the only one that can use the next day's single upload.
Run order for a 1-upload day: take the first queue line, upload it, log it, and stop at the first "1 upload a day" error without retrying.
On 2026-12-09 (07:43 Asia/Calcutta = 02:13 UTC) the first upload worked (pip-and-the-sleepy-stars-short, id qKivXQoAaiA) and the second (pip-and-the-sleepy-stars-hi)
was refused with the same "1 upload a day. 0 uploads remain today" message (it now also says "Paid plans allow up to 100 YouTube uploads a day"). One attempt, no retry.
Queue now 16 videos, so no new stories were made. A morning run therefore can still get one upload through; it is not always refused.
On 2026-12-10 (07:44 Asia/Calcutta): one upload worked (pip-and-the-sleepy-stars-hi, id H9a3XqmHBYs), the second was refused with "1 upload a day"; no retry, 15 queued.
So one daily 07:43 run does get one video through, because consecutive morning runs fall in different Pacific days (unless something else uploaded after 13:30 IST
the day before). Changing the run time would not raise the number of uploads; only the Windsor plan changes that. This replaces the 14:00 suggestion above.

On 2026-12-11 (07:44 Asia/Calcutta): one upload worked (pip-and-the-sleepy-stars-short-hi, id lDgVCYPsBKI), the second (pip-and-the-sleepy-stars-mr) was refused
with "1 upload a day"; no retry, 14 queued, plan still Trial. Nothing was rendered, so packages and voice models were not set up. This session had no `add_repo` tool,
which section 1 uses before the kokoro-onnx download: if a producing run (queue below 10, about 2026-12-16 at 1 upload a day) cannot get the models, tell the owner.

On 2026-12-12 (Saturday): one upload worked (pip-and-the-sleepy-stars-mr, id dwCCrsxEESI), the second (pip-and-the-sleepy-stars-short-mr) was refused with "1 upload a day"; no retry,
13 queued, plan still Trial. The raw URLs on the stage-* branches still return 200. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed this run either;
`/home/claude/youtube` was already cloned at session start and `add_repo` was again not available (the repo was reachable anyway). Producing runs resume at fewer than 10 queued (about 2026-12-16).

On 2026-12-13 (Sunday): one upload worked (pip-and-the-sleepy-stars-short-mr, id yTVeGJlaaPM), the second (hattie-hedgehog-and-the-night-time-noises) was refused with "1 upload a day";
no retry, 12 queued, plan still Trial. Nothing was rendered (queue >= 10), but section 1 was run as a dry check: pip packages install, both Kokoro model files download fine with curl
(no `add_repo` needed here; `/home/claude/youtube` is already cloned at session start), and all 12 queued raw URLs on the stage-* branches return 200. A producing run is due at fewer than 10 queued (about 2026-12-15).

On 2026-12-14 (Monday): one upload worked (hattie-hedgehog-and-the-night-time-noises, en long, id Aq-22IXx1cA), the second (hattie-hedgehog-and-the-night-time-noises-short) was refused with
"1 upload a day"; no retry, 11 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start
and `add_repo` was again not available. The first queued raw URL returned 200. Expected: 2026-12-15 upload leaves 10 queued (no production); the 2026-12-16 run uploads one, leaves 9 and should produce 2 new stories.

On 2026-12-15 (Tuesday, 07:43 Asia/Calcutta): one upload worked (hattie-hedgehog-and-the-night-time-noises-short, en Short, id nz6QHr78irQ), the second (hattie-hedgehog-and-the-night-time-noises-hi) was refused with "1 upload a day"; no retry, 10 queued, plan still Trial. Nothing was rendered (queue is not below 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. `upload_params.py` reads `/home/claude/factory/stories`, so `cp -r factory /home/claude/factory` is needed even on upload-only runs. Expected: the 2026-12-16 run uploads one, leaves 9 and should produce 2 new stories.

On 2026-12-16 (Wednesday, 07:43 Asia/Calcutta): one upload worked (hattie-hedgehog-and-the-night-time-noises-hi, id 9Fl2KhsHVLA), the second (hattie-hedgehog-and-the-night-time-noises-short-hi) was refused with "1 upload a day"; no retry, 9 queued, plan still Trial. The queue was below 10, so two stories were produced
(ruru-squirrel-and-the-first-snow, gopi-the-goat-and-the-runaway-kite; 12 videos on branch stage-20261216-0830), leaving 21 queued. Section 1 worked without `add_repo` (packages and both Kokoro files). Rendering 12 videos took about 40 minutes.
Expected: one upload a day, so the queue is next below 10 around 2026-12-28.
On 2026-12-17 (Thursday, 07:43 Asia/Calcutta): one upload worked (hattie-hedgehog-and-the-night-time-noises-short-hi, id ws9uMb_IT6o), the second (hattie-hedgehog-and-the-night-time-noises-mr) was refused with "1 upload a day"; no retry, 20 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed.
On 2026-12-18 (Friday, 07:43 Asia/Calcutta): one upload worked (hattie-hedgehog-and-the-night-time-noises-mr, Marathi long, id XGksMDbbw3g), the second (hattie-hedgehog-and-the-night-time-noises-short-mr) was refused with "1 upload a day"; no retry, 19 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned (detached HEAD, `git checkout main` works) and `add_repo` was again not available.
On 2026-12-19 (Saturday, 07:43 Asia/Calcutta): one upload worked (hattie-hedgehog-and-the-night-time-noises-short-mr, Marathi Short, id k_gMQIqZ_kg), the second (the-mystery-of-the-painted-pebbles) was refused with "1 upload a day"; no retry, 18 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. The hattie-hedgehog story is now fully uploaded (6 of 6); the painted-pebbles story is next.

## Daily plan (one scheduled task, 07:43 Asia/Calcutta; the owner asked for mornings around 8 AM on 2026-12-05)

Each run is a fresh cloud session: nothing from earlier sessions exists except this repo. Always set up (section 1) and `git pull` first.

1. **Upload from the queue first** (`queue.txt`, oldest first, one upload at a time). Stop at the first YouTube cap error.
2. Count what is still queued. If 10 or more videos are queued, skip steps 3-5 and report.
3. Otherwise write **2 new original English stories** (one bedtime story for little ones, one adventure/mystery for bigger kids). Raise to 6 per day
   only if the owner says the channel is verified / the cap is higher.
4. For each new story: Hindi and Marathi translations (`i18n/<slug>.hi.json`, `.mr.json`), then build all 6 variants
   (en long, en short, hi long, hi short, mr long, mr short). Catch up any older story in `stories/` that lacks a `hi`/`mr` translation file only when nothing new is planned.
5. Stage the videos on a staging branch, append them to `queue.txt`, upload as many as the cap allows, log them in `titles.txt`, push, report.

Session time budget: about 1 hour of rendering for 2 stories (12 videos). A story run: 6 long videos about 5 min each, shorts about 1.5 min.

## Queue: `queue.txt`

One line per built-but-not-yet-uploaded video: `variant-slug | story slug | lang | format | raw video url`.
Raw URL = `https://raw.githubusercontent.com/fanpagey68-commits/youtube/<staging branch>/videos/<folder>/<variant-slug>.mp4`.
After a successful upload remove its line from `queue.txt` and add `date | story | lang | format | video id` to `titles.txt`.
Get the upload params with `python3 -I upload_params.py <variant-slug> <raw url>`.

## 1. Set up a fresh session (about 3 minutes)

```bash
git clone --depth 1 https://github.com/fanpagey68-commits/youtube /home/claude/youtube   # call add_repo (owner fanpagey68-commits, repo youtube, access push) first
cp -r /home/claude/youtube/factory /home/claude/factory
pip install --break-system-packages -q kokoro-onnx soundfile numpy pillow
# voice model (call add_repo owner=thewh1teagle repo=kokoro-onnx access=read first)
mkdir -p /home/claude/models/kokoro && cd /home/claude/models/kokoro
curl -sSL --fail -o voices-v1.0.bin       https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
curl -sSL --fail -o kokoro-v1.0.int8.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
```

`gh release download` does not work (GraphQL is blocked); use curl. Check `ffmpeg -version`. Fonts: Poppins Bold/Medium
(already on the image) include Devanagari, so Hindi/Marathi captions render with them. Run python with `-I`.
`pip` needs `--break-system-packages`.

## 2. Stories

### English base story: `stories/<slug>.json`
```json
{
 "title": "Shown on the title card", "slug": "kebab-case", "yt_title": "<= 100 chars | Bedtime Story for Kids",
 "voice": "af_heart", "speed": 0.9, "end_line": "Shown on the end card",
 "description": "YouTube description", "tags": ["..."],
 "scenes": [
  {"art": {"sky": "day", "set": ["trees","flowers"], "chars": [["bunny", 0.4, "happy", 1.0]]},
   "text": ["One sentence per array item.", "Keep each under about 120 characters."]}
 ],
 "short": {
  "title": "...", "yt_title": "<= 100 chars incl. #Shorts", "end_line": "...", "card_sub": "A bedtime story", "end_title": "The End",
  "description": "2-3 lines, must contain #Shorts", "tags": ["shorts", "..."],
  "art": [ 4 scene art objects for the vertical format ],
  "texts": [ 4 lists of 1-2 sentences ]
 }
}
```
* `sky`: day, dusk, dawn, night, rainy. `night` + `"stars": false` = dark starless sky.
* `set` props: clouds, pines, trees, house, fence, pond, path, mushrooms, flowers, puddles, acorns, leaves, autumn, sea, rainbow, fireflies, rain, pebbles.
* `chars`: `[kind, x_fraction, mood, scale]`; kinds bunny, bear, owl, fox, mouse, turtle, hedgehog, frog, duck, cat; moods happy, sleepy, surprised, sad. Max 3 per scene (long format), spaced >= 0.22 apart.
* Added 2026-12-16 (see the two new stories for examples). Kinds: squirrel, goat, monkey, sparrow. Sky `winter`. `set`: snow (snowy ground and tree caps),
  snowfall, hollow (indoor tree-hollow bedroom), stream, wind. Extra art keys: `kite` {x, y, s, tail "bows"/"grass"/"none", string [x, y], tilt},
  `bows` [[x, y, s]], `nest` [x, y, s], `bigtree` {x, branch_y}, `stones` [x], `focus` (moves the Shorts crop, for wide tails or kites).
  A 5th value in a `chars` entry sets its ground height (e.g. 606 to sit on the bigtree branch).
* English voice af_heart (alternatives af_bella, bf_emma). `speed` 0.85-0.9 bedtime, 0.92 adventures.
* Bedtime stories: 5-6 scenes, 250-330 words. Adventures/mysteries: 6-7 scenes, 400-550 words.
* Every story must be **original** (no existing books, shows, songs, characters), gentle and kind, with a small lesson or cozy ending.
  Check `titles.txt` and do not repeat a title, plot or character pairing too closely.
* **Short art rules** (portrait crop is only the centre ~half of the landscape picture): scene 1 and last scene = ONE character at
  x=0.5, scale 1.1; middle scenes = TWO characters at x=0.435 and x=0.565, scale 0.8. Never three. Short text = about 110-130 words total
  so the video stays under 60 s (build.py prints "SHORT over 60s!" otherwise: shorten the text).
  Hindi/Marathi Shorts run 10-20% longer than English ones with the same story, so keep their 4 scenes to about 7-8 short sentences in total; three of the first set had to be trimmed and re-rendered.

### Hindi / Marathi: `i18n/<slug>.<lang>.json`
```json
{"speed": 0.9,
 "long":  {"title","yt_title","end_line","description","tags","card_sub","end_title","texts": [[sentences of scene 1], ...]},
 "short": {"title","yt_title","end_line","description","tags","card_sub","end_title","texts": [[...],[...],[...],[...]]}}
```
`long.texts` must have exactly as many scenes as the English story (and sentence lists may differ in count). `short.texts` has 4 scenes.
See `i18n/benny-bear-and-the-rainy-day.hi.json` for a complete example. Rules:
* Write natural, simple, child-friendly language, not a word-for-word translation. Keep character names (Benny, Mina...) transliterated into Devanagari.
  Hindi: use correct gender for the character (e.g. fox Freddy is feminine in the existing Hindi: लोमड़ी). Keep gender consistent with the existing files for recurring characters.
  Marathi: उंदरीण, कासवीण, कोल्हा, अस्वल, घुबड, ससा are what the existing files use.
* yt_title ends like `... | बच्चों की कहानी | Hindi Kahani` or `... | लहान मुलांची गोष्ट | Marathi Goshti`; Shorts titles end with ` #Shorts`.
* `card_sub`: hi "बच्चों की कहानी" / "सोने की कहानी"; mr "लहान मुलांची गोष्ट" / "झोपेची गोष्ट"; `end_title`: "समाप्त".
* Descriptions: Hindi/Marathi text plus the line saying it is an original story narrated with a computer-generated voice.
* Marathi is read by the Hindi-trained voice (`hf_alpha`); that is accepted. Avoid long English words inside Hindi/Marathi sentences, the voice mispronounces them.
  Spell out digits as words.
* Voices: en af_heart, hi hf_alpha, mr hf_alpha. Speed 0.86-0.92 for hi/mr (slower for bedtime).

Then generate build files:
```bash
cd /home/claude/factory
python3 -I compose_cli.py <slug> en       # English Short  -> stories/<slug>-short.json
python3 -I compose_cli.py <slug> hi       # stories/<slug>-hi.json and stories/<slug>-short-hi.json
python3 -I compose_cli.py <slug> mr
```
(compose_cli reuses the English art, so scene counts must match; it asserts this.)

## 3. Build

```bash
cd /home/claude/factory
nohup ./run_batch.sh slugA slugA-short slugB slugB-short ... > /home/claude/out/batch.log 2>&1 &    # then poll with tail -3
```
Output: `/home/claude/out/<slug>/<slug>.mp4`. Two CPU cores: a long video takes about 4-8 minutes, a Short about 1.5 minutes.
Never run two builds at once. Keep polling with short sleeps; always `tail`, never print whole logs.

Check each file before publishing:
* `ffprobe`: long = 1280x720 h264 + aac; short = 720x1280, duration under 60 s (YouTube Shorts requirement).
* Loudness near -16 LUFS: `ffmpeg -nostats -i f.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -n 11 | grep -E "^\s+(I|Peak):"`
* Extract 2 frames (`ffmpeg -ss 3 -i f.mp4 -frames:v 1 f.png`) and look at them: captions at the top, characters fully visible
  (no cropped characters in Shorts), Devanagari captions drawn properly (no empty boxes).

## 4. Publish (public, made for kids)

Hosting: the Windsor upload needs a public URL (<= 100 MB). Videos are committed to a **staging branch** `stage-<YYYYMMDD>-<HHMM>` (the name must be unique per push; force-push is blocked) (not `main`, so `main` stays small),
and the raw URL is used:

```bash
cd /home/claude/youtube
git checkout -q -B stage-<YYYYMMDD>-<HHMM> main
mkdir -p videos/<YYYYMMDD> && cp /home/claude/out/<slug>/<slug>.mp4 ... videos/<YYYYMMDD>/
git add videos && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -m "Stage videos for upload" && git -c push.negotiate=true push origin stage-<YYYYMMDD>-<HHMM>
curl -sSI https://raw.githubusercontent.com/fanpagey68-commits/youtube/stage-<YYYYMMDD>-<HHMM>/videos/<YYYYMMDD>/<slug>.mp4 | grep -E "^HTTP/2|content-length"   # expect 200 and the file size
```
A "push negotiation failed" warning is harmless. Releases, force-pushes and branch deletion are blocked in these sessions, so staging branches stay
(the owner can delete old `stage-*` branches in GitHub to free space). Then go back to `git checkout main`.
Do not commit mp4 files to `main`.

Upload with the Windsor.ai connector (`mcp__Windsor_ai__execute_action`, load with ToolSearch first): connector `youtube`, action `upload_video`, account `146039`,
params from `python3 -I upload_params.py <variant-slug> <raw url>`: `video_url`, `title` (= `yt_title` of that story JSON), `description`, `tags`, `category_id` "24",
**`made_for_kids`: true, `privacy_status`: "public"**. Shorts descriptions contain `#Shorts`. Upload one video per call (parallel calls are fine until the cap is hit).
On the cap error stop (see above). To fix a video afterwards use `update_video_details` (video_id, privacy_status, title...).

Hashtags (owner asked on 2026-12-05, to help discovery): `upload_params.py` appends them to the description automatically
(`hashtags.py`: genre + language set, `#Shorts` for Shorts). Genre comes from the English `yt_title`, so include
"Bedtime", "Mystery" or "Adventure" there when it applies. Keep hashtags truthful and few.

Record every returned video id in `titles.txt`, drop uploaded lines from `queue.txt`, and push `main` with the new story/i18n files:
```bash
cd /home/claude/youtube && git checkout -q main && git pull -q --rebase && cp -r /home/claude/factory/stories /home/claude/factory/i18n factory/ && cp /home/claude/factory/*.py /home/claude/factory/*.sh /home/claude/factory/README.md factory/
# edit factory/titles.txt and factory/queue.txt, then:
git add factory && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -m "Add stories and upload log" && git -c push.negotiate=true push origin main
```

`titles.txt`: one line per uploaded video: `date | story slug | lang | long/short | youtube id`. The English step reads it (and `stories/*.json` titles) so it never repeats a title.

## 5. Report

Tell the owner (SendUserMessage) how many videos were uploaded per language, with titles and YouTube links, and anything that failed.
Do not retry policy denials. If something fails, fix it, or report it, and carry on with the rest.

## Known risks / notes
* YouTube may treat very repetitive, mass-produced videos as low-value; keep stories, characters and art varied.
* Marathi uses a Hindi-trained voice, so pronunciation is good but not perfect; the owner should listen to a few.
* Sessions are not persistent: models, packages, `/home/claude/out` vanish between runs. Only the repo survives.
On 2026-12-20 (Sunday, 07:43 Asia/Calcutta): one upload worked (the-mystery-of-the-painted-pebbles, en long, id My4nHb-G4wk), the second (the-mystery-of-the-painted-pebbles-short) was refused with "1 upload a day"; no retry, 17 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start (detached HEAD, `git checkout main` works) and `add_repo` was again not available. Queue is next below 10 around 2026-12-28.
On 2026-12-21 (Monday, 07:43 Asia/Calcutta): one upload worked (the-mystery-of-the-painted-pebbles-short, en Short, id rB6Y3yxO0T8), the second (the-mystery-of-the-painted-pebbles-hi) was refused with "1 upload a day"; no retry, 16 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed. Always run `upload_params.py` and read its output BEFORE calling `upload_video`, and pass those values unchanged: today the refused second call was sent with a hand-typed title and description (nothing was published).
On 2026-12-22 (Tuesday, 07:43 Asia/Calcutta): one upload worked (the-mystery-of-the-painted-pebbles-hi, Hindi long, id 9kGonzNT5xI), the second (the-mystery-of-the-painted-pebbles-short-hi) was refused with "1 upload a day"; no retry, 15 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. Both raw URLs returned 200 and the params came straight from `upload_params.py`, unchanged. Queue is next below 10 around 2026-12-28 (one upload a day: the 2026-12-28 run uploads one and leaves 9 queued, so production resumes then).
On 2026-12-23 (Wednesday, 07:43 Asia/Calcutta): one upload worked (the-mystery-of-the-painted-pebbles-short-hi, Hindi Short, id 9_wT58Ygdb0), the second (the-mystery-of-the-painted-pebbles-mr) was refused with "1 upload a day"; no retry, 14 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. Both raw URLs returned 200 and the params came straight from `upload_params.py`, unchanged. Queue is next below 10 around 2026-12-28 (the 2026-12-28 run uploads one and leaves 9 queued, so production resumes then).
On 2026-12-24 (Thursday, 07:43 Asia/Calcutta): one upload worked (the-mystery-of-the-painted-pebbles-mr, Marathi long, id qaJSRwt4x1g), the second (the-mystery-of-the-painted-pebbles-short-mr) was refused with "1 upload a day"; no retry, 13 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start (detached HEAD, `git checkout main` works) and `add_repo` was again not available. Both raw URLs returned 200 and the params came straight from `upload_params.py`, unchanged. The painted-pebbles story now has 5 of 6 variants uploaded; its Marathi Short is next. Queue is next below 10 around 2026-12-28 (13 queued now; at one upload a day it is 12 after the 12-25 run, 11 after 12-26, 10 after 12-27 and 9 after 12-28, so production resumes on the 2026-12-28 run).
On 2026-12-25 (Friday, 07:43 Asia/Calcutta): one upload worked (the-mystery-of-the-painted-pebbles-short-mr, Marathi Short, id hROo5lLnrBs), the second (ruru-squirrel-and-the-first-snow) was refused with "1 upload a day"; no retry, 12 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. Both raw URLs returned 200 and the params came straight from `upload_params.py`, unchanged. The painted-pebbles story is now fully uploaded (6 of 6); ruru-squirrel-and-the-first-snow is next. Queue is next below 10 around 2026-12-28 (11 after the 12-26 run, 10 after 12-27, 9 after 12-28, so production resumes on the 2026-12-28 run).
On 2026-12-26 (Saturday, 07:43 Asia/Calcutta): one upload worked (ruru-squirrel-and-the-first-snow, en long, id QEehaU-vPnM), the second (ruru-squirrel-and-the-first-snow-short) was refused with "1 upload a day"; no retry, 11 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start (detached HEAD, `git checkout main` works) and `add_repo` was again not available. Both raw URLs returned 200 and the params came straight from `upload_params.py`, unchanged. ruru-squirrel-and-the-first-snow has 1 of 6 variants uploaded; its English Short is next. Queue is next below 10 on the 2026-12-28 run (10 after the 12-27 run, 9 after 12-28), so production resumes then.
On 2026-12-27 (Sunday, 07:43 Asia/Calcutta): one upload worked (ruru-squirrel-and-the-first-snow-short, en Short, id WuL8J8FHl7g), the second (ruru-squirrel-and-the-first-snow-hi) was refused with "1 upload a day"; no retry, 10 queued, plan still Trial (the 1-a-day message says paid plans allow up to 100 uploads a day). Nothing was rendered (queue is not below 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. Both raw URLs returned 200 and the first call used the params from `upload_params.py` unchanged. ruru-squirrel-and-the-first-snow has 2 of 6 variants uploaded; its Hindi long video is next. The queue drops to 9 on the 2026-12-28 run, so production of 2 new stories resumes then.
On 2026-12-28 (Monday, 07:43 Asia/Calcutta): one upload worked (ruru-squirrel-and-the-first-snow-hi, Hindi long, id zZf_wVx93gw), the second (ruru-squirrel-and-the-first-snow-short-hi) was refused with "1 upload a day"; no retry, plan still Trial. That left 9 queued, so two stories were produced: `lulu-duck-and-the-moon-who-followed-her-home` (bedtime, duck + mama, moon follows them home) and `tinku-the-frog-and-the-stream-that-stopped-singing` (adventure, frog + sparrow + bear cub clear a leaf dam); 12 videos on branch `stage-20261228-0832`, so 21 are queued. Section 1 worked without `add_repo` (`/home/claude/youtube` was already cloned; pip packages and both Kokoro files downloaded fine). Rendering was faster than the estimate: all 12 videos took about 25 minutes (long videos 3-5 min, Shorts under 1 min). New art key `dam` {x, s} (heap of leaves, twigs and stones across a `stream`; `s` 0.5 shows it breaking apart). Night scenes: keep the `moon` [x, y] at y >= 290 in long scenes and y = 360 in Shorts so the caption box (top of the frame) does not cover it, and keep the Shorts moon x within about 250 of the Short's focus x. Expected: one upload a day, so the queue is next below 10 on the 2027-01-09 run (it uploads one and leaves 9).
On 2026-12-29 (Tuesday, 07:43 Asia/Calcutta): one upload worked (ruru-squirrel-and-the-first-snow-short-hi, Hindi Short, id Thfyua34934), the second (ruru-squirrel-and-the-first-snow-mr) was refused with "1 upload a day"; no retry, 20 queued, plan still Trial. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. Both raw URLs returned 200 and the params came straight from `upload_params.py`, unchanged. ruru-squirrel-and-the-first-snow has 4 of 6 variants uploaded; its Marathi long video is next. At one upload a day the queue is next below 10 on the 2027-01-08 run.
On 2026-12-30 (Wednesday, 07:43 Asia/Calcutta = 02:13 UTC = 18:13 Pacific on 29 Dec): the first upload (ruru-squirrel-and-the-first-snow-mr, Marathi long) was refused with "Windsor's daily YouTube upload capacity is used up. It resets at midnight Pacific Time." (the Windsor-wide capacity message, not the "1 upload a day" team-plan message). One attempt, no retry, no other route; nothing was uploaded, so `queue.txt` (20 videos) and `titles.txt` are unchanged. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. The raw URL returned 200 and the params came straight from `upload_params.py`, unchanged. ruru-squirrel-and-the-first-snow still has 4 of 6 variants uploaded; its Marathi long video is next. Same pattern as 2026-12-05/06/07: a run at 07:43 IST can land in the Pacific day whose capacity is already used up, and a run after 13:30 IST (midnight Pacific) is not affected by this message.
On 2026-12-31 (Thursday, 07:43 Asia/Calcutta = 02:13 UTC = 18:13 Pacific on 30 Dec): the first upload (ruru-squirrel-and-the-first-snow-mr, Marathi long) was refused again with "Windsor's daily YouTube upload capacity is used up. It resets at midnight Pacific Time." (the Windsor-wide capacity message, same as 2026-12-30). One attempt, no retry, no other route; nothing was uploaded, so `queue.txt` (20 videos) and `titles.txt` are unchanged. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. The raw URL returned 200 and the params came straight from `upload_params.py`, unchanged. ruru-squirrel-and-the-first-snow still has 4 of 6 variants uploaded; its Marathi long video is next. Two refused mornings in a row (12-30, 12-31) after the pattern of 12-05/06/07: a 07:43 IST run lands about 6 hours before Windsor's day resets (13:30 IST), so it only gets through when the Pacific day's capacity is not yet used up. A run after 13:30 IST is the reliable alternative; the schedule is the owner's to change.
On 2027-01-01 (Friday, 07:43 Asia/Calcutta = 02:13 UTC = 18:13 Pacific on 31 Dec): the first upload (ruru-squirrel-and-the-first-snow-mr, Marathi long) was refused for the third morning in a row (12-30, 12-31, 01-01) with "Windsor's daily YouTube upload capacity is used up. It resets at midnight Pacific Time." (the Windsor-wide capacity message, not the "1 upload a day" team-plan message). One attempt, no retry, no other route; nothing was uploaded, so `queue.txt` (20 videos) and `titles.txt` are unchanged. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start and `add_repo` was again not available. The raw URL returned 200 and the params came straight from `upload_params.py`, unchanged. ruru-squirrel-and-the-first-snow still has 4 of 6 variants uploaded; its Marathi long video is next. Three refused mornings in a row: a 07:43 IST run lands about 6 hours before Windsor's day resets (13:30 IST), so it only gets through when that Pacific day's capacity is not yet used up. The owner was notified; a run after 13:30 IST (for example 14:00 IST) is the reliable alternative, the schedule is theirs to change.
On 2027-01-02 (Saturday, 07:43 Asia/Calcutta = 02:13 UTC = 18:13 Pacific on 1 Jan): the first upload (ruru-squirrel-and-the-first-snow-mr, Marathi long) was refused with a NEW message: "You reached the weekly YouTube upload limit for this team: 1 upload a week. 0 uploads remain this week. The count resets at midnight Pacific Time on Monday. Paid plans allow up to 100 YouTube uploads a day." (so the Trial plan limit was tightened from 1 a day to 1 a week; earlier it was 1 a day, and 12-30 to 01-01 showed the Windsor-wide capacity message). One attempt, no retry, no other route; nothing was uploaded, so `queue.txt` (20 videos) and `titles.txt` are unchanged. Nothing was rendered (queue >= 10), so packages and Kokoro models were not installed; `/home/claude/youtube` was already cloned at session start (detached HEAD, `git checkout main` works) and `add_repo` was again not available. The raw URL returned 200 and the params came straight from `upload_params.py`, unchanged. ruru-squirrel-and-the-first-snow still has 4 of 6 variants uploaded; its Marathi long video is next. If the weekly limit holds, the count resets Monday 2027-01-04 00:00 Pacific (13:30 IST, 08:00 UTC), so the first run that can upload again is the 2027-01-05 07:43 IST run; at 1 upload a week the 20 queued videos would take about 20 weeks, and no new stories should be produced meanwhile. Only the owner can change this (Windsor plan upgrade, `get_subscription_url`).
