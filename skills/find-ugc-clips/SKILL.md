---
name: find-ugc-clips
description: Find real UGC creator clips in the UGCdrop library. Use when the user asks for UGC reaction clips, UGC stock footage, hook clips, b-roll or creator clips for an ad.
---

# Find UGC clips

Explicit user instructions win over anything here.

1. Call `list_hook_videos` with a plain description of what the user wants (emotion, setting, person, action). Show each clip's title, creator, cost or Owned status and preview link as a numbered list.
2. For more results, call it again with the same `query` and the next `page`.
3. To download clips, call `get_video` (one) or `get_videos` (up to 20) without confirm first, tell the user the credit cost, and confirm only after they agree.
4. If the user wants ads made from the clips, continue with the make-ugc-videos skill and pass the picked ids as `hook_video_ids`.
5. Only show clips and links the tools return.
