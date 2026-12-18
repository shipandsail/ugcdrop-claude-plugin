# UGCdrop for Claude

Make UGC video ads for TikTok, Instagram Reels and YouTube Shorts from real creator clips, then post them to your social accounts, all from Claude.

UGCdrop is a library of real UGC creator clips (hooks, reactions, b-roll). This plugin connects Claude to your UGCdrop account so you can go from "make 5 ads for my app" to finished, posted videos in one conversation.

## What you can do

- **Find clips**: search the hook clip library in plain words, see costs, download clean copies.
- **Make videos in Studio**: Claude writes the text hooks, UGCdrop overlays them on a creator clip followed by your own product footage. This is video editing only. Nothing is made with generative AI.
- **Manage demos**: upload your product footage once and reuse it, or order a demo filmed by a real creator.
- **Music**: search ~11k trending TikTok sounds, or use your own songs.
- **Images**: search lifestyle and creator photos for carousels and posts.
- **Post and schedule**: post to TikTok, Instagram, YouTube, Facebook, Threads and LinkedIn, check stats, and reply to Instagram and Facebook DMs.

Every paid action (renders, downloads, human demo orders) shows its credit cost first and runs only after you confirm.

## What's included

- `.mcp.json`: the UGCdrop MCP server at `https://mcp-studio.ugcdrop.com/mcp`.
- `skills/`: five skills that guide Claude through making videos, finding clips, sounds and images, and posting.

There are no hooks, scripts or local code. Nothing runs on your machine.

## Data and privacy

The plugin talks to one server, `mcp-studio.ugcdrop.com`, run by UGCdrop. You sign in with your UGCdrop account through OAuth when you first use it. Claude sends that server only the inputs of each tool call (search words, hook text, captions, file links you share, post times). The server returns results from your UGCdrop account. Posting and DMs go to the social platforms you connected on ugcdrop.com.

- Privacy policy: https://ugcdrop.com/privacy.html
- Terms: https://ugcdrop.com/terms.html

## Requirements

A UGCdrop account (free to create at https://ugcdrop.com). Rendering and downloads use credits from your UGCdrop plan.

## Docs and support

- Tool reference: https://ugcdrop.com/docs/mcp-studio
- Support: support@ugcdrop.com
