# Muhafiz.sol implementation video

**File:** `muhafiz_implementation.mp4` · 7:52 · 1920x1080 · 30 fps · H.264 + AAC · 50.8 MB · narration only, no music
**Chapters:** embedded in the MP4 and listed in `chapters.txt` · **Captions:** burned in, plus a soft English track and `captions.srt`

## brag skill status

* `brag` and `brag-slim` were not installed on this machine (`/mnt/skills` does not exist on Windows). At the
  user's request they were installed from `github.com/latent-spaces/brag` (MIT; commit `0637943`) into
  `~/.claude/skills/brag` and `~/.claude/skills/brag-slim`, and `/brag` was invoked.
* `/brag` hands off to **brag-slim** on Opus 5.5, and brag-slim was followed for the build: real UI and code
  shown, every frame a pure function of time, stills checked per scene before rendering, poster frame
  baked in as frame 0 (`brag.jpg`), share copy written (`share-copy.txt`). The music bed was removed at the
  user's request, so the soundtrack is narration only.
* **Where the brief overrode the skill:** brag-slim targets 15-25 s with music-only audio. This brief asked
  for 6-8 minutes with narration and no music, so those choices won (the skill allows an explicit
  duration). Scene cuts follow the narration.
* **Voice:** full `/brag --voice` uses Kokoro through `npx hyperframes tts`. Fetching that package was
  blocked by this session's permission policy, so narration uses the Windows speech voice
  *Microsoft Hazel (en-GB)* already installed. It is intelligible but synthetic; see "Before submitting".

## How it was made (all from this repository)

| Step | Tool | Files |
|---|---|---|
| Script and visuals, one source | Python | `build/scenes.py` |
| Live demo capture (real app, cursor visible, values logged) | Playwright / Chromium 1920x1080 | `captures/capture_demo.py`, `captures/run_log.txt` |
| Narration, one WAV per sentence | Windows System.Speech (Hazel, rate +2) | `build/tts.py` → `audio/voiceover.m4a` (voice-only stem) |
| Timeline, captions, chapters, script | Python | `build/timeline.py` → `captions.srt`, `chapters.txt`, `script.md` |
| Frames (HTML/CSS/SVG compositor, app colours) | Playwright | `diagrams/compose.html`, `build/render.py` |
| Soundtrack (narration only) + loudness | ffmpeg (imageio-ffmpeg 9.0.2 build, fetched into a scratch venv) | `build/audio.py` |
| Final audit (alignment, subtitle track) | ffmpeg + Python | `build/audit.py` |
| Encode, chapters, poster | ffmpeg / libx264 | `build/encode.py` |

Rebuild from the repo root: `python video/build/tts.py`, `python video/build/timeline.py`,
`python video/build/render.py frames 6`, `python video/build/audio.py <ffmpeg>`,
`python video/build/encode.py <ffmpeg>`, `python video/build/audit.py <ffmpeg>` (the capture step needs the app running: `streamlit run app/app.py`).
Intermediates go to `video/work/` (git-ignored).

No music and no stock footage: every image is the app, the repository's code, or a chart drawn from
`reports/tables/`, and the only sound is the narration.

## Playback fix (2026-12-04)

The first pushed MP4 was corrupt: two encodes ran at the same time and wrote into the same file, leaving
invalid H.264 NAL units and broken AAC frames. VS Code's preview tolerated it, but Windows Media Player
started playback at 1:01 instead of 0:00. The file was re-encoded once, through a temporary file that only
replaces the deliverable when the encode finishes, with a keyframe every 2 s for accurate seeking.

## Self-review checklist

| Item | Status | Notes |
|---|---|---|
| Every number in the video is in `sources.md` with a file | Done | Act-by-act table; spoken roundings ("about 120 thousand") are exact on screen |
| `run_log.txt` holds the real output of each demo run | Done | DOM values read back from the page, plus a direct `src/` cross-check |
| Captions match narration word for word; SRT timings match | Done | Captions are generated from the same sentences the voice reads; times come from measured WAV lengths. Pronunciation-only spellings (e.g. "P R A U C") are spoken, the caption shows "PR-AUC" |
| Chapter timestamps match the storyboard and land on the right frame | Done | Written from the same timeline that renders the frames; also embedded as MP4 chapters |
| Disclaimer visible during the live demo and in the closing card | Done | "Not an audit" badge pinned for all of Act 6; full text on the closing card; the app's own disclaimer is visible in the recording |
| Team contributions match the README | Done | Names, roll numbers and phases copied from `README.md` |
| Length 6-8 minutes (within 10%) | Done | 7:52 |
| No stock footage, unlicensed music or copyrighted material | Done | No music at all; no stock footage |
| File is intact | Done | Full decode of every video and audio frame with `ffmpeg -v error`: zero errors; 14,175 frames, 7:52.50 |
| Plays in a media player | Done | Windows Media Player engine (WMPlayer.OCX): starts at 0:00, advances 1 s per second through 0:10 (no jump), seeks to 1:00 and 5:00 land within 1.4 s and keep playing, plays to the end. VLC is not installed on the build machine, so it was not tested |
| Plays in a browser | Done | Microsoft Edge (Playwright): duration 472.5 s, 1920x1080, steady playback, seeks to 1:00 and 5:00 work, 0 dropped frames, no media error |
| Speech matches captions | Done | `build/audit.py` on the MP4's own audio: speech starts a median 38 ms (max 83 ms) after its caption appears and ends a median 51 ms (max 70 ms) before the caption's planned end; all 66 sentences detected; no speech outside a caption |
| Burned-in captions match the SRT | Done | Frames pulled from the encoded MP4 at six caption midpoints show exactly the SRT text |
| Soft subtitle track matches `captions.srt` | Done | 106 of 106 cues, identical text, 0 s timing difference |
| Audio -16 LUFS, no clipping | Done | Measured on the final narration-only mix (ffmpeg ebur128): -16.0 LUFS integrated, true peak -3.3 dBFS. Between sentences the track is digital silence, so the -40 dB noise-floor target is met |
| Text at least 24 px; nothing on screen under 3 s | Done | Smallest compositor text is 24 px; every caption and card holds for its spoken sentence. App text inside the demo recording is shown at 1.2x-2.2x zoom, but it is the app's own UI |
| Transitions 0.3 s only | Done | 0.3 s dip through the background between scenes |
| `pytest` run and app checked before recording | Done | 143 passed; 2 torch tests fail only because Windows Application Control blocks `torch_python.dll` (machine policy, unrelated to the app) |

## Before submitting: check these yourselves

1. **Voice.** The narration is a synthetic Windows voice. If you prefer a human voice, record `script.md`
   (timings included), replace `video/work/narration.wav`, and re-run `audio.py`, `encode.py` and `audit.py`. Or allow
   `npx hyperframes` and re-run `/brag --voice` for the Kokoro voice.
2. **Team details.** Names, roll numbers and phase credits come from the README. Confirm they are what the
   course expects (for example full names for Sohaib and Shaiman).
3. **Deadline and format.** Confirm the submission portal accepts a ~51 MB MP4, or upload it as an
   unlisted video and paste `chapters.txt` into the description.
4. **Repository link.** The closing card shows `github.com/tlhaasami/muhafix-sol`. Make sure the repository
   is visible to the examiners.
5. **Watch it once end to end** with sound, in the player the examiners will use.
