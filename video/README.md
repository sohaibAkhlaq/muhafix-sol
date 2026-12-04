# Muhafiz.sol implementation video

**File:** `muhafiz_implementation.mp4` · 7:52 · 1920x1080 · 30 fps · H.264 + AAC · 33.1 MB
**Chapters:** embedded in the MP4 and listed in `chapters.txt` · **Captions:** burned in, plus a soft English track and `captions.srt`

## brag skill status

* `brag` and `brag-slim` were not installed on this machine (`/mnt/skills` does not exist on Windows). At the
  user's request they were installed from `github.com/latent-spaces/brag` (MIT; commit `0637943`) into
  `~/.claude/skills/brag` and `~/.claude/skills/brag-slim`, and `/brag` was invoked.
* `/brag` hands off to **brag-slim** on Opus 5.5, and brag-slim was followed for the build: real UI and code
  shown, every frame a pure function of time, stills checked per scene before rendering, poster frame
  baked in as frame 0 (`brag.jpg`), share copy written (`share-copy.txt`).
* **Where the brief overrode the skill:** brag-slim targets 15-25 s with music-only audio. This brief asked
  for 6-8 minutes with narration, so the explicit duration and voice-over won (the skill allows an
  explicit duration). Scene cuts follow the narration rather than a musical beat grid.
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
| Music bed + loudness | ffmpeg (imageio-ffmpeg 9.0.2 build, fetched into a scratch venv) | `build/audio.py` |
| Encode, chapters, poster | ffmpeg / libx264 | `build/encode.py` |

Rebuild from the repo root: `python video/build/tts.py`, `python video/build/timeline.py`,
`python video/build/render.py frames 6`, `python video/build/audio.py <ffmpeg> <music.mp3>`,
`python video/build/encode.py <ffmpeg>` (the capture step needs the app running: `streamlit run app/app.py`).
Intermediates go to `video/work/` (git-ignored).

Music: "Happy Beats / Business Moves Vol. 1" by Sascha Ende, ende.app, CC BY 4.0 (bundled with the brag
skill); credited on the closing card and in the file metadata. No stock footage; every image is the app,
the repository's code, or a chart drawn from `reports/tables/`.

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
| No stock footage, unlicensed music or copyrighted material | Done | CC BY 4.0 music, credited |
| Plays in VLC and in a browser | Not verified | Standard H.264 High / yuv420p / AAC with `+faststart`, which browsers and VLC support, and ffmpeg reads it back as 7:52.50 with video, audio, subtitle and chapter streams. Playback in VLC or a browser was not tested on the build machine |
| Audio -16 LUFS, no clipping | Done | Measured on the final mix (ffmpeg ebur128): -16.0 LUFS integrated, true peak -3.1 dBFS. The -40 dB noise-floor target was not measured separately (the voice is synthetic, so there is no room noise) |
| Text at least 24 px; nothing on screen under 3 s | Done | Smallest compositor text is 24 px; every caption and card holds for its spoken sentence. App text inside the demo recording is shown at 1.2x-2.2x zoom, but it is the app's own UI |
| Transitions 0.3 s only | Done | 0.3 s dip through the background between scenes |
| `pytest` run and app checked before recording | Done | 143 passed; 2 torch tests fail only because Windows Application Control blocks `torch_python.dll` (machine policy, unrelated to the app) |

## Before submitting: check these yourselves

1. **Voice.** The narration is a synthetic Windows voice. If you prefer a human voice, record `script.md`
   (timings included), replace `video/work/narration.wav`, and re-run `audio.py` then `encode.py`. Or allow
   `npx hyperframes` and re-run `/brag --voice` for the Kokoro voice.
2. **Team details.** Names, roll numbers and phase credits come from the README. Confirm they are what the
   course expects (for example full names for Sohaib and Shaiman).
3. **Deadline and format.** Confirm the submission portal accepts a ~33.1 MB MP4, or upload it as an
   unlisted video and paste `chapters.txt` into the description.
4. **Repository link.** The closing card shows `github.com/tlhaasami/muhafix-sol`. Make sure the repository
   is visible to the examiners.
5. **Watch it once end to end** with sound, in the player the examiners will use.
