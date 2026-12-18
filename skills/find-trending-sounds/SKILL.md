---
name: find-trending-sounds
description: Find trending TikTok sounds in UGCdrop's sound library. Use when the user asks for a trending sound, song or music for a TikTok, Reel or video ad.
---

# Find trending sounds

Explicit user instructions win over anything here.

1. Call `search_sounds` with the mood, genre or niche the user describes. Show name, artist and the preview link for the top results.
2. If the user is making videos, pass the chosen sound's id as `sound_id` in `preview_render_cost` and `generate_videos`.
3. The user's own songs and music libraries are in `list_my_music`.
4. Only show sounds the tool returns.
