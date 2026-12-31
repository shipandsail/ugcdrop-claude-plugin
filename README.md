# UGCdrop for Claude

Make UGC video ads for TikTok, Instagram Reels and YouTube Shorts from real creator clips, then post them to your social accounts, all from Claude.

UGCdrop is a library of real UGC creator clips (opening clips, reactions, b-roll). This plugin connects Claude to your UGCdrop account so you can go from "make 5 ads for my app" to finished, posted videos in one conversation.

## What you can do

- **Find clips**: search the clip library in plain words, see costs, download clean copies.
- **Make videos in Studio**: Claude writes the opening lines, UGCdrop overlays them on a creator clip followed by your own product footage. This is video editing only. Nothing is made with generative AI.
- **Split screen**: put a person working on one half and your app demo on the other, with a timer and step-by-step text, or one text hook. Mix and match clips to make several versions. Made on your own computer.
- **Manage demos**: upload your product footage once and reuse it, or order a demo filmed by a real creator.
- **Music**: search ~11k trending TikTok sounds, or use your own songs.
- **Images**: search lifestyle and creator photos for carousels and posts.
- **Post and schedule**: post to TikTok, Instagram, YouTube, Facebook, Threads and LinkedIn, check stats, and reply to Instagram and Facebook DMs.

Every paid action (renders, downloads, human demo orders) shows its credit cost first and runs only after you confirm.

## What's included

- The UGCdrop connector, which talks to UGCdrop's server.
- Six skills that guide Claude through making videos, split screens, finding clips, sounds and images, and posting.

The split-screen skill runs a small script on your computer and needs ffmpeg and Python with Pillow. The script does not upload your videos. Everything else runs on UGCdrop's server.

## Data and privacy

The connector talks to one server, `mcp-studio.ugcdrop.com`, run by UGCdrop. You sign in with your UGCdrop account through OAuth when you first use it. Claude sends that server only the inputs of each tool call (search words, opening lines, captions, file links you share, post times). The server returns results from your UGCdrop account. Posting and DMs go to the social platforms you connected on ugcdrop.com.

- Privacy policy: https://ugcdrop.com/privacy.html
- Terms: https://ugcdrop.com/terms.html

## Requirements

A UGCdrop account (free to create at https://ugcdrop.com). Rendering and downloads use credits from your UGCdrop plan.

## Docs and support

- Tool reference: https://ugcdrop.com/docs/mcp-studio
- Support: support@ugcdrop.com
