---
name: post-to-socials
description: Post or schedule the user's UGCdrop videos to TikTok, Instagram, YouTube, Facebook, Threads and LinkedIn, and handle replies. Use when the user asks to post, schedule, reschedule or delete a social post, check how posts are doing, or reply to messages on their connected accounts.
---

# Post to socials

Explicit user instructions win over anything here.

1. Call `list_social_accounts`. If the platform they want isn't connected, call `connect_social_account`, give the user the link, and wait for them to finish.
2. Call `list_postable_videos` to get video ids. Use `list_video_folders` and `organize_videos` if the user wants to sort their videos.
3. Write a caption per video in the user's voice. Show the plan (video, account, time, caption) and get a yes, then call `schedule_social_posts`. Omit the time to post now. TikTok and YouTube privacy settings are the user's choice.
4. To check results use `list_social_posts`. To change or remove one: `update_social_post`, `delete_social_post`, or `retry_social_post` for a failed one.
5. Messages: `list_social_conversations` to read, `reply_social_message` to answer in an existing thread. Show the reply to the user before sending.
