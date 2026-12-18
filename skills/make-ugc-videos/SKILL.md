---
name: make-ugc-videos
description: Make short UGC-style video ads for the user's product with UGCdrop Studio. Use when the user asks to create or make UGC videos, video ads, hooks or short-form content for a product, app or brand.
---

# Make UGC videos

Explicit user instructions win over anything here.

Studio videos are edited, not generated: each one is a real creator hook clip with a text hook on top, followed by a clip of the user's product.

1. Find the product clip. Call `list_saved_demos` (or `find_saved_demo` if the user named a product). If one matches, use its id. If several could match, ask which. If there are none, ask the user to add one with `upload_studio_demo` (a file or public link) or `get_demo_upload_link` for large files. If they have no footage at all, `order_human_demo` gets a real creator to film one (paid; quote first).
2. Write the hooks. One short line per video, in the voice of a real person on TikTok or Reels. Use the count the user asked for (default 5). Don't invent product claims the user didn't give you.
3. Pick the sound. By default choose a `music_type`. For a specific vibe or a trending sound, call `search_sounds` and keep the chosen id for `sound_id`.
4. Quote it. Call `preview_render_cost` with `text_hooks`, the `music_type` and the demo id in `demo_ids`. Tell the user the cost in one line and ask them to confirm.
5. Render. After they confirm, call `generate_videos` with the same inputs and the cost code from the preview, exactly as returned. Check progress with `get_session_status` when the user asks.
6. If the account doesn't have enough credits, say so plainly and stop.

Decline requests to copy a real person's likeness or to make misleading health or money claims.
