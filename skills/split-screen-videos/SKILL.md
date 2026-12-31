---
name: split-screen-videos
description: Make split-screen UGC videos with a person working on one half and an app demo or screen recording on the other, with a timer and step-by-step text, or one text hook. Use when the user asks for split-screen, top/bottom or stacked videos, a face over a screen recording, a "how I did X" walkthrough reel, or wants to mix and match face clips with demos.
---

# Split-screen videos

Explicit user instructions win over anything here.

`scripts/split.py` (next to this file) makes the videos on the user's computer with ffmpeg. It needs no speech to text and uploads nothing. If you can't run commands on files here, say so and offer the make-ugc-videos skill instead.

Two styles:
- **Steps (default)**: a 1.5 second title over a big face, then the face on top with a running timer, text that changes with each step, and the demo below. Ends on the result.
- **Simple**: demo and face with one text hook that stays on. For quick variations, or when the demo has no clear steps.

## Workflow

1. Check the setup once: `python3 <this folder>/scripts/split.py doctor` (`python` on Windows). Tell the user what is missing before installing it: ffmpeg (`brew install ffmpeg`, `winget install Gyan.FFmpeg`) or Pillow (`pip install pillow`).
2. Get the demo: a screen recording from the user. Ask for it if you don't have the file.
3. Get the face clip: the user's own file, or one from UGCdrop with the find-ugc-clips skill. Search "split screen working" first: those clips were picked for this. Pick one at least as long as the video so it doesn't repeat. The face does not have to match the demo, but skip clips where their screen is visible: it shows a different app. Downloads cost credits, so quote first and wait for a yes. Use the downloaded file, not the watermarked preview.
4. Watch the demo: pull one frame per second with ffmpeg and look at them. Note when each step starts and ends, and where emails, names or other private details show, so you can crop them out.
5. Write the title and steps (below). Show them to the user and get a yes.
6. Render, then pull a frame from every step and look at it: the text matches what the demo shows, the demo is readable on a phone, the face is not cut off, nothing private is visible. Fix and render again, then give the user the files.

## Steps style

One JSON per video, then `python3 <this folder>/scripts/split.py steps video.json`:

```json
{
  "demo": "demo.mp4",
  "face": "face.mp4",
  "title": ["Making ads for my app", "without filming"],
  "steps": [
    { "text": "1. Pick your clips", "from": 3.2, "to": 9.6, "speed": 2 },
    { "text": "2. Hit render", "from": 27, "to": 28, "speed": 0.7, "crop": { "x": 948, "y": 0, "w": 452, "h": 318 } },
    { "text": "Your ad is ready", "from": 30, "to": 34 }
  ]
}
```

| Key | Meaning |
|---|---|
| `title` | One or two short lines. The second is yellow. |
| `steps[].text` | One short line. Number the steps. The last one is the result: no number, shown in white, and the timer stops. |
| `steps[].from`, `to` | Seconds in the demo |
| `steps[].speed` | 2 is twice as fast. Cut waiting and typing; aim for 2 to 4 seconds a step. |
| `steps[].crop` | Part of the demo to show, in its pixels. Use it to zoom in on a button or hide private details. |
| `audio` | `none` (default), `demo`, `face` or a sound file |
| `face_y` | Which part of the face clip to keep: 0 top, 1 bottom (default 0.45) |
| `face_from` | Start the face clip at this second |
| `intro_seconds`, `timer` | Default 1.5 and true |

Paths are relative to the JSON file. Aim for 3 to 6 steps and 12 to 30 seconds. Start the face clip on a strong moment (eating, a look at the camera): the first second decides if people stay.

## Simple style

```
python3 <this folder>/scripts/split.py make --demo demo.mp4 --face faces/ --hook "First hook" "Second hook"
```

It makes one video per hook and rotates through the clips.

| Option | Use |
|---|---|
| `--count 6` | Number of videos, when it differs from the number of hooks |
| `--face-on top` | Face on top (default: bottom) |
| `--demo-size 0.6` | Demo's share of the height, 0.3 to 0.7 |
| `--demo-fit crop` or `fit` | `crop` fills the half and cuts the edges; `fit` shows the whole demo over a blurred background. Default picks one. |
| `--face-y 0.4` | Which part of the face clip to keep: 0 top, 1 bottom |
| `--seconds 12` | Shorter video (default: length of the demo; the face loops) |
| `--hook-seconds 4` | Hide the hook after this long (default: stays on) |
| `--audio demo`, `face`, `none` or `song.mp3` | Default: the demo's sound, else the face clip's |

In a hook, `|` forces a line break.

## Both styles

- Results go to `edited/`. Raw files are never changed and earlier videos are never overwritten.
- Write how a real person talks: short and blunt. No emojis (they don't render). Don't invent product claims, numbers or earnings.
- Only use music the user has the rights to. For a trending sound, leave the video silent and add it inside TikTok or Instagram.
- iPhone HDR clips are converted to normal colors automatically.
- To post, use the post-to-socials skill if the videos are in the user's UGCdrop account; otherwise give the user the files.
